//! The menu bar item, which holds all settings.

use std::cell::OnceCell;

use objc2::rc::Retained;
use objc2::runtime::{AnyObject, ProtocolObject, Sel};
use objc2::{DefinedClass, MainThreadMarker, MainThreadOnly, define_class, msg_send, sel};
use objc2_app_kit::{
    NSApplication, NSApplicationDelegate, NSControlStateValueOff, NSControlStateValueOn, NSImage,
    NSMenu, NSMenuDelegate, NSMenuItem, NSSquareStatusItemLength, NSStatusBar, NSStatusItem,
    NSStatusItemBehavior, NSWorkspace,
};
use objc2_foundation::{NSBundle, NSObject, NSObjectProtocol, NSString, NSURL, ns_string};
use objc2_service_management::{SMAppService, SMAppServiceStatus};

use crate::settings::Apps;
use crate::{agent, dry_run, fn_f};

const SOURCE_URL: &str = "https://github.com/fratayaydn/fullscreenkeeper";
const ACCESSIBILITY_URL: &str =
    "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility";
const INPUT_URL: &str =
    "x-apple.systempreferences:com.apple.preference.security?Privacy_ListenEvent";

define_class!(
    // SAFETY: NSObject has no subclassing requirements, and Tray does not implement Drop.
    #[unsafe(super(NSObject))]
    #[thread_kind = MainThreadOnly]
    #[name = "MORFullscreenKeeperTray"]
    #[ivars = OnceCell<Retained<NSStatusItem>>]
    pub struct Tray;

    unsafe impl NSObjectProtocol for Tray {}

    unsafe impl NSApplicationDelegate for Tray {
        /// Opening the app again brings back a menu bar item that was dragged away.
        #[unsafe(method(applicationShouldHandleReopen:hasVisibleWindows:))]
        fn reopened(&self, _app: &NSApplication, _visible: bool) -> bool {
            if let Some(status) = self.ivars().get() {
                status.setVisible(true);
            }
            true
        }
    }

    unsafe impl NSMenuDelegate for Tray {
        #[unsafe(method(menuNeedsUpdate:))]
        fn menu_needs_update(&self, menu: &NSMenu) {
            crate::check_permission();
            self.fill(menu);
        }
    }

    impl Tray {
        #[unsafe(method(toggleReopen:))]
        fn toggle_reopen(&self, _sender: Option<&AnyObject>) {
            agent::change_settings(|settings| settings.reopen = !settings.reopen);
        }

        #[unsafe(method(toggleFnF:))]
        fn toggle_fn_f(&self, _sender: Option<&AnyObject>) {
            agent::change_settings(|settings| settings.force_fn_f = !settings.force_fn_f);
            if agent::settings().force_fn_f && !dry_run() && !fn_f::has_access() {
                fn_f::ask_for_access();
            }
            crate::update_fn_f();
        }

        #[unsafe(method(forgetApp:))]
        fn forget_app(&self, sender: &NSMenuItem) {
            if let Some(bundle) = represented(sender) {
                agent::change_settings(|settings| {
                    settings.remembered.remove(&bundle);
                });
            }
        }

        #[unsafe(method(ignoreApp:))]
        fn ignore_app(&self, sender: &NSMenuItem) {
            let Some(bundle) = represented(sender) else { return };
            agent::change_settings(|settings| {
                let name = settings.remembered.get(&bundle).cloned();
                let name = name.or_else(|| front_app().filter(|app| app.0 == bundle).map(|app| app.1));
                settings.ignore(&bundle, &name.unwrap_or_else(|| bundle.clone()));
            });
        }

        #[unsafe(method(stopIgnoring:))]
        fn stop_ignoring(&self, sender: &NSMenuItem) {
            if let Some(bundle) = represented(sender) {
                agent::change_settings(|settings| {
                    settings.ignored.remove(&bundle);
                });
            }
        }

        #[unsafe(method(toggleLogin:))]
        fn toggle_login(&self, _sender: Option<&AnyObject>) {
            if dry_run() {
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
                eprintln!("mor-fullscreenkeeper: login item: {}", error.localizedDescription());
            }
        }

        #[unsafe(method(openAccessibility:))]
        fn open_accessibility(&self, _sender: Option<&AnyObject>) {
            open_url(ACCESSIBILITY_URL);
        }

        #[unsafe(method(openInputMonitoring:))]
        fn open_input_monitoring(&self, _sender: Option<&AnyObject>) {
            open_url(INPUT_URL);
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

        let menu = NSMenu::new(mtm);
        menu.setDelegate(Some(ProtocolObject::from_ref(&*this)));
        let status = NSStatusBar::systemStatusBar().statusItemWithLength(NSSquareStatusItemLength);
        status.setBehavior(NSStatusItemBehavior::RemovalAllowed);
        if let Some(button) = status.button(mtm) {
            let name = ns_string!("MOR FullscreenKeeper");
            let image = NSImage::imageWithSystemSymbolName_accessibilityDescription(
                ns_string!("arrow.up.left.and.arrow.down.right"),
                Some(name),
            );
            match image {
                Some(image) => button.setImage(Some(&image)),
                None => button.setTitle(ns_string!("FK")),
            }
            button.setToolTip(Some(name));
        }
        status.setMenu(Some(&menu));
        let _ = this.ivars().set(status);
        this
    }

    fn item(&self, menu: &NSMenu, title: &str, action: Option<Sel>) -> Retained<NSMenuItem> {
        // SAFETY: every action is a method of this class that takes the sender.
        let item = unsafe {
            NSMenuItem::initWithTitle_action_keyEquivalent(
                NSMenuItem::alloc(self.mtm()),
                &NSString::from_str(title),
                action,
                ns_string!(""),
            )
        };
        if action.is_some() {
            // SAFETY: the target lives as long as the app.
            unsafe { item.setTarget(Some(self)) };
        }
        menu.addItem(&item);
        item
    }

    fn app_item(&self, menu: &NSMenu, title: &str, action: Sel, bundle: &str) {
        let item = self.item(menu, title, Some(action));
        // SAFETY: `represented` checks the type when it reads this.
        unsafe { item.setRepresentedObject(Some(&NSString::from_str(bundle))) };
    }

    fn submenu(&self, menu: &NSMenu, title: &str) -> Retained<NSMenu> {
        let submenu = NSMenu::new(self.mtm());
        self.item(menu, title, None).setSubmenu(Some(&submenu));
        submenu
    }

    /// Builds the menu from the current settings each time it opens.
    fn fill(&self, menu: &NSMenu) {
        let settings = agent::settings();
        let separator = || menu.addItem(&NSMenuItem::separatorItem(self.mtm()));
        menu.removeAllItems();

        if !crate::trusted() {
            self.item(menu, "Missing Accessibility permission", None);
            let action = sel!(openAccessibility:);
            self.item(menu, "Open Accessibility Settings...", Some(action));
            separator();
        }
        let item = self.item(menu, "Remember full screen", Some(sel!(toggleReopen:)));
        check(&item, settings.reopen);
        let item = self.item(menu, "Force fn-F", Some(sel!(toggleFnF:)));
        check(&item, settings.force_fn_f);
        if settings.force_fn_f && !fn_f::has_access() {
            let action = sel!(openInputMonitoring:);
            self.item(menu, "Force fn-F needs Input Monitoring...", Some(action));
        }
        separator();

        let remembered = self.submenu(menu, "Reopens in full screen");
        self.fill_apps(&remembered, &settings.remembered, |menu, bundle, name| {
            let actions = self.submenu(menu, name);
            self.app_item(&actions, "Forget", sel!(forgetApp:), bundle);
            self.app_item(&actions, "Ignore", sel!(ignoreApp:), bundle);
        });
        let ignored = self.submenu(menu, "Ignored apps");
        self.fill_apps(&ignored, &settings.ignored, |menu, bundle, name| {
            self.app_item(
                menu,
                &format!("Stop ignoring {name}"),
                sel!(stopIgnoring:),
                bundle,
            );
        });
        let front = front_app().filter(|(bundle, _)| !settings.ignored.contains_key(bundle));
        if let Some((bundle, name)) = front {
            self.app_item(menu, &format!("Ignore {name}"), sel!(ignoreApp:), &bundle);
        }
        separator();

        // Only an app bundle can be a login item.
        if NSBundle::mainBundle().bundleIdentifier().is_some() {
            let item = self.item(menu, "Launch at login", Some(sel!(toggleLogin:)));
            // SAFETY: only reads the status.
            let status = unsafe { SMAppService::mainAppService().status() };
            check(&item, status == SMAppServiceStatus::Enabled);
        }
        self.item(menu, concat!("Version ", env!("CARGO_PKG_VERSION")), None);
        self.item(
            menu,
            "About the original FullscreenKeeper...",
            Some(sel!(openSource:)),
        );
        let quit = self.item(menu, "Quit", None);
        // SAFETY: `terminate:` goes to the application through the responder chain.
        unsafe { quit.setAction(Some(sel!(terminate:))) };
    }

    fn fill_apps(&self, menu: &NSMenu, apps: &Apps, add: impl Fn(&NSMenu, &str, &str)) {
        if apps.is_empty() {
            self.item(menu, "None", None);
        }
        let mut apps: Vec<_> = apps.iter().collect();
        apps.sort_by_key(|(_, name)| name.to_lowercase());
        for (bundle, name) in apps {
            add(menu, bundle, name);
        }
    }
}

fn front_app() -> Option<(String, String)> {
    let app = agent::frontmost()?;
    Some((agent::bundle_of(&app)?, agent::name_of(&app)))
}

fn represented(item: &NSMenuItem) -> Option<String> {
    item.representedObject()?
        .downcast::<NSString>()
        .ok()
        .map(|bundle| bundle.to_string())
}

fn check(item: &NSMenuItem, on: bool) {
    item.setState(if on {
        NSControlStateValueOn
    } else {
        NSControlStateValueOff
    });
}

fn open_url(url: &str) {
    if let Some(url) = NSURL::URLWithString(&NSString::from_str(url)) {
        NSWorkspace::sharedWorkspace().openURL(&url);
    }
}
