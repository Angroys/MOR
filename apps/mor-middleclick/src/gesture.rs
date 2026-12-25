//! The gesture state machine: no system calls, so it can be tested.
//!
//! Touch frames arrive for every trackpad report while a finger is down, and mouse button
//! events arrive from the event tap. Both feed one [`Gesture`].

#[derive(Clone, Debug, PartialEq)]
pub struct GestureConfig {
    /// Fingers that make a middle click.
    pub fingers: usize,
    /// Accept more than `fingers` touches, for example a stray second hand.
    pub allow_more: bool,
    /// Also turn taps, not only physical clicks, into middle clicks.
    pub tap_to_click: bool,
    /// Largest travel of a tap, summed over the fingers, in trackpad widths and heights.
    pub max_distance: f32,
    /// Longest tap, in seconds.
    pub max_time: f64,
}

impl GestureConfig {
    fn matches(&self, touches: usize) -> bool {
        if self.allow_more {
            touches >= self.fingers
        } else {
            touches == self.fingers
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Button {
    Down,
    Up,
}

#[derive(Default, Debug)]
pub struct Gesture {
    /// The configured number of fingers is on the trackpad now.
    fingers_down: bool,
    /// A physical press was rewritten, so its release must be rewritten too.
    converted_press: bool,
    touch_start: Option<f64>,
    /// The next matching frame sets the start position.
    awaiting_start: bool,
    start: Point,
    end: Point,
    last_physical: Option<f64>,
    last_emulated: Option<f64>,
}

type Point = (f32, f32);

impl Gesture {
    /// Handles one touch frame. Returns true when a tap ended and a middle click should be posted.
    pub fn frame(&mut self, config: &GestureConfig, now: f64, touches: &[Point]) -> bool {
        let count = touches.len();
        self.fingers_down = config.matches(count);
        if !config.tap_to_click {
            self.touch_start = None;
            return false;
        }
        if count == 0 {
            return self.touch_ended(config, now);
        }
        match self.touch_start {
            None => {
                self.touch_start = Some(now);
                self.awaiting_start = true;
                self.start = (0.0, 0.0);
            }
            // The fingers have to land together, within the tap time.
            Some(start) if self.awaiting_start && now - start > config.max_time => {
                self.awaiting_start = false;
            }
            Some(_) => {}
        }
        if count < config.fingers {
            return false;
        }
        if !config.allow_more && count > config.fingers {
            self.awaiting_start = false;
            self.start = (0.0, 0.0);
            return false;
        }
        let sum = touches[..config.fingers]
            .iter()
            .fold((0.0, 0.0), |sum, touch| (sum.0 + touch.0, sum.1 + touch.1));
        if self.awaiting_start {
            self.awaiting_start = false;
            self.start = sum;
        }
        self.end = sum;
        false
    }

    fn touch_ended(&mut self, config: &GestureConfig, now: f64) -> bool {
        let Some(started) = self.touch_start.take() else {
            return false;
        };
        let within = |time: Option<f64>, limit: f64| time.is_some_and(|time| now - time <= limit);
        let travel = (self.start.0 - self.end.0).abs() + (self.start.1 - self.end.1).abs();
        if self.start == (0.0, 0.0)
            || now - started > config.max_time
            || travel >= config.max_distance
            // A physical middle click just happened with the same fingers.
            || within(self.last_physical, config.max_time * 0.75)
            // Debounce, for example when two devices report the same touch.
            || within(self.last_emulated, config.max_time * 0.3)
        {
            return false;
        }
        self.last_emulated = Some(now);
        true
    }

    /// Forgets the current touch, for example while an ignored app is in front.
    pub fn cancel_touch(&mut self) {
        self.fingers_down = false;
        self.awaiting_start = false;
        self.touch_start = None;
        self.start = (0.0, 0.0);
    }

    /// Handles a physical left or right button event. Returns true when it should become a
    /// middle button event. A rewritten press always gets a rewritten release, even if the app in
    /// front became an ignored one in between.
    pub fn button(&mut self, now: f64, button: Button, ignored_app: bool) -> bool {
        match button {
            Button::Down if self.fingers_down && !ignored_app => {
                self.fingers_down = false;
                self.converted_press = true;
                self.last_physical = Some(now);
                true
            }
            Button::Down => false,
            Button::Up => std::mem::take(&mut self.converted_press),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn config() -> GestureConfig {
        GestureConfig {
            fingers: 3,
            allow_more: false,
            tap_to_click: true,
            max_distance: 0.05,
            max_time: 0.3,
        }
    }

    fn touches(count: usize, x: f32) -> Vec<Point> {
        (0..count)
            .map(|finger| (x + finger as f32 * 0.1, 0.5))
            .collect()
    }

    fn tap(gesture: &mut Gesture, config: &GestureConfig, at: f64, count: usize) -> bool {
        assert!(!gesture.frame(config, at, &touches(count, 0.3)));
        assert!(!gesture.frame(config, at + 0.05, &touches(count, 0.3)));
        gesture.frame(config, at + 0.1, &[])
    }

    #[test]
    fn three_finger_tap_clicks_once() {
        let mut gesture = Gesture::default();
        assert!(tap(&mut gesture, &config(), 1.0, 3));
        assert!(!gesture.frame(&config(), 1.11, &[]));
    }

    #[test]
    fn only_the_configured_count_taps() {
        for count in [1, 2, 4, 5] {
            assert!(
                !tap(&mut Gesture::default(), &config(), 1.0, count),
                "{count} fingers"
            );
        }
        let four = GestureConfig {
            fingers: 4,
            ..config()
        };
        assert!(tap(&mut Gesture::default(), &four, 1.0, 4));
        assert!(!tap(&mut Gesture::default(), &four, 1.0, 3));
    }

    #[test]
    fn more_fingers_only_when_allowed() {
        let more = GestureConfig {
            allow_more: true,
            ..config()
        };
        assert!(tap(&mut Gesture::default(), &more, 1.0, 5));
        assert!(!tap(&mut Gesture::default(), &more, 1.0, 2));
    }

    #[test]
    fn staggered_landing_and_lifting_is_a_tap() {
        let (config, mut gesture) = (config(), Gesture::default());
        for (at, count) in [
            (1.0, 1),
            (1.02, 2),
            (1.04, 3),
            (1.08, 3),
            (1.1, 2),
            (1.12, 1),
        ] {
            assert!(!gesture.frame(&config, at, &touches(count, 0.3)));
        }
        assert!(gesture.frame(&config, 1.14, &[]));
    }

    #[test]
    fn a_fourth_finger_cancels() {
        let (config, mut gesture) = (config(), Gesture::default());
        for (at, count) in [(1.0, 3), (1.05, 4), (1.1, 3)] {
            assert!(!gesture.frame(&config, at, &touches(count, 0.3)));
        }
        assert!(!gesture.frame(&config, 1.15, &[]));
    }

    #[test]
    fn long_touch_is_not_a_tap() {
        let (config, mut gesture) = (config(), Gesture::default());
        gesture.frame(&config, 1.0, &touches(3, 0.3));
        gesture.frame(&config, 1.4, &touches(3, 0.3));
        assert!(!gesture.frame(&config, 1.41, &[]));
    }

    #[test]
    fn fingers_that_land_late_are_not_a_tap() {
        let (config, mut gesture) = (config(), Gesture::default());
        gesture.frame(&config, 1.0, &touches(1, 0.3));
        gesture.frame(&config, 1.35, &touches(3, 0.3));
        assert!(!gesture.frame(&config, 1.4, &[]));
    }

    #[test]
    fn swipe_is_not_a_tap() {
        let (config, mut gesture) = (config(), Gesture::default());
        gesture.frame(&config, 1.0, &touches(3, 0.3));
        gesture.frame(&config, 1.1, &touches(3, 0.4));
        assert!(!gesture.frame(&config, 1.15, &[]));
        // The travel is summed over the fingers: 3 * 0.01 is still a tap.
        gesture.frame(&config, 2.0, &touches(3, 0.3));
        gesture.frame(&config, 2.1, &touches(3, 0.31));
        assert!(gesture.frame(&config, 2.15, &[]));
    }

    #[test]
    fn tap_to_click_off_still_rewrites_physical_clicks() {
        let config = GestureConfig {
            tap_to_click: false,
            ..config()
        };
        let mut gesture = Gesture::default();
        assert!(!tap(&mut gesture, &config, 1.0, 3));
        gesture.frame(&config, 2.0, &touches(3, 0.3));
        assert!(gesture.button(2.05, Button::Down, false));
        assert!(gesture.button(2.1, Button::Up, false));
    }

    #[test]
    fn physical_click_does_not_also_tap() {
        let (config, mut gesture) = (config(), Gesture::default());
        gesture.frame(&config, 1.0, &touches(3, 0.3));
        assert!(gesture.button(1.05, Button::Down, false));
        assert!(gesture.button(1.1, Button::Up, false));
        assert!(!gesture.frame(&config, 1.15, &[]));
        assert!(tap(&mut gesture, &config, 2.0, 3));
    }

    #[test]
    fn normal_clicks_pass_through() {
        let (config, mut gesture) = (config(), Gesture::default());
        for count in [0, 1, 2, 4] {
            gesture.frame(&config, 1.0, &touches(count, 0.3));
            assert!(!gesture.button(1.0, Button::Down, false));
            assert!(!gesture.button(1.1, Button::Up, false));
        }
    }

    #[test]
    fn release_matches_press_after_switching_to_an_ignored_app() {
        let (config, mut gesture) = (config(), Gesture::default());
        gesture.frame(&config, 1.0, &touches(3, 0.3));
        assert!(gesture.button(1.05, Button::Down, false));
        gesture.cancel_touch();
        assert!(gesture.button(1.1, Button::Up, true));
        gesture.frame(&config, 2.0, &touches(3, 0.3));
        assert!(!gesture.button(2.05, Button::Down, true));
        assert!(!gesture.button(2.1, Button::Up, true));
    }

    #[test]
    fn cancelled_touch_does_not_tap() {
        let (config, mut gesture) = (config(), Gesture::default());
        gesture.frame(&config, 1.0, &touches(3, 0.3));
        gesture.cancel_touch();
        assert!(!gesture.frame(&config, 1.1, &[]));
    }

    #[test]
    fn repeated_taps_are_debounced() {
        let (config, mut gesture) = (config(), Gesture::default());
        assert!(tap(&mut gesture, &config, 1.0, 3));
        gesture.frame(&config, 1.12, &touches(3, 0.3));
        assert!(!gesture.frame(&config, 1.15, &[]));
        assert!(tap(&mut gesture, &config, 1.4, 3));
    }
}
