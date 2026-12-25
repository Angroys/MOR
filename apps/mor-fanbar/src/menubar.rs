// SPDX-License-Identifier: GPL-3.0-only

//! The menu bar item. It only ever holds a read-only SMC connection.

use std::cell::{Cell, OnceCell, RefCell};
use std::sync::Arc;

use objc2::rc::Retained;
use objc2::runtime::ProtocolObject;
use objc2::{DefinedClass, MainThreadMarker, MainThreadOnly, define_class, msg_send, sel};
use objc2_app_kit::{
    NSApplication, NSApplicationActivationPolicy, NSFont, NSFontWeightRegular, NSMenu,
    NSMenuDelegate, NSMenuItem, NSStatusBar, NSStatusItem, NSVariableStatusItemLength, NSWorkspace,
    NSWorkspaceScreensDidSleepNotification, NSWorkspaceScreensDidWakeNotification,
};
use objc2_foundation::{
    NSNotification, NSObject, NSObjectProtocol, NSRunLoop, NSRunLoopCommonModes, NSString, NSTimer,
    ns_string,
};

use crate::driver::{Fan, read_actual, read_fans};
use crate::sensors::{SensorReader, Temperatures};
use crate::smc::AppleSmc;

const REFRESH_SECONDS: f64 = 5.0;
/// Lets macOS combine this wake-up with others.
const TOLERANCE_SECONDS: f64 = 2.0;

struct Ivars {
    smc: Arc<AppleSmc>,
    sensors: RefCell<SensorReader>,
    fan_count: usize,
    title: RefCell<String>,
    item: OnceCell<Retained<NSStatusItem>>,
    rows: OnceCell<Vec<Retained<NSMenuItem>>>,
    timer: RefCell<Option<Retained<NSTimer>>>,
    menu_open: Cell<bool>,
}

define_class!(
    // SAFETY: NSObject has no subclassing requirements and this type has no Drop.
    #[unsafe(super(NSObject))]
    #[thread_kind = MainThreadOnly]
    #[name = "MorFanbarDelegate"]
    #[ivars = Ivars]
    struct Delegate;

    unsafe impl NSObjectProtocol for Delegate {}

    unsafe impl NSMenuDelegate for Delegate {
        #[unsafe(method(menuWillOpen:))]
        fn menu_will_open(&self, _menu: &NSMenu) {
            self.ivars().menu_open.set(true);
            self.refresh_menu();
        }

        #[unsafe(method(menuDidClose:))]
        fn menu_did_close(&self, _menu: &NSMenu) {
            self.ivars().menu_open.set(false);
        }
    }

    impl Delegate {
        #[unsafe(method(tick:))]
        fn tick(&self, _timer: &NSTimer) {
            self.refresh();
        }

        #[unsafe(method(screensDidSleep:))]
        fn screens_did_sleep(&self, _notification: &NSNotification) {
            if let Some(timer) = self.ivars().timer.take() {
                timer.invalidate();
            }
        }

        #[unsafe(method(screensDidWake:))]
        fn screens_did_wake(&self, _notification: &NSNotification) {
            self.start_timer();
        }
    }
);

impl Delegate {
    fn new(mtm: MainThreadMarker, ivars: Ivars) -> Retained<Self> {
        let this = Self::alloc(mtm).set_ivars(ivars);
        // SAFETY: NSObject's init takes no arguments and returns the initialised object.
        unsafe { msg_send![super(this), init] }
    }

    fn start_timer(&self) {
        self.refresh();
        // SAFETY: the target responds to `tick:`, which takes the timer. The timer keeps the
        // delegate alive, which lives as long as the program anyway.
        let timer = unsafe {
            NSTimer::timerWithTimeInterval_target_selector_userInfo_repeats(
                REFRESH_SECONDS,
                self,
                sel!(tick:),
                None,
                true,
            )
        };
        timer.setTolerance(TOLERANCE_SECONDS);
        // Common modes, so that an open menu stays live.
        // SAFETY: the mode is a constant provided by Foundation.
        unsafe { NSRunLoop::currentRunLoop().addTimer_forMode(&timer, NSRunLoopCommonModes) };
        if let Some(old) = self.ivars().timer.replace(Some(timer)) {
            old.invalidate();
        }
    }

    fn refresh(&self) {
        let ivars = self.ivars();
        let hottest = ivars.sensors.borrow_mut().cpu_hottest();
        let speeds: Vec<_> = (0..ivars.fan_count)
            .map(|i| read_actual(&*ivars.smc, i).ok())
            .collect();
        let title = title(hottest, &speeds);
        // Redrawing the menu bar costs more than reading the sensors.
        if *ivars.title.borrow() != title {
            if let Some(button) = ivars.item.get().and_then(|item| item.button(self.mtm())) {
                button.setTitle(&NSString::from_str(&title));
            }
            ivars.title.replace(title);
        }
        if ivars.menu_open.get() {
            self.refresh_menu();
        }
    }

    fn refresh_menu(&self) {
        let ivars = self.ivars();
        let temperatures = ivars.sensors.borrow_mut().read();
        let fans = read_fans(&*ivars.smc).unwrap_or_default();
        let lines = menu_lines(&temperatures, &fans, ivars.fan_count);
        for (row, line) in ivars.rows.get().into_iter().flatten().zip(lines) {
            row.setTitle(&NSString::from_str(&line));
        }
    }
}

fn title(hottest: Option<f64>, speeds: &[Option<f32>]) -> String {
    let mut title = hottest.map_or("--°".into(), |celsius| format!("{celsius:.0}°"));
    // The fastest fan is enough here; the menu lists them all. Tens of rpm are only noise.
    if !speeds.is_empty() {
        match speeds.iter().flatten().copied().reduce(f32::max) {
            Some(rpm) => title += &format!(" {:.0} rpm", (rpm / 50.0).round() * 50.0),
            None => title += " -- rpm",
        }
    }
    title
}

/// Always the same number of lines, so that menu rows can be reused.
fn menu_lines(t: &Temperatures, fans: &[Fan], fan_count: usize) -> Vec<String> {
    let degrees = |value: Option<f64>| value.map_or("--".into(), |c| format!("{c:.0} °C"));
    let mut lines = vec![
        format!(
            "CPU: {} (hottest {})",
            degrees(t.cpu),
            degrees(t.cpu_hottest)
        ),
        format!("GPU: {}", degrees(t.gpu)),
        format!("SSD: {}", degrees(t.ssd)),
        format!("Battery: {}", degrees(t.battery)),
    ];
    for i in 0..fan_count {
        lines.push(match fans.get(i) {
            Some(f) => format!(
                "Fan {}: {:.0} rpm ({:.0} to {:.0})",
                i + 1,
                f.actual,
                f.minimum,
                f.maximum
            ),
            None => format!("Fan {}: --", i + 1),
        });
    }
    if fan_count == 0 {
        lines.push("This Mac has no fans".into());
    }
    lines
}

pub fn run(smc: Arc<AppleSmc>) -> Result<(), String> {
    let mtm = MainThreadMarker::new().ok_or("the menu bar needs the main thread")?;
    let fan_count = crate::driver::fan_count(&*smc).map_err(|e| e.to_string())?;
    let app = NSApplication::sharedApplication(mtm);
    app.setActivationPolicy(NSApplicationActivationPolicy::Accessory);

    let delegate = Delegate::new(
        mtm,
        Ivars {
            sensors: RefCell::new(SensorReader::new(smc.clone(), true)),
            smc,
            fan_count,
            title: RefCell::default(),
            item: OnceCell::new(),
            rows: OnceCell::new(),
            timer: RefCell::default(),
            menu_open: Cell::new(false),
        },
    );

    let menu = NSMenu::new(mtm);
    menu.setAutoenablesItems(false);
    menu.setDelegate(Some(ProtocolObject::from_ref(&*delegate)));
    let rows: Vec<_> = menu_lines(&Temperatures::default(), &[], fan_count)
        .iter()
        .map(|line| {
            let row = NSMenuItem::new(mtm);
            row.setTitle(&NSString::from_str(line));
            row.setEnabled(false);
            menu.addItem(&row);
            row
        })
        .collect();
    menu.addItem(&NSMenuItem::separatorItem(mtm));
    // SAFETY: `terminate:` is an NSApplication action, reached through the responder chain.
    unsafe {
        menu.addItemWithTitle_action_keyEquivalent(
            ns_string!("Quit mor-fanbar"),
            Some(sel!(terminate:)),
            ns_string!("q"),
        )
    };

    let item = NSStatusBar::systemStatusBar().statusItemWithLength(NSVariableStatusItemLength);
    item.setMenu(Some(&menu));
    if let Some(button) = item.button(mtm) {
        // Digits of equal width stop the item from jittering.
        // SAFETY: the weight is a constant provided by AppKit.
        let font =
            unsafe { NSFont::monospacedDigitSystemFontOfSize_weight(0.0, NSFontWeightRegular) };
        button.setFont(Some(&font));
    }
    let ivars = delegate.ivars();
    let _ = ivars.item.set(item);
    let _ = ivars.rows.set(rows);

    let center = NSWorkspace::sharedWorkspace().notificationCenter();
    // SAFETY: the delegate outlives the run loop and both selectors take a notification.
    unsafe {
        center.addObserver_selector_name_object(
            &delegate,
            sel!(screensDidSleep:),
            Some(NSWorkspaceScreensDidSleepNotification),
            None,
        );
        center.addObserver_selector_name_object(
            &delegate,
            sel!(screensDidWake:),
            Some(NSWorkspaceScreensDidWakeNotification),
            None,
        );
    }
    delegate.start_timer();
    app.run();
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn titles_cover_fanless_and_unreadable_macs() {
        assert_eq!(title(Some(51.6), &[]), "52°");
        assert_eq!(title(None, &[None]), "--° -- rpm");
        assert_eq!(
            title(Some(60.0), &[Some(1512.0), Some(0.0)]),
            "60° 1500 rpm"
        );
        assert_eq!(title(Some(60.0), &[Some(0.0)]), "60° 0 rpm");
    }

    #[test]
    fn the_number_of_menu_lines_never_changes() {
        for count in [0, 1, 2] {
            let empty = menu_lines(&Temperatures::default(), &[], count).len();
            assert_eq!(empty, 4 + count.max(1));
        }
    }
}
