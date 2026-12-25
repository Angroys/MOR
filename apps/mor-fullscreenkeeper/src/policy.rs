//! Decisions about recording and restoring full screen: no system calls, so they can be tested.
//! Ported from Policy.c. Times are seconds on any clock that never goes back.

/// How long after launch an app may still be put in full screen.
pub const RESTORE_WINDOW: f64 = 15.0;
/// How long after a write the result is read.
pub const READ_BACK_DELAY: f64 = 1.2;
/// How long an app's windows must stay unchanged before the next write.
const SETTLE_DELAY: f64 = 1.0;
const MAX_ATTEMPTS: u32 = 5;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum WindowState {
    Unknown,
    Windowed,
    Fullscreen,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RecordAction {
    Nothing,
    Fullscreen,
    Windowed,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RestoreAction {
    Wait,
    Settle,
    Write,
    Complete,
    GiveUp,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FnFAction {
    Pass,
    Swallow,
    Toggle,
}

/// What matters about a window when choosing which one to restore.
#[derive(Clone, Copy, Debug, Default)]
pub struct RestoreWindow {
    pub standard: bool,
    pub minimized: bool,
    pub main: bool,
    pub focused: bool,
    pub has_children: bool,
}

/// Picks the main window, then the focused one, then the first, among usable windows.
pub fn restore_window_index(windows: &[RestoreWindow]) -> Option<usize> {
    let find = |wanted: fn(&RestoreWindow) -> bool| {
        windows.iter().position(|window| {
            window.standard && !window.minimized && window.has_children && wanted(window)
        })
    };
    find(|window| window.main)
        .or_else(|| find(|window| window.focused))
        .or_else(|| find(|_| true))
}

pub fn combine_windows(accumulated: WindowState, window: WindowState) -> WindowState {
    use WindowState::{Fullscreen, Unknown, Windowed};
    match (accumulated, window) {
        (Fullscreen, _) | (_, Fullscreen) => Fullscreen,
        (Unknown, _) | (_, Unknown) => Unknown,
        (Windowed, Windowed) => Windowed,
    }
}

/// Switching to an app that is already remembered says nothing new.
pub fn should_query_space_change(previous: i32, frontmost: i32, saved: WindowState) -> bool {
    previous == frontmost || saved != WindowState::Fullscreen
}

/// `protected` apps failed to restore, so their window is not a choice of the user.
pub fn record_action(
    saved: WindowState,
    observed: WindowState,
    restoring: bool,
    protected: bool,
) -> RecordAction {
    if restoring || observed == WindowState::Unknown || saved == observed {
        RecordAction::Nothing
    } else if observed == WindowState::Fullscreen {
        RecordAction::Fullscreen
    } else if !protected && saved == WindowState::Fullscreen {
        RecordAction::Windowed
    } else {
        RecordAction::Nothing
    }
}

/// At startup a window is no evidence that the user left full screen.
pub fn startup_record_action(saved: WindowState, observed: WindowState) -> RecordAction {
    if observed == WindowState::Fullscreen && saved != observed {
        RecordAction::Fullscreen
    } else {
        RecordAction::Nothing
    }
}

/// The progress of putting one launched app in full screen.
#[derive(Clone, Copy, Debug)]
pub struct RestorePolicy {
    pub pending: bool,
    pub awaiting_read_back: bool,
    pub settling: bool,
    pub waiting_for_window: bool,
    /// Writes of the full-screen attribute, including failed ones.
    pub attempts: u32,
    pub deadline: f64,
    pub next_attempt: f64,
}

impl RestorePolicy {
    /// `settle` is for apps that show a temporary window before their real one.
    pub fn new(saved: WindowState, newly_launched: bool, settle: bool, now: f64) -> Self {
        Self {
            pending: newly_launched && saved == WindowState::Fullscreen,
            awaiting_read_back: false,
            settling: settle,
            waiting_for_window: settle,
            attempts: 0,
            deadline: now + RESTORE_WINDOW,
            next_attempt: now,
        }
    }

    fn finish(&mut self, action: RestoreAction) -> RestoreAction {
        self.pending = false;
        action
    }

    pub fn attempts_left(&self) -> bool {
        self.attempts < MAX_ATTEMPTS
    }

    /// Reports the first standard window. Returns true when settling starts.
    pub fn standard_window(&mut self, now: f64, standard: bool) -> bool {
        if !self.pending || !self.waiting_for_window || !standard || now >= self.deadline {
            return false;
        }
        self.waiting_for_window = false;
        self.next_attempt = now + SETTLE_DELAY;
        true
    }

    pub fn due(&self, now: f64) -> bool {
        self.pending
            && (now >= self.deadline
                || (!self.waiting_for_window
                    && !self.awaiting_read_back
                    && now >= self.next_attempt))
    }

    pub fn attempt(
        &mut self,
        now: f64,
        frontmost: bool,
        focused: WindowState,
        writable: bool,
    ) -> RestoreAction {
        if !self.due(now) {
            return RestoreAction::Wait;
        }
        if now >= self.deadline || !self.attempts_left() {
            return self.finish(RestoreAction::GiveUp);
        }
        if !frontmost || focused == WindowState::Unknown {
            return RestoreAction::Wait;
        }
        if focused == WindowState::Fullscreen {
            return self.finish(RestoreAction::Complete);
        }
        if !writable {
            return self.finish(RestoreAction::GiveUp);
        }
        self.settling = false;
        self.attempts += 1;
        self.awaiting_read_back = true;
        self.next_attempt = now + READ_BACK_DELAY;
        RestoreAction::Write
    }

    pub fn read_back(&mut self, now: f64, observed: WindowState) -> RestoreAction {
        if !self.pending {
            return RestoreAction::Wait;
        }
        if now >= self.deadline {
            return self.finish(RestoreAction::GiveUp);
        }
        if !self.awaiting_read_back {
            return RestoreAction::Wait;
        }
        self.awaiting_read_back = false;
        self.next_attempt = now;
        if observed == WindowState::Fullscreen {
            return self.finish(RestoreAction::Complete);
        }
        if !self.attempts_left() {
            return self.finish(RestoreAction::GiveUp);
        }
        self.settling = true;
        self.next_attempt = now + SETTLE_DELAY;
        RestoreAction::Settle
    }

    /// Reports that the app's windows changed. Returns true when settling starts over.
    pub fn window_event(&mut self, now: f64, fullscreen_destroyed: bool) -> bool {
        if !self.pending || (!self.settling && !(fullscreen_destroyed && self.attempts > 0)) {
            return false;
        }
        self.settling = true;
        self.awaiting_read_back = false;
        self.next_attempt = now + SETTLE_DELAY;
        true
    }
}

pub const KEY_F: i64 = 3;
pub const FLAG_SHIFT: u64 = 1 << 17;
pub const FLAG_CONTROL: u64 = 1 << 18;
pub const FLAG_OPTION: u64 = 1 << 19;
pub const FLAG_COMMAND: u64 = 1 << 20;
pub const FLAG_FUNCTION: u64 = 1 << 23;

/// A keyboard event, as far as fn-F is concerned.
#[derive(Clone, Copy, Debug)]
pub struct Key {
    pub code: i64,
    pub flags: u64,
    pub down: bool,
    pub repeat: bool,
}

/// `swallowed_down` means that the press was taken, so repeats and the release are taken too.
pub fn fn_f_action(key: Key, unknown_or_self: bool, swallowed_down: bool) -> FnFAction {
    let modifiers = FLAG_SHIFT | FLAG_CONTROL | FLAG_OPTION | FLAG_COMMAND;
    if key.code != KEY_F {
        FnFAction::Pass
    } else if swallowed_down {
        FnFAction::Swallow
    } else if !key.down
        || key.repeat
        || unknown_or_self
        || key.flags & FLAG_FUNCTION == 0
        || key.flags & modifiers != 0
    {
        FnFAction::Pass
    } else {
        FnFAction::Toggle
    }
}

/// Ported from Tests/main.c, one test per function there.
#[cfg(test)]
mod tests {
    use super::RestoreAction::{Complete, GiveUp, Settle, Wait, Write};
    use super::WindowState::{Fullscreen, Unknown, Windowed};
    use super::*;

    const STATES: [WindowState; 3] = [Unknown, Windowed, Fullscreen];

    fn launched(settle: bool, now: f64) -> RestorePolicy {
        RestorePolicy::new(Fullscreen, true, settle, now)
    }

    #[test]
    fn settled_window_choice() {
        let usable = RestoreWindow {
            standard: true,
            has_children: true,
            ..Default::default()
        };
        let mut windows = [
            usable,
            RestoreWindow {
                focused: true,
                ..usable
            },
            RestoreWindow {
                main: true,
                ..usable
            },
        ];
        assert_eq!(restore_window_index(&windows), Some(2));
        windows[2].has_children = false;
        assert_eq!(restore_window_index(&windows), Some(1));
        windows[1].focused = false;
        assert_eq!(restore_window_index(&windows), Some(0));
        windows[0].minimized = true;
        assert_eq!(restore_window_index(&windows), Some(1));
        windows[1].standard = false;
        assert_eq!(restore_window_index(&windows), None);
        windows[0].minimized = false;
        windows[0].has_children = false;
        windows[1].has_children = false;
        windows[1].standard = true;
        assert_eq!(restore_window_index(&windows), None);
        assert_eq!(restore_window_index(&[]), None);
    }

    #[test]
    fn switching_fullscreen_apps() {
        assert!(!should_query_space_change(100, 101, Fullscreen));
        assert!(!should_query_space_change(101, 100, Fullscreen));
    }

    #[test]
    fn same_app_changes_space() {
        for saved in STATES {
            assert!(should_query_space_change(100, 100, saved));
        }
    }

    #[test]
    fn switching_windowed_or_unknown() {
        assert!(should_query_space_change(100, 101, Windowed));
        assert!(should_query_space_change(100, 101, Unknown));
    }

    #[test]
    fn second_window() {
        let windows = combine_windows(combine_windows(Windowed, Fullscreen), Windowed);
        assert_eq!(windows, Fullscreen);
        assert_eq!(
            record_action(Fullscreen, windows, false, false),
            RecordAction::Nothing
        );
        assert_eq!(combine_windows(Windowed, Unknown), Unknown);
        assert_eq!(combine_windows(Unknown, Fullscreen), Fullscreen);
        assert_eq!(combine_windows(Fullscreen, Unknown), Fullscreen);
    }

    #[test]
    fn immediate_exit() {
        // A successful windowed observation removes the entry before a quick quit.
        assert_eq!(
            record_action(Fullscreen, Windowed, false, false),
            RecordAction::Windowed
        );
        assert_eq!(
            record_action(Windowed, Windowed, false, false),
            RecordAction::Nothing
        );
        assert_eq!(
            record_action(Fullscreen, Unknown, false, false),
            RecordAction::Nothing
        );
        assert_eq!(
            record_action(Fullscreen, Fullscreen, false, false),
            RecordAction::Nothing
        );
        assert_eq!(
            record_action(Fullscreen, Windowed, true, false),
            RecordAction::Nothing
        );
        assert_eq!(
            record_action(Fullscreen, Windowed, false, true),
            RecordAction::Nothing
        );
        assert_eq!(
            record_action(Unknown, Windowed, false, false),
            RecordAction::Nothing
        );
    }

    #[test]
    fn windowed_launch() {
        let mut policy = RestorePolicy::new(Windowed, true, false, 0.0);
        assert!(!policy.pending);
        assert_eq!(policy.attempt(0.0, true, Windowed, true), Wait);
        assert_eq!(policy.attempts, 0);
    }

    #[test]
    fn exhausted_restore() {
        let mut policy = launched(false, 0.0);
        for attempt in 0..5 {
            let time = f64::from(attempt) * 2.25;
            assert_eq!(policy.attempt(time, true, Windowed, true), Write);
            assert_eq!(policy.attempts, attempt + 1);
            assert_eq!(
                record_action(Fullscreen, Windowed, policy.pending, false),
                RecordAction::Nothing
            );
            for event in 0..10 {
                let time = time + f64::from(event) * 0.1;
                assert_eq!(policy.attempt(time, true, Windowed, true), Wait);
            }
            assert_eq!(policy.attempt(time + 1.25, true, Windowed, true), Wait);
            let expected = if attempt == 4 { GiveUp } else { Settle };
            assert_eq!(policy.read_back(time + 1.25, Windowed), expected);
        }
        assert!(!policy.pending && policy.attempts == 5);
        assert_eq!(policy.attempt(15.0, true, Windowed, true), Wait);
        assert_eq!(policy.attempts, 5);
        assert_eq!(
            record_action(Fullscreen, Windowed, false, true),
            RecordAction::Nothing
        );
    }

    #[test]
    fn already_fullscreen() {
        let mut policy = launched(false, 0.0);
        assert_eq!(policy.attempt(0.0, true, Fullscreen, false), Complete);
        assert!(!policy.pending);
        assert_eq!(policy.attempts, 0);
        assert_eq!(policy.attempt(3.0, true, Windowed, true), Wait);
    }

    #[test]
    fn startup() {
        for saved in STATES {
            let mut policy = RestorePolicy::new(saved, false, false, 0.0);
            assert!(!policy.pending);
            assert_eq!(policy.attempt(0.0, true, Windowed, true), Wait);
            assert_eq!(policy.attempts, 0);
        }
        assert_eq!(
            record_action(Unknown, Fullscreen, false, false),
            RecordAction::Fullscreen
        );
        assert_eq!(
            record_action(Unknown, Windowed, false, false),
            RecordAction::Nothing
        );
        assert_eq!(
            record_action(Windowed, Windowed, false, false),
            RecordAction::Nothing
        );
    }

    #[test]
    fn startup_preserves_memory() {
        for saved in STATES {
            assert_eq!(
                startup_record_action(saved, Windowed),
                RecordAction::Nothing
            );
            assert_eq!(startup_record_action(saved, Unknown), RecordAction::Nothing);
            let expected = if saved == Fullscreen {
                RecordAction::Nothing
            } else {
                RecordAction::Fullscreen
            };
            assert_eq!(startup_record_action(saved, Fullscreen), expected);
        }
    }

    #[test]
    fn deadlines_and_read_back() {
        let mut policy = launched(false, 10.0);
        assert_eq!(policy.attempt(10.0, false, Windowed, true), Wait);
        assert_eq!(policy.attempts, 0);
        assert_eq!(policy.attempt(10.4, true, Windowed, true), Write);
        assert_eq!(policy.attempts, 1);
        assert_eq!(policy.attempt(11.0, true, Windowed, true), Wait);
        assert_eq!(policy.attempts, 1);
        assert_eq!(policy.read_back(11.0, Windowed), Settle);
        assert!(!policy.awaiting_read_back);
        assert_eq!(policy.next_attempt, 12.0);
        assert!(!policy.due(11.0));
        assert_eq!(policy.read_back(11.7, Unknown), Wait);
        assert!(!policy.awaiting_read_back);
        assert!(policy.pending);
        assert_eq!(policy.attempt(12.0, true, Windowed, true), Write);
        assert_eq!(policy.attempts, 2);
        assert_eq!(policy.read_back(13.0, Fullscreen), Complete);
        assert!(!policy.pending);

        let mut policy = launched(false, 0.0);
        assert_eq!(policy.attempt(15.0, true, Windowed, true), GiveUp);
        assert_eq!(policy.attempts, 0);

        let mut policy = launched(false, 0.0);
        assert_eq!(policy.attempt(14.0, true, Windowed, true), Write);
        assert_eq!(policy.read_back(15.2, Fullscreen), GiveUp);
        assert!(!policy.pending);
    }

    #[test]
    fn early_read_back() {
        let mut policy = launched(false, 0.0);
        assert_eq!(policy.attempt(0.0, true, Windowed, true), Write);
        let now = policy.next_attempt - 0.001;
        assert!(policy.awaiting_read_back);
        assert_eq!(policy.read_back(now, Fullscreen), Complete);
        assert!(!policy.awaiting_read_back);
        assert_eq!(policy.next_attempt, now);
        assert!(!policy.pending);
        assert_eq!(policy.attempts, 1);
    }

    #[test]
    fn event_after_launch() {
        let mut policy = launched(false, 0.0);
        assert_eq!(policy.attempt(0.0, false, Unknown, false), Wait);
        assert!(policy.due(0.01));
        assert_eq!(policy.attempt(0.01, true, Windowed, true), Write);
        assert_eq!(policy.attempts, 1);
    }

    #[test]
    fn waits_preserve_attempts() {
        let mut policy = launched(false, 0.0);
        for event in 0..1400 {
            let time = f64::from(event) * 0.01;
            assert_eq!(policy.attempt(time, false, Windowed, true), Wait);
            assert_eq!(policy.attempt(time, true, Unknown, false), Wait);
            assert!(policy.attempts == 0 && policy.next_attempt == 0.0 && policy.pending);
        }
        assert_eq!(policy.attempt(14.0, true, Windowed, true), Write);
        assert_eq!(policy.attempts, 1);
    }

    #[test]
    fn unsupported_and_unknown() {
        let mut policy = launched(false, 0.0);
        assert_eq!(policy.attempt(0.0, true, Windowed, false), GiveUp);
        assert_eq!(policy.attempts, 0);
        assert_eq!(
            record_action(Fullscreen, Windowed, false, true),
            RecordAction::Nothing
        );
        assert_eq!(
            record_action(Fullscreen, Unknown, false, false),
            RecordAction::Nothing
        );
        let mut policy = launched(false, 0.0);
        for time in [0.0, 3.0, 6.0, 9.0, 12.0] {
            assert_eq!(policy.attempt(time, true, Unknown, false), Wait);
        }
        assert_eq!(policy.attempt(15.0, true, Unknown, false), GiveUp);
        assert!(policy.attempts == 0 && !policy.pending);
    }

    #[test]
    fn restore_settling() {
        let mut policy = launched(false, 0.0);
        assert!(!policy.window_event(0.0, true));
        assert_eq!(policy.attempt(0.0, true, Windowed, true), Write);
        assert!(!policy.window_event(0.5, false));
        assert_eq!(policy.read_back(1.2, Fullscreen), Complete);
        assert!(!policy.settling && policy.attempts == 1);

        let mut policy = launched(false, 0.0);
        assert_eq!(policy.attempt(0.0, true, Windowed, true), Write);
        assert_eq!(policy.read_back(1.2, Unknown), Settle);
        assert!(policy.settling && !policy.due(2.199));
        assert!(policy.window_event(2.0, false));
        assert!(policy.next_attempt == 3.0 && !policy.due(2.999));
        assert!(policy.window_event(2.5, true));
        assert_eq!(policy.next_attempt, 3.5);
        assert_eq!(policy.attempt(3.5, false, Windowed, true), Wait);
        assert_eq!(policy.attempt(3.5, true, Windowed, true), Write);
        assert!(!policy.settling && policy.attempts == 2);

        assert!(policy.window_event(14.5, true));
        assert!(!policy.awaiting_read_back && policy.next_attempt == 15.5);
        assert_eq!(policy.attempt(15.0, true, Windowed, true), GiveUp);
        assert!(!policy.pending && policy.attempts == 2);
    }

    #[test]
    fn remembered_settling() {
        for settle in [false, true] {
            let mut removed = RestorePolicy::new(Windowed, true, settle, 0.0);
            assert!(!removed.pending && !removed.due(0.0));
            assert!(!removed.window_event(0.0, true));
            let added = launched(settle, 1.0);
            assert!(added.pending);
            assert!(added.settling == settle && added.waiting_for_window == settle);
            assert_eq!(added.due(1.0), !settle);
        }

        let mut policy = launched(true, 0.0);
        assert!(policy.settling && policy.waiting_for_window);
        for time in (0..15).map(f64::from) {
            assert!(!policy.standard_window(time, false));
            assert_eq!(policy.attempt(time, true, Unknown, false), Wait);
            assert!(policy.window_event(time, false));
            assert!(!policy.due(time));
        }
        assert_eq!(policy.attempt(15.0, true, Unknown, false), GiveUp);
        assert_eq!(policy.attempts, 0);

        let mut policy = launched(true, 0.0);
        assert!(policy.standard_window(5.0, true));
        assert!(!policy.standard_window(5.5, true));
        assert_eq!(policy.attempt(5.999, true, Windowed, true), Wait);
        assert!(policy.window_event(5.9, false));
        assert_eq!(policy.attempt(6.0, true, Windowed, true), Wait);
        assert_eq!(policy.attempt(6.9, false, Windowed, true), Wait);
        assert_eq!(policy.attempt(6.9, true, Windowed, true), Write);
        assert!(policy.attempts == 1 && !policy.settling);
        assert_eq!(policy.read_back(8.1, Windowed), Settle);
        assert_eq!(policy.attempt(9.1, true, Windowed, true), Write);
    }

    fn press(flags: u64) -> Key {
        Key {
            code: KEY_F,
            flags,
            down: true,
            repeat: false,
        }
    }

    #[test]
    fn fn_f_modifiers() {
        assert_eq!(
            fn_f_action(press(FLAG_FUNCTION), false, false),
            FnFAction::Toggle
        );
        for modifier in [FLAG_SHIFT, FLAG_COMMAND, FLAG_CONTROL, FLAG_OPTION] {
            let key = press(FLAG_FUNCTION | modifier);
            assert_eq!(fn_f_action(key, false, false), FnFAction::Pass);
        }
        assert_eq!(fn_f_action(press(0), false, false), FnFAction::Pass);
    }

    #[test]
    fn fn_f_excluded_target() {
        let key = press(FLAG_FUNCTION);
        assert_eq!(fn_f_action(key, true, false), FnFAction::Pass);
        assert_eq!(
            fn_f_action(Key { down: false, ..key }, true, false),
            FnFAction::Pass
        );
    }

    #[test]
    fn fn_f_ignored_target() {
        // Ignored apps are only about remembering and restoring, so this is a known target.
        let key = press(FLAG_FUNCTION);
        assert_eq!(fn_f_action(key, false, false), FnFAction::Toggle);
        assert_eq!(
            fn_f_action(
                Key {
                    repeat: true,
                    ..key
                },
                false,
                true
            ),
            FnFAction::Swallow
        );
        assert_eq!(
            fn_f_action(Key { down: false, ..key }, false, true),
            FnFAction::Swallow
        );
    }

    #[test]
    fn fn_f_repeats() {
        let key = press(FLAG_FUNCTION);
        let repeat = Key {
            repeat: true,
            ..key
        };
        assert_eq!(fn_f_action(repeat, false, true), FnFAction::Swallow);
        assert_eq!(fn_f_action(key, false, true), FnFAction::Swallow);
        assert_eq!(fn_f_action(repeat, false, false), FnFAction::Pass);
        let shifted = Key {
            flags: FLAG_FUNCTION | FLAG_SHIFT,
            ..repeat
        };
        assert_eq!(fn_f_action(shifted, true, true), FnFAction::Swallow);
    }

    #[test]
    fn fn_f_key_up() {
        let up = Key {
            down: false,
            ..press(FLAG_FUNCTION)
        };
        assert_eq!(fn_f_action(up, false, true), FnFAction::Swallow);
        assert_eq!(
            fn_f_action(Key { flags: 0, ..up }, true, true),
            FnFAction::Swallow
        );
        assert_eq!(fn_f_action(up, false, false), FnFAction::Pass);
    }

    #[test]
    fn fn_f_other_keys() {
        for code in (0..128).filter(|code| *code != KEY_F) {
            let key = Key {
                code,
                ..press(FLAG_FUNCTION)
            };
            assert_eq!(fn_f_action(key, false, false), FnFAction::Pass);
            assert_eq!(
                fn_f_action(Key { down: false, ..key }, false, true),
                FnFAction::Pass
            );
        }
    }
}
