// SPDX-License-Identifier: GPL-3.0-only
// Ported from FanBar (Copyright 2024-2026 Jarin He): Sources/FanBar/TemperatureFanCurve.swift.

//! Temperature to cooling curves: interpolation, limits, hysteresis and rate limiting.
//! Nothing here touches hardware.

pub const MIN_POINTS: usize = 2;
pub const MAX_POINTS: usize = 8;
pub const MIN_CELSIUS: f64 = 30.0;
pub const MAX_CELSIUS: f64 = 100.0;
const MAX_HYSTERESIS: f64 = 5.0;
const MIN_STEP: f32 = 0.02;
const MAX_STEP: f32 = 0.20;
/// Smallest change worth another SMC write.
const DEADBAND: f32 = 0.02;
/// Absorbs f32 rounding, so a step of exactly 0.02 is never lost in the deadband.
const ROUNDING: f32 = 1e-5;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Point {
    pub celsius: f64,
    /// Share of the fan's reported maximum speed, 0 to 1.
    pub fraction: f32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Preset {
    Silent,
    Balanced,
    Performance,
    Extreme,
}

impl Preset {
    pub const ALL: [Self; 4] = [
        Self::Silent,
        Self::Balanced,
        Self::Performance,
        Self::Extreme,
    ];

    pub fn name(self) -> &'static str {
        match self {
            Self::Silent => "silent",
            Self::Balanced => "balanced",
            Self::Performance => "performance",
            Self::Extreme => "extreme",
        }
    }

    pub fn from_name(name: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|preset| preset.name() == name)
    }

    pub fn curve(self) -> Curve {
        let points: [(f64, f32); 5] = match self {
            Self::Silent => [
                (45., 0.),
                (58., 0.20),
                (72., 0.35),
                (85., 0.50),
                (95., 0.65),
            ],
            Self::Balanced => [
                (41., 0.),
                (50., 0.30),
                (65., 0.50),
                (78., 0.70),
                (88., 0.85),
            ],
            Self::Performance => [
                (40., 0.),
                (50., 0.40),
                (62., 0.60),
                (75., 0.80),
                (88., 0.95),
            ],
            Self::Extreme => [(38., 0.), (48., 0.45), (60., 0.70), (72., 0.90), (82., 1.)],
        };
        Curve::new(
            points
                .map(|(celsius, fraction)| Point { celsius, fraction })
                .to_vec(),
        )
    }
}

/// A curve whose points are always sorted, distinct and within the limits above.
#[derive(Clone, Debug, PartialEq)]
pub struct Curve {
    points: Vec<Point>,
    /// Extra degrees the Mac must cool by before the fans slow down.
    hysteresis: f64,
    /// Largest change per update.
    max_step: f32,
}

impl Curve {
    pub fn new(points: Vec<Point>) -> Self {
        Self::with_tuning(points, 2.0, 0.05)
    }

    pub fn with_tuning(mut points: Vec<Point>, hysteresis: f64, max_step: f32) -> Self {
        points.retain(|p| p.celsius.is_finite() && p.fraction.is_finite());
        for p in &mut points {
            p.celsius = p.celsius.round().clamp(MIN_CELSIUS, MAX_CELSIUS);
            p.fraction = p.fraction.clamp(0.0, 1.0);
        }
        // Of points that share a temperature, the faster one belongs higher up.
        points.sort_by(|a, b| {
            a.celsius
                .total_cmp(&b.celsius)
                .then(a.fraction.total_cmp(&b.fraction))
        });
        if points.is_empty() {
            points = Preset::Balanced.curve().points;
        }
        while points.len() < MIN_POINTS {
            let last = points[points.len() - 1];
            points.push(Point {
                celsius: (last.celsius + 5.0).min(MAX_CELSIUS),
                fraction: (last.fraction + 0.1).min(1.0),
            });
        }
        points.truncate(MAX_POINTS);
        // Spread points that share a temperature, first upwards, then back from the top.
        for i in 1..points.len() {
            if points[i].celsius <= points[i - 1].celsius {
                points[i].celsius = (points[i - 1].celsius + 1.0).min(MAX_CELSIUS);
            }
        }
        for i in (0..points.len() - 1).rev() {
            if points[i].celsius >= points[i + 1].celsius {
                points[i].celsius = (points[i + 1].celsius - 1.0).max(MIN_CELSIUS);
            }
        }
        Self {
            points,
            hysteresis: hysteresis.round().clamp(0.0, MAX_HYSTERESIS),
            max_step: max_step.clamp(MIN_STEP, MAX_STEP),
        }
    }

    /// Parses `45:0,60:30,85:100`: degrees Celsius and percent of maximum speed.
    pub fn parse(text: &str) -> Result<Self, String> {
        let points = text
            .split(',')
            .map(|pair| {
                let (celsius, percent) = pair.split_once(':')?;
                let celsius: f64 = celsius.trim().parse().ok()?;
                let percent: f32 = percent.trim().parse().ok()?;
                let valid = (MIN_CELSIUS..=MAX_CELSIUS).contains(&celsius)
                    && (0.0..=100.0).contains(&percent);
                valid.then_some(Point {
                    celsius,
                    fraction: percent / 100.0,
                })
            })
            .collect::<Option<Vec<_>>>()
            .ok_or("a curve looks like 45:0,60:30,85:100 (30-100 °C : 0-100 %)")?;
        if !(MIN_POINTS..=MAX_POINTS).contains(&points.len()) {
            return Err(format!("a curve needs {MIN_POINTS} to {MAX_POINTS} points"));
        }
        // A curve that slows the fans as the Mac heats up is always a typing mistake.
        let mut sorted = points.clone();
        sorted.sort_by(|a, b| a.celsius.total_cmp(&b.celsius));
        if sorted.windows(2).any(|w| w[1].fraction < w[0].fraction) {
            return Err("the fan speed must not fall as the temperature rises".into());
        }
        Ok(Self::new(points))
    }

    #[cfg(test)]
    pub fn points(&self) -> &[Point] {
        &self.points
    }

    /// Monotone cubic interpolation, flat beyond the first and last point.
    pub fn fraction_at(&self, celsius: f64) -> f32 {
        let points = &self.points;
        let (first, last) = (points[0], points[points.len() - 1]);
        if celsius <= first.celsius {
            return first.fraction;
        }
        // An unreadable temperature gets the hottest point's speed too.
        if celsius.is_nan() || celsius >= last.celsius {
            return last.fraction;
        }
        let slopes = self.slopes();
        let i = points
            .windows(2)
            .position(|w| celsius <= w[1].celsius)
            .unwrap_or(0);
        let (a, b) = (points[i], points[i + 1]);
        let h = b.celsius - a.celsius;
        if h <= 0.0 {
            return b.fraction;
        }
        let t = (celsius - a.celsius) / h;
        let (t2, t3) = (t * t, t * t * t);
        let value = (2.0 * t3 - 3.0 * t2 + 1.0) * f64::from(a.fraction)
            + (t3 - 2.0 * t2 + t) * h * slopes[i]
            + (3.0 * t2 - 2.0 * t3) * f64::from(b.fraction)
            + (t3 - t2) * h * slopes[i + 1];
        value.clamp(0.0, 1.0) as f32
    }

    /// Fritsch-Carlson tangents, which keep the curve from overshooting its points.
    fn slopes(&self) -> Vec<f64> {
        let delta: Vec<f64> = self
            .points
            .windows(2)
            .map(|w| {
                let h = w[1].celsius - w[0].celsius;
                if h > 0.0 {
                    f64::from(w[1].fraction - w[0].fraction) / h
                } else {
                    0.0
                }
            })
            .collect();
        let mut m = Vec::with_capacity(self.points.len());
        m.push(delta[0]);
        m.extend(delta.windows(2).map(|d| {
            if d[0] * d[1] <= 0.0 {
                0.0
            } else {
                (d[0] + d[1]) / 2.0
            }
        }));
        m.push(delta[delta.len() - 1]);
        for (i, d) in delta.iter().enumerate() {
            if d.abs() < 1e-12 {
                m[i] = 0.0;
                m[i + 1] = 0.0;
                continue;
            }
            let (a, b) = (m[i] / d, m[i + 1] / d);
            let s = a * a + b * b;
            if s > 9.0 {
                let t = 3.0 / s.sqrt();
                m[i] = t * a * d;
                m[i + 1] = t * b * d;
            }
        }
        m
    }

    /// The next speed, given the last one that was applied. Without one, the curve's value.
    pub fn next_fraction(&self, celsius: f64, previous: Option<f32>) -> f32 {
        let normal = self.fraction_at(celsius);
        let Some(previous) = previous else {
            return normal;
        };
        let wanted = if normal < previous {
            self.fraction_at(celsius + self.hysteresis).min(previous)
        } else {
            normal
        };
        let stepped = wanted.clamp(previous - self.max_step, previous + self.max_step);
        if (wanted - stepped).abs() <= ROUNDING {
            wanted
        } else {
            stepped
        }
    }

    /// Whether a target differs enough to be written. Reaching the curve's lowest or
    /// highest speed always counts.
    pub fn should_apply(&self, target: f32, previous: Option<f32>) -> bool {
        let Some(previous) = previous else {
            return true;
        };
        let fractions = self.points.iter().map(|p| p.fraction);
        let floor = fractions.clone().fold(f32::INFINITY, f32::min);
        let ceiling = fractions.fold(f32::NEG_INFINITY, f32::max);
        target != previous
            && ((target <= floor && previous > floor)
                || (target >= ceiling && previous < ceiling)
                || (target - previous).abs() >= DEADBAND - ROUNDING)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn extreme(step: f32) -> Curve {
        Curve::with_tuning(Preset::Extreme.curve().points, 2.0, step)
    }

    fn converge(curve: &Curve, celsius: f64, mut current: f32) -> (f32, usize) {
        for ticks in 0..100 {
            let next = curve.next_fraction(celsius, Some(current));
            if !curve.should_apply(next, Some(current)) {
                return (current, ticks);
            }
            current = next;
        }
        panic!("did not converge");
    }

    #[test]
    fn passes_through_every_point_and_is_flat_outside() {
        for preset in Preset::ALL {
            let curve = preset.curve();
            for p in curve.points() {
                assert!((curve.fraction_at(p.celsius) - p.fraction).abs() < 1e-6);
            }
            let last = curve.points()[4].fraction;
            assert_eq!(curve.fraction_at(-20.0), 0.0);
            assert_eq!(curve.fraction_at(130.0), last);
            assert_eq!(
                curve.fraction_at(f64::NAN),
                last,
                "an unknown temperature runs fast"
            );
        }
    }

    #[test]
    fn never_slows_down_as_the_temperature_rises() {
        for preset in Preset::ALL {
            let curve = preset.curve();
            let speeds: Vec<f32> = (0..1200)
                .map(|i| curve.fraction_at(f64::from(i) / 10.0))
                .collect();
            assert!(
                speeds.windows(2).all(|w| w[1] >= w[0] - 1e-6),
                "{}",
                preset.name()
            );
            assert!(speeds.iter().all(|s| (0.0..=1.0).contains(s)));
        }
    }

    #[test]
    fn a_minimum_step_is_never_lost_in_the_deadband() {
        let curve = extreme(MIN_STEP);
        for percent in 0..100 {
            let previous = percent as f32 / 100.0;
            let next = curve.next_fraction(88.0, Some(previous));
            assert!(
                next > previous && curve.should_apply(next, Some(previous)),
                "{percent}%"
            );
        }
        for percent in 1..=100 {
            let previous = percent as f32 / 100.0;
            let next = curve.next_fraction(30.0, Some(previous));
            assert!(
                next < previous && curve.should_apply(next, Some(previous)),
                "{percent}%"
            );
        }
    }

    /// The same expected values as the original's test for its issue 209.
    #[test]
    fn converges_like_the_original() {
        let curve = extreme(MIN_STEP);
        assert_eq!(converge(&curve, 88.0, 0.66), (1.0, 17));
        assert_eq!(converge(&curve, 35.0, 1.0), (0.0, 50));
    }

    #[test]
    fn hysteresis_delays_slowing_down_only() {
        let curve = Preset::Balanced.curve();
        let at_65 = curve.fraction_at(65.0);
        assert_eq!(curve.next_fraction(64.0, Some(at_65)), at_65);
        assert!(curve.next_fraction(60.0, Some(at_65)) < at_65);
        assert!(curve.next_fraction(66.0, Some(at_65)) > at_65);
    }

    #[test]
    fn changes_are_rate_limited() {
        let curve = Preset::Extreme.curve();
        assert!((curve.next_fraction(95.0, Some(0.3)) - 0.35).abs() < 1e-6);
        assert!((curve.next_fraction(20.0, Some(0.3)) - 0.25).abs() < 1e-6);
        assert_eq!(curve.next_fraction(95.0, None), 1.0);
    }

    #[test]
    fn unsafe_points_are_cleaned_up() {
        let point = |celsius, fraction| Point { celsius, fraction };
        let curve = Curve::with_tuning(
            vec![
                point(200.0, 5.0),
                point(100.0, 0.9),
                point(-5.0, -1.0),
                point(f64::NAN, 0.5),
            ],
            99.0,
            9.0,
        );
        assert_eq!(
            curve.points(),
            [point(30.0, 0.0), point(99.0, 0.9), point(100.0, 1.0)]
        );
        assert_eq!(
            (curve.hysteresis, curve.max_step),
            (MAX_HYSTERESIS, MAX_STEP)
        );
        assert_eq!(Curve::new(vec![]), Preset::Balanced.curve());
        assert_eq!(Curve::new(vec![point(50.0, 0.5)]).points().len(), 2);
    }

    #[test]
    fn parses_curves_and_rejects_bad_ones() {
        let curve = Curve::parse("45:0, 60:30,85:100").unwrap();
        assert_eq!(
            curve.points()[1],
            Point {
                celsius: 60.0,
                fraction: 0.3
            }
        );
        for bad in [
            "",
            "45",
            "45:0",
            "45:0,60:130",
            "10:0,60:30",
            "45:50,60:20",
            "45:0,x:1",
            "45:NaN,60:1",
            "31:1,32:1,33:1,34:1,35:1,36:1,37:1,38:1,39:1",
        ] {
            assert!(Curve::parse(bad).is_err(), "{bad}");
        }
    }
}
