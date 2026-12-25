// SPDX-License-Identifier: GPL-3.0-or-later

//! The menu bar item. It has no timers: the menu is built when it opens.

use objc2::rc::Retained;
use objc2::runtime::ProtocolObject;
use objc2::{DefinedClass, MainThreadMarker, MainThreadOnly, define_class, msg_send, sel};
use objc2_app_kit::{
    NSAlert, NSAlertFirstButtonReturn, NSApplication, NSApplicationActivationPolicy,
    NSControlStateValueOn, NSImage, NSMenu, NSMenuDelegate, NSMenuItem, NSStatusBar, NSTextField,
    NSVariableStatusItemLength,
};
use objc2_foundation::{NSObject, NSObjectProtocol, NSPoint, NSRect, NSSize, NSString, ns_string};

use crate::App;

define_class!(
    // SAFETY: NSObject has no subclassing requirements and this type has no Drop.
    #[unsafe(super(NSObject))]
    #[thread_kind = MainThreadOnly]
    #[name = "MorDockDelegate"]
    #[ivars = App]
    struct Delegate;

    unsafe impl NSObjectProtocol for Delegate {}

    unsafe impl NSMenuDelegate for Delegate {
        #[unsafe(method(menuNeedsUpdate:))]
        fn menu_needs_update(&self, menu: &NSMenu) {
            self.fill(menu);
        }
    }

    impl Delegate {
        #[unsafe(method(switchPreset:))]
        fn switch_preset(&self, item: &NSMenuItem) {
            let name = item.title().to_string();
            let app = self.ivars();
            let Err(error) = app.switch(&name, false) else { return };
            // Offer to go on only when missing apps are the sole problem.
            let only_missing = app.store.preset(&name).is_ok_and(|layout| {
                matches!(layout.check(|p| p.exists()), Err(crate::preset::Problem::Missing(_)))
            });
            if !only_missing {
                self.tell("The Dock was not switched", &error);
            } else if self.ask("Some items are missing", &error, "Switch Anyway", None) {
                self.report(app.switch(&name, true).map(drop));
            }
        }

        #[unsafe(method(savePreset:))]
        fn save_preset(&self, _item: &NSMenuItem) {
            let frame = NSRect::new(NSPoint::new(0.0, 0.0), NSSize::new(240.0, 24.0));
            let field = NSTextField::initWithFrame(NSTextField::alloc(self.mtm()), frame);
            if !self.ask("Save the Dock as a preset", "Name:", "Save", Some(&field)) {
                return;
            }
            let name = field.stringValue().to_string().trim().to_owned();
            let app = self.ivars();
            let exists = app.store.presets().is_ok_and(|names| {
                names.iter().any(|n| n.to_lowercase() == name.to_lowercase())
            });
            if exists && !self.ask("Replace the preset?", &name, "Replace", None) {
                return;
            }
            self.report(app.save(&name, exists));
        }

        #[unsafe(method(deletePreset:))]
        fn delete_preset(&self, item: &NSMenuItem) {
            let name = item.title().to_string();
            if self.ask("Delete this preset?", &name, "Delete", None) {
                self.report(self.ivars().store.delete(&name));
            }
        }

        #[unsafe(method(restoreBackup:))]
        fn restore_backup(&self, _item: &NSMenuItem) {
            self.report(self.ivars().restore(None).map(drop));
        }
    }
);

impl Delegate {
    fn new(mtm: MainThreadMarker, app: App) -> Retained<Self> {
        let this = Self::alloc(mtm).set_ivars(app);
        // SAFETY: NSObject's init takes no arguments and returns the initialised object.
        unsafe { msg_send![super(this), init] }
    }

    fn fill(&self, menu: &NSMenu) {
        let mtm = self.mtm();
        let app = self.ivars();
        menu.removeAllItems();
        let delete = NSMenu::new(mtm);
        match app.presets() {
            Err(error) => self.add_label(menu, &error),
            Ok(presets) if presets.is_empty() => self.add_label(menu, "No presets yet"),
            Ok(presets) => {
                for (name, current) in presets {
                    let item = self.add(menu, &name, sel!(switchPreset:));
                    if current {
                        item.setState(NSControlStateValueOn);
                    }
                    self.add(&delete, &name, sel!(deletePreset:));
                }
            }
        }
        menu.addItem(&NSMenuItem::separatorItem(mtm));
        self.add(menu, "Save Current Dock…", sel!(savePreset:));
        if delete.numberOfItems() > 0 {
            let item = NSMenuItem::new(mtm);
            item.setTitle(ns_string!("Delete"));
            item.setSubmenu(Some(&delete));
            menu.addItem(&item);
        }
        if app.store.backups().is_ok_and(|backups| !backups.is_empty()) {
            self.add(menu, "Undo Last Switch", sel!(restoreBackup:));
        }
        menu.addItem(&NSMenuItem::separatorItem(mtm));
        // SAFETY: `terminate:` is an NSApplication action, reached by the responder chain.
        unsafe {
            menu.addItemWithTitle_action_keyEquivalent(
                ns_string!("Quit mor-dock"),
                Some(sel!(terminate:)),
                ns_string!("q"),
            )
        };
    }

    fn add(&self, menu: &NSMenu, title: &str, action: objc2::runtime::Sel) -> Retained<NSMenuItem> {
        // SAFETY: every action passed here is defined above and takes the menu item. The
        // target is not retained, but the delegate lives as long as the program.
        unsafe {
            let item = menu.addItemWithTitle_action_keyEquivalent(
                &NSString::from_str(title),
                Some(action),
                ns_string!(""),
            );
            item.setTarget(Some(self));
            item
        }
    }

    fn add_label(&self, menu: &NSMenu, text: &str) {
        let item = NSMenuItem::new(self.mtm());
        item.setTitle(&NSString::from_str(text));
        item.setEnabled(false);
        menu.addItem(&item);
    }

    fn report(&self, result: Result<(), String>) {
        if let Err(error) = result {
            self.tell("That did not work", &error);
        }
    }

    fn tell(&self, title: &str, text: &str) {
        self.alert(title, text).runModal();
    }

    fn ask(&self, title: &str, text: &str, action: &str, field: Option<&NSTextField>) -> bool {
        let alert = self.alert(title, text);
        alert.addButtonWithTitle(&NSString::from_str(action));
        alert.addButtonWithTitle(ns_string!("Cancel"));
        if let Some(field) = field {
            alert.setAccessoryView(Some(field));
            alert.window().setInitialFirstResponder(Some(field));
        }
        alert.runModal() == NSAlertFirstButtonReturn
    }

    fn alert(&self, title: &str, text: &str) -> Retained<NSAlert> {
        // Without this the alert of a menu bar program opens behind other windows.
        NSApplication::sharedApplication(self.mtm()).activate();
        let alert = NSAlert::new(self.mtm());
        alert.setMessageText(&NSString::from_str(title));
        alert.setInformativeText(&NSString::from_str(text));
        alert
    }
}

pub fn run(app: App) -> Result<(), String> {
    let mtm = MainThreadMarker::new().ok_or("the menu bar needs the main thread")?;
    let application = NSApplication::sharedApplication(mtm);
    application.setActivationPolicy(NSApplicationActivationPolicy::Accessory);

    let delegate = Delegate::new(mtm, app);
    let menu = NSMenu::new(mtm);
    menu.setDelegate(Some(ProtocolObject::from_ref(&*delegate)));
    let item = NSStatusBar::systemStatusBar().statusItemWithLength(NSVariableStatusItemLength);
    item.setMenu(Some(&menu));
    if let Some(button) = item.button(mtm) {
        let icon = NSImage::imageWithSystemSymbolName_accessibilityDescription(
            ns_string!("dock.rectangle"),
            Some(ns_string!("Dock presets")),
        );
        match icon {
            Some(icon) => button.setImage(Some(&icon)),
            None => button.setTitle(ns_string!("Dock")),
        }
    }
    application.run();
    Ok(())
}
