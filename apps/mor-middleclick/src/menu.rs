//! The menu bar item.

use std::cell::OnceCell;
use std::time::Duration;

use objc2::rc::Retained;
use objc2::runtime::{AnyObject, ProtocolObject, Sel};
use objc2::{DefinedClass, MainThreadMarker, MainThreadOnly, define_class, msg_send, sel};
use objc2_app_kit::{
    NSAlert, NSAlertFirstButtonReturn, NSAlertStyle, NSApplication, NSApplicationDelegate,
    NSControlStateValueOff, NSControlStateValueOn, NSImage, NSMenu, NSMenuDelegate, NSMenuItem,
    NSSquareStatusItemLength, NSStatusBar, NSStatusItem, NSStatusItemBehavior, NSWorkspace,
};
use objc2_foundation::{NSBundle, NSObject, NSObjectProtocol, NSString, NSURL, ns_string};
use objc2_service_management::{SMAppService, SMAppServiceStatus};

use crate::{controller, events, settings};

const SOURCE_URL: &str = "https://github.com/artginzburg/MiddleClick";
const CONFLICT_URL: &str =
    "https://github.com/artginzburg/MiddleClick/blob/main/docs/three-finger-drag.md";
const PRIVACY_URL: &str =
    "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility";
const MENU_FINGERS: std::ops::RangeInclusive<usize> = 2..=5;

pub struct Items {
    status: Retained<NSStatusItem>,
    permission: Retained<NSMenuItem>,
    open_privacy: Retained<NSMenuItem>,
    ignore: Retained<NSMenuItem>,
    summary: Retained<NSMenuItem>,
    tap: Retained<NSMenuItem>,
    fingers: Vec<Retained<NSMenuItem>>,
    allow_more: Retained<NSMenuItem>,
    login: Retained<NSMenuItem>,
}

define_class!(
    // SAFETY: NSObject has no subclassing requirements, and Tray does not implement Drop.
    #[unsafe(super(NSObject))]
    #[thread_kind = MainThreadOnly]
    #[name = "MORMiddleClickTray"]
    #[ivars = OnceCell<Items>]
    pub struct Tray;

    unsafe impl NSObjectProtocol for Tray {}

    unsafe impl NSApplicationDelegate for Tray {
        /// Opening the app again brings back a menu bar item that was dragged away.
        #[unsafe(method(applicationShouldHandleReopen:hasVisibleWindows:))]
        fn reopened(&self, _app: &NSApplication, _visible: bool) -> bool {
            if let Some(items) = self.ivars().get() {
                items.status.setVisible(true);
            }
            true
        }
    }

    unsafe impl NSMenuDelegate for Tray {
        #[unsafe(method(menuWillOpen:))]
        fn menu_will_open(&self, _menu: &NSMenu) {
            controller::check_permission();
            self.refresh();
        }
    }

    impl Tray {
        #[unsafe(method(toggleIgnore:))]
        fn toggle_ignore(&self, _sender: Option<&AnyObject>) {
            let app = NSWorkspace::sharedWorkspace().frontmostApplication();
            let Some(bundle) = app.and_then(|app| app.bundleIdentifier()) else { return };
            let bundle = bundle.to_string();
            controller::update_settings(|settings| {
                if !settings.ignored.remove(&bundle) {
                    settings.ignored.insert(bundle);
                }
            });
            settings::save_ignored(&controller::settings().ignored);
        }

        #[unsafe(method(toggleTap:))]
        fn toggle_tap(&self, _sender: Option<&AnyObject>) {
            let tap = !controller::settings().gesture.tap_to_click;
            controller::update_settings(|settings| settings.gesture.tap_to_click = tap);
            settings::save_tap_to_click(Some(tap));
        }

        #[unsafe(method(followSystemTap:))]
        fn follow_system_tap(&self, _sender: Option<&AnyObject>) {
            let tap = settings::system_tap_to_click();
            controller::update_settings(|settings| settings.gesture.tap_to_click = tap);
            settings::save_tap_to_click(None);
        }

        #[unsafe(method(setFingers:))]
        fn set_fingers(&self, sender: &NSMenuItem) {
            if let Ok(fingers) = usize::try_from(sender.tag()) {
                change_fingers(fingers);
            }
        }

        #[unsafe(method(toggleAllowMore:))]
        fn toggle_allow_more(&self, _sender: Option<&AnyObject>) {
            let allow = !controller::settings().gesture.allow_more;
            controller::update_settings(|settings| settings.gesture.allow_more = allow);
            settings::save_allow_more(allow);
        }

        #[unsafe(method(toggleLogin:))]
        fn toggle_login(&self, _sender: Option<&AnyObject>) {
            if events::dry_run() {
                return;
            }
            // SAFETY: plain calls on the service object of this app.
            let result = unsafe {
                let service = SMAppService::mainAppService();
                if service.status() == SMAppServiceStatus::Enabled {
                    service.unregisterAndReturnError()
                } else {
                    service.registerAndReturnError()
                }
            };
            if let Err(error) = result {
                controller::log(&format!("login item: {}", error.localizedDescription()));
            }
        }

        #[unsafe(method(openPrivacy:))]
        fn open_privacy(&self, _sender: Option<&AnyObject>) {
            open_url(PRIVACY_URL);
        }

        #[unsafe(method(openSource:))]
        fn open_source(&self, _sender: Option<&AnyObject>) {
            open_url(SOURCE_URL);
        }
    }
);

impl Tray {
    pub fn new(mtm: MainThreadMarker) -> Retained<Self> {
        let this = Self::alloc(mtm).set_ivars(OnceCell::new());
        // SAFETY: NSObject's init has this signature.
        let this: Retained<Self> = unsafe { msg_send![super(this), init] };
        let items = this.build();
        let _ = this.ivars().set(items);
        this.refresh();
        this
    }

    fn item(
        &self,
        menu: &NSMenu,
        title: &str,
        action: Option<Sel>,
        key: &str,
    ) -> Retained<NSMenuItem> {
        // SAFETY: every action is a method of this class that takes the sender.
        let item = unsafe {
            NSMenuItem::initWithTitle_action_keyEquivalent(
                NSMenuItem::alloc(self.mtm()),
                &NSString::from_str(title),
                action,
                &NSString::from_str(key),
            )
        };
        if action.is_some() {
            // SAFETY: the target lives as long as the app.
            unsafe { item.setTarget(Some(self)) };
        }
        menu.addItem(&item);
        item
    }

    fn build(&self) -> Items {
        let mtm = self.mtm();
        let menu = NSMenu::new(mtm);
        let separator = || menu.addItem(&NSMenuItem::separatorItem(mtm));

        let permission = self.item(&menu, "Missing Accessibility permission", None, "");
        let open_privacy = self.item(
            &menu,
            "Open Privacy Settings...",
            Some(sel!(openPrivacy:)),
            ",",
        );
        let ignore = self.item(&menu, "Ignore focused app", Some(sel!(toggleIgnore:)), "");
        separator();

        let summary = self.item(&menu, "", None, "");
        let tap = self.item(&menu, "Tap to click", Some(sel!(toggleTap:)), "");
        self.item(
            &menu,
            "Use the system's tap setting",
            Some(sel!(followSystemTap:)),
            "",
        );
        let fingers_item = self.item(&menu, "Fingers", None, "");
        let fingers_menu = NSMenu::new(mtm);
        let fingers = MENU_FINGERS
            .map(|count| {
                let item = self.item(
                    &fingers_menu,
                    &count.to_string(),
                    Some(sel!(setFingers:)),
                    "",
                );
                item.setTag(count as isize);
                item
            })
            .collect();
        fingers_menu.addItem(&NSMenuItem::separatorItem(mtm));
        let allow_more = self.item(
            &fingers_menu,
            "Allow more fingers",
            Some(sel!(toggleAllowMore:)),
            "",
        );
        fingers_item.setSubmenu(Some(&fingers_menu));
        separator();

        let login = self.item(&menu, "Launch at login", Some(sel!(toggleLogin:)), "");
        self.item(
            &menu,
            concat!("Version ", env!("CARGO_PKG_VERSION")),
            None,
            "",
        );
        self.item(
            &menu,
            "About the original MiddleClick...",
            Some(sel!(openSource:)),
            "",
        );
        separator();
        let quit = self.item(&menu, "Quit", None, "q");
        // SAFETY: `terminate:` goes to the application through the responder chain.
        unsafe { quit.setAction(Some(sel!(terminate:))) };
        menu.setDelegate(Some(ProtocolObject::from_ref(self)));

        let status = NSStatusBar::systemStatusBar().statusItemWithLength(NSSquareStatusItemLength);
        status.setBehavior(NSStatusItemBehavior::RemovalAllowed);
        if let Some(button) = status.button(mtm) {
            let name = ns_string!("MOR MiddleClick");
            let image = NSImage::imageWithSystemSymbolName_accessibilityDescription(
                ns_string!("computermouse"),
                Some(name),
            );
            match image {
                Some(image) => button.setImage(Some(&image)),
                None => button.setTitle(ns_string!("MC")),
            }
            button.setToolTip(Some(name));
        }
        status.setMenu(Some(&menu));
        Items {
            status,
            permission,
            open_privacy,
            ignore,
            summary,
            tap,
            fingers,
            allow_more,
            login,
        }
    }

    /// Makes the menu show the current settings.
    fn refresh(&self) {
        let Some(items) = self.ivars().get() else {
            return;
        };
        let settings = controller::settings();
        let trusted = controller::trusted();
        items.permission.setHidden(trusted);
        items.open_privacy.setHidden(trusted);
        if let Some(button) = items.status.button(self.mtm()) {
            button.setAppearsDisabled(!trusted);
        }

        let gesture = &settings.gesture;
        items.summary.setTitle(&NSString::from_str(&summary(
            gesture.tap_to_click,
            gesture.fingers,
            gesture.allow_more,
        )));
        check(&items.tap, gesture.tap_to_click);
        check(&items.allow_more, gesture.allow_more);
        for item in &items.fingers {
            check(item, usize::try_from(item.tag()) == Ok(gesture.fingers));
        }

        if let Some(app) = NSWorkspace::sharedWorkspace().frontmostApplication() {
            let name = app
                .localizedName()
                .map_or("focused app".into(), |name| name.to_string());
            items
                .ignore
                .setTitle(&NSString::from_str(&format!("Ignore {name}")));
            let bundle = app.bundleIdentifier().map(|bundle| bundle.to_string());
            check(
                &items.ignore,
                bundle.is_some_and(|bundle| settings.ignored.contains(&bundle)),
            );
        }

        // Only an app bundle can be a login item.
        let bundled = NSBundle::mainBundle().bundleIdentifier().is_some();
        items.login.setHidden(!bundled);
        if bundled {
            // SAFETY: only reads the status.
            let status = unsafe { SMAppService::mainAppService().status() };
            check(&items.login, status == SMAppServiceStatus::Enabled);
        }
    }
}

fn summary(tap: bool, fingers: usize, allow_more: bool) -> String {
    let action = if tap { "Click or Tap" } else { "Click" };
    let more = if allow_more { "+" } else { "" };
    format!("{action} with {fingers}{more} Fingers")
}

fn check(item: &NSMenuItem, on: bool) {
    item.setState(if on {
        NSControlStateValueOn
    } else {
        NSControlStateValueOff
    });
}

fn change_fingers(fingers: usize) {
    controller::update_settings(|settings| settings.gesture.fingers = fingers);
    // The default is not stored, as in the original's reset.
    settings::save_fingers((fingers != settings::DEFAULT_FINGERS).then_some(fingers));
}

fn open_url(url: &str) {
    if let Some(url) = NSURL::URLWithString(&NSString::from_str(url)) {
        NSWorkspace::sharedWorkspace().openURL(&url);
    }
}

/// Called when the Accessibility permission was given or taken away.
pub fn permission_changed(trusted: bool) {
    let Some(mtm) = MainThreadMarker::new() else {
        return;
    };
    // SAFETY: only used to find our own delegate again.
    let delegate = NSApplication::sharedApplication(mtm).delegate();
    if let Some(tray) = delegate.as_ref().and_then(|delegate| {
        let object: &AnyObject = delegate.as_ref();
        object.downcast_ref::<Tray>()
    }) {
        if let (false, Some(items)) = (trusted, tray.ivars().get()) {
            items.status.setVisible(true);
        }
        tray.refresh();
    }
    if trusted {
        controller::after(Duration::from_millis(100), warn_about_conflicts);
    }
}

/// Which system gestures use the same three fingers.
fn conflicts(fingers: usize, tap: bool, system_drag: bool, system_tap: bool) -> (bool, bool) {
    (
        fingers == 3 && system_drag,
        fingers == 3 && tap && system_tap,
    )
}

pub fn warn_about_conflicts() {
    let gesture = controller::settings().gesture;
    let (drag, tap) = conflicts(
        gesture.fingers,
        gesture.tap_to_click,
        settings::system_three_finger_drag(),
        settings::system_three_finger_tap(),
    );
    if !drag && !tap {
        return;
    }
    let mut message = String::from(
        "Turn these off in System Settings, use four fingers for middle clicks, or apply the \
         workaround:",
    );
    if drag {
        message.push_str(
            "\n\nDragging style \"Three Finger Drag\" will not work, and adds a left click to \
             middle clicks. Choose another dragging style, or ignore the apps you drag in.",
        );
    }
    if tap {
        message.push_str(
            "\n\nLook up & data detectors \"Tap with Three Fingers\" will fire together with a \
             middle click. Turn off \"Tap to click\" in this menu.",
        );
    }
    if events::dry_run() {
        controller::log(&format!("gesture conflict: {message}"));
        return;
    }
    let Some(mtm) = MainThreadMarker::new() else {
        return;
    };
    let alert = NSAlert::new(mtm);
    alert.setAlertStyle(NSAlertStyle::Warning);
    alert.setMessageText(ns_string!("Conflicting trackpad gestures"));
    alert.setInformativeText(&NSString::from_str(&message));
    for title in ["OK", "Read more...", "Use four fingers to middle click"] {
        alert.addButtonWithTitle(&NSString::from_str(title));
    }
    match alert.runModal() - NSAlertFirstButtonReturn {
        1 => open_url(CONFLICT_URL),
        2 => change_fingers(4),
        _ => {}
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn summary_names_the_gesture() {
        assert_eq!(summary(true, 3, false), "Click or Tap with 3 Fingers");
        assert_eq!(summary(false, 4, true), "Click with 4+ Fingers");
    }

    #[test]
    fn conflicts_need_three_fingers() {
        assert_eq!(conflicts(3, true, true, true), (true, true));
        assert_eq!(conflicts(3, false, true, true), (true, false));
        assert_eq!(conflicts(4, true, true, true), (false, false));
        assert_eq!(conflicts(3, true, false, false), (false, false));
    }
}
