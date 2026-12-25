//! The AppKit side: the window or Chrome instance, displays, sleep and the screen saver.

use crate::{
    cdp::Strikes,
    chrome::{self, Bounds, Chrome},
    config::{Config, Engine},
    screens,
    site::same_site,
};
use block2::{DynBlock, RcBlock};
use dispatch2::{DispatchQueue, DispatchTime};
use objc2::{
    DefinedClass, MainThreadMarker, MainThreadOnly, define_class, msg_send,
    rc::Retained,
    runtime::{AnyObject, Bool, NSObjectProtocol, ProtocolObject, Sel},
    sel,
};
use objc2_app_kit::{
    NSAlert, NSAlertFirstButtonReturn, NSApplication, NSApplicationActivationPolicy, NSApplicationDelegate,
    NSApplicationDidChangeScreenParametersNotification, NSBackingStoreType, NSColor, NSMenu, NSMenuItem,
    NSModalResponseOK, NSOpenPanel, NSScreen, NSStatusWindowLevel, NSWindow, NSWindowCollectionBehavior,
    NSWindowStyleMask, NSWorkspace, NSWorkspaceOpenConfiguration,
};
use objc2_foundation::{
    NSActivityOptions, NSArray, NSDistributedNotificationCenter, NSError, NSNotification, NSNotificationCenter,
    NSNumber, NSObject, NSPoint, NSProcessInfo, NSRect, NSSize, NSString, NSURL, NSURLErrorCancelled,
    NSURLErrorDomain, NSURLRequest, ns_string,
};
use objc2_web_kit::{
    WKFrameInfo, WKNavigation, WKNavigationAction, WKNavigationActionPolicy, WKNavigationDelegate,
    WKOpenPanelParameters, WKUIDelegate, WKUserScript, WKUserScriptInjectionTime, WKWebView, WKWebViewConfiguration,
    WKWindowFeatures,
};
use std::{
    cell::{Cell, OnceCell, RefCell},
    env,
    path::PathBuf,
    ptr,
    time::Duration,
};

const HEALTH_INTERVAL: Duration = Duration::from_secs(2);
const SAVER_INTERVAL: Duration = Duration::from_secs(15);
/// With the lid closed and the Mac locked, the saver returns after this many idle seconds.
const SAVER_IDLE: f64 = 45.0;
const PREVIEW_SIZE: NSSize = NSSize::new(960.0, 600.0);

thread_local! {
    /// Set once, on the main thread only.
    static APP: OnceCell<Retained<App>> = const { OnceCell::new() };
}

unsafe extern "C" {
    fn NSLog(format: *const NSString, ...);
}

pub fn log(message: &str) {
    let message = NSString::from_str(message);
    // SAFETY: the format takes exactly one object, and both live through the call.
    unsafe { NSLog(ns_string!("%@"), Retained::as_ptr(&message)) };
}

fn with_app(f: impl FnOnce(&App)) {
    if let Some(app) = APP.with(|a| a.get().cloned()) {
        f(&app);
    }
}

/// Runs `f` on the main thread soon; callable from any thread.
pub fn on_main(f: impl FnOnce(&App) + Send + 'static) {
    DispatchQueue::main().exec_async(move || with_app(f));
}

fn after(delay: Duration, f: impl FnOnce(&App) + Send + 'static) {
    if let Ok(when) = DispatchTime::try_from(delay) {
        let _ = DispatchQueue::main().after(when, move || with_app(f));
    }
}

fn every(interval: Duration, f: fn(&App)) {
    after(interval, move |app| {
        f(app);
        every(interval, f);
    });
}

define_class!(
    // SAFETY: NSWindow allows subclassing, and no Drop is implemented.
    #[unsafe(super(NSWindow))]
    #[thread_kind = MainThreadOnly]
    struct KioskWindow;

    impl KioskWindow {
        #[unsafe(method(canBecomeKeyWindow))]
        fn can_become_key(&self) -> bool {
            true
        }

        #[unsafe(method(canBecomeMainWindow))]
        fn can_become_main(&self) -> bool {
            true
        }

        #[unsafe(method(constrainFrameRect:toScreen:))]
        fn constrain(&self, frame: NSRect, _screen: Option<&NSScreen>) -> NSRect {
            frame
        }
    }
);

struct WebKit {
    window: Retained<KioskWindow>,
    web: Retained<WKWebView>,
    strikes: RefCell<Strikes>,
}

pub struct Ivars {
    config: Config,
    chrome: OnceCell<Chrome>,
    webkit: OnceCell<WebKit>,
    awake: RefCell<Option<Retained<ProtocolObject<dyn NSObjectProtocol>>>>,
    lid_was_closed: Cell<bool>,
    saver_running: Cell<bool>,
}

define_class!(
    // SAFETY: NSObject has no subclassing requirements, and no Drop is implemented.
    #[unsafe(super(NSObject))]
    #[thread_kind = MainThreadOnly]
    #[ivars = Ivars]
    pub struct App;

    unsafe impl NSObjectProtocol for App {}

    unsafe impl NSApplicationDelegate for App {
        #[unsafe(method(applicationDidFinishLaunching:))]
        fn did_finish_launching(&self, _n: &NSNotification) {
            self.launch();
        }

        #[unsafe(method(applicationWillTerminate:))]
        fn will_terminate(&self, _n: &NSNotification) {
            self.with_chrome(Chrome::stop);
        }
    }

    impl App {
        #[unsafe(method(reload:))]
        fn reload_action(&self, _sender: Option<&AnyObject>) {
            self.home();
        }

        #[unsafe(method(screensChanged:))]
        fn screens_changed(&self, _n: &NSNotification) {
            self.place();
        }

        #[unsafe(method(saverStarted:))]
        fn saver_started(&self, _n: &NSNotification) {
            self.ivars().saver_running.set(true);
            log("screen saver started");
        }

        #[unsafe(method(saverStopped:))]
        fn saver_stopped(&self, _n: &NSNotification) {
            self.ivars().saver_running.set(false);
            log("screen saver stopped");
        }
    }

    unsafe impl WKNavigationDelegate for App {
        #[unsafe(method(webView:decidePolicyForNavigationAction:decisionHandler:))]
        fn decide_policy(&self, _w: &WKWebView, action: &WKNavigationAction, decide: &DynBlock<dyn Fn(WKNavigationActionPolicy)>) {
            // SAFETY: plain property reads on live objects.
            let main_frame = unsafe { action.targetFrame().is_none_or(|f| f.isMainFrame()) };
            let allow = !main_frame || self.is_same_site(action);
            decide.call((if allow { WKNavigationActionPolicy::Allow } else { WKNavigationActionPolicy::Cancel },));
        }

        #[unsafe(method(webView:didFinishNavigation:))]
        fn did_finish(&self, web: &WKWebView, _n: Option<&WKNavigation>) {
            // SAFETY: plain property read.
            let url = unsafe { web.URL() }.and_then(|u| u.absoluteString());
            log(&format!("loaded {}", url.map(|u| u.to_string()).unwrap_or_default()));
        }

        #[unsafe(method(webView:didFailProvisionalNavigation:withError:))]
        fn did_fail(&self, _w: &WKWebView, _n: Option<&WKNavigation>, error: &NSError) {
            log(&format!("load failed: {}", error.localizedDescription()));
            // SAFETY: reading a constant exported by Foundation.
            if &*error.domain() == unsafe { NSURLErrorDomain } && error.code() != NSURLErrorCancelled {
                after(Duration::from_secs(5), App::home);
            }
        }

        #[unsafe(method(webViewWebContentProcessDidTerminate:))]
        fn content_process_terminated(&self, _w: &WKWebView) {
            self.home();
        }
    }

    unsafe impl WKUIDelegate for App {
        #[unsafe(method_id(webView:createWebViewWithConfiguration:forNavigationAction:windowFeatures:))]
        fn create_web_view(&self, web: &WKWebView, _c: &WKWebViewConfiguration, action: &WKNavigationAction, _f: &WKWindowFeatures) -> Option<Retained<WKWebView>> {
            // New windows open in the same view, if they stay on the site.
            if self.is_same_site(action) {
                // SAFETY: the request comes from WebKit itself.
                unsafe { web.loadRequest(&action.request()) };
            }
            None
        }

        #[unsafe(method(webView:runJavaScriptAlertPanelWithMessage:initiatedByFrame:completionHandler:))]
        fn alert(&self, _w: &WKWebView, message: &NSString, _f: &WKFrameInfo, done: &DynBlock<dyn Fn()>) {
            let done = done.copy();
            self.show_alert(message, &[], move |_| done.call(()));
        }

        #[unsafe(method(webView:runJavaScriptConfirmPanelWithMessage:initiatedByFrame:completionHandler:))]
        fn confirm(&self, _w: &WKWebView, message: &NSString, _f: &WKFrameInfo, done: &DynBlock<dyn Fn(Bool)>) {
            let done = done.copy();
            self.show_alert(message, &["OK", "Cancel"], move |ok| done.call((Bool::new(ok),)));
        }

        #[unsafe(method(webView:runOpenPanelWithParameters:initiatedByFrame:completionHandler:))]
        fn open_panel(&self, _w: &WKWebView, params: &WKOpenPanelParameters, _f: &WKFrameInfo, done: &DynBlock<dyn Fn(*mut NSArray<NSURL>)>) {
            let Some(kit) = self.ivars().webkit.get() else { return done.call((ptr::null_mut(),)) };
            let panel = NSOpenPanel::openPanel(self.mtm());
            // SAFETY: plain property read.
            panel.setAllowsMultipleSelection(unsafe { params.allowsMultipleSelection() });
            let done = done.copy();
            let chosen = panel.clone();
            let handler = RcBlock::new(move |response| {
                if response == NSModalResponseOK {
                    done.call((Retained::as_ptr(&chosen.URLs()).cast_mut(),));
                } else {
                    done.call((ptr::null_mut(),));
                }
            });
            panel.beginSheetModalForWindow_completionHandler(&kit.window, &handler);
        }
    }
);

impl App {
    fn new(config: Config, mtm: MainThreadMarker) -> Retained<Self> {
        let this = mtm.alloc().set_ivars(Ivars {
            config,
            chrome: OnceCell::new(),
            webkit: OnceCell::new(),
            awake: RefCell::new(None),
            lid_was_closed: Cell::new(false),
            saver_running: Cell::new(false),
        });
        // SAFETY: NSObject's init has this signature.
        unsafe { msg_send![super(this), init] }
    }

    fn launch(&self) {
        let config = &self.ivars().config;
        self.build_menu();
        // Chrome can be much faster than WebKit on graphics-heavy sites, so it is the first choice.
        let use_chrome = match config.engine {
            Engine::Auto => chrome::available(&config.chrome),
            Engine::Chrome => true,
            Engine::Webkit => false,
        };
        if use_chrome {
            let support = env::home_dir().unwrap_or_default().join("Library/Application Support/MOR Kiosk");
            let profile: PathBuf = support.join(if config.preview { "Chrome Preview" } else { "Chrome" });
            let _ = self.ivars().chrome.set(Chrome::new(config, profile));
        } else {
            let _ = self.ivars().webkit.set(self.build_webkit());
            self.home();
        }
        self.observe();
        self.place();
        every(HEALTH_INTERVAL, App::check_health);
        if config.saver_on_lid_close {
            every(SAVER_INTERVAL, App::restore_saver);
        }
    }

    fn observe(&self) {
        // SAFETY: the selectors exist on this class and take one notification; the app object
        // lives until the process ends.
        unsafe {
            NSNotificationCenter::defaultCenter().addObserver_selector_name_object(
                self,
                sel!(screensChanged:),
                Some(NSApplicationDidChangeScreenParametersNotification),
                None,
            );
            if self.ivars().config.saver_on_lid_close {
                let center = NSDistributedNotificationCenter::defaultCenter();
                for (name, selector) in [
                    (ns_string!("com.apple.screensaver.didstart"), sel!(saverStarted:)),
                    (ns_string!("com.apple.screensaver.didstop"), sel!(saverStopped:)),
                ] {
                    center.addObserver_selector_name_object(self, selector, Some(name), None);
                }
            }
        }
    }

    fn build_menu(&self) {
        let mtm = self.mtm();
        let submenu = |title: &str, items: &[(&str, Sel, &str)]| {
            let menu = NSMenu::initWithTitle(mtm.alloc(), &NSString::from_str(title));
            for (title, action, key) in items {
                // SAFETY: standard actions, plus reload: which this delegate implements.
                unsafe {
                    menu.addItemWithTitle_action_keyEquivalent(
                        &NSString::from_str(title),
                        Some(*action),
                        &NSString::from_str(key),
                    );
                }
            }
            let item = NSMenuItem::new(mtm);
            item.setSubmenu(Some(&menu));
            item
        };
        let bar = NSMenu::new(mtm);
        bar.addItem(&submenu("", &[("Reload", sel!(reload:), "r"), ("Quit MOR Kiosk", sel!(terminate:), "q")]));
        bar.addItem(&submenu(
            "Edit",
            &[
                ("Cut", sel!(cut:), "x"),
                ("Copy", sel!(copy:), "c"),
                ("Paste", sel!(paste:), "v"),
                ("Select All", sel!(selectAll:), "a"),
            ],
        ));
        NSApplication::sharedApplication(mtm).setMainMenu(Some(&bar));
    }

    fn build_webkit(&self) -> WebKit {
        let mtm = self.mtm();
        let config = &self.ivars().config;
        let style = if config.preview {
            NSWindowStyleMask::Titled | NSWindowStyleMask::Closable | NSWindowStyleMask::Resizable
        } else {
            NSWindowStyleMask::Borderless
        };
        let frame = NSRect::new(NSPoint::new(100.0, 100.0), PREVIEW_SIZE);
        // SAFETY: NSWindow's designated initializer; the window is not released when closed.
        let window: Retained<KioskWindow> = unsafe {
            let window: Retained<KioskWindow> = msg_send![
                KioskWindow::alloc(mtm),
                initWithContentRect: frame,
                styleMask: style,
                backing: NSBackingStoreType::Buffered,
                defer: false,
            ];
            window.setReleasedWhenClosed(false);
            window
        };
        window.setBackgroundColor(Some(&NSColor::blackColor()));
        if !config.preview {
            window.setMovable(false);
            // Above normal windows, the Dock and the menu bar; below pop-up menus.
            window.setLevel(NSStatusWindowLevel + 1);
            window.setCollectionBehavior(
                NSWindowCollectionBehavior::CanJoinAllSpaces
                    | NSWindowCollectionBehavior::Stationary
                    | NSWindowCollectionBehavior::FullScreenAuxiliary
                    | NSWindowCollectionBehavior::IgnoresCycle,
            );
        }
        // SAFETY: called on the main thread with valid objects; WebKit keeps the delegates weakly
        // and this object lives until the process ends.
        let web = unsafe {
            let web_config = WKWebViewConfiguration::new(mtm);
            if !config.inject.is_empty() {
                let script = WKUserScript::initWithSource_injectionTime_forMainFrameOnly(
                    mtm.alloc(),
                    &NSString::from_str(&config.inject),
                    WKUserScriptInjectionTime::AtDocumentEnd,
                    true,
                );
                web_config.userContentController().addUserScript(&script);
            }
            let web = WKWebView::initWithFrame_configuration(mtm.alloc(), frame, &web_config);
            web.setNavigationDelegate(Some(ProtocolObject::from_ref(self)));
            web.setUIDelegate(Some(ProtocolObject::from_ref(self)));
            web
        };
        window.setContentView(Some(&web));
        WebKit { window, web, strikes: RefCell::default() }
    }

    pub fn with_chrome(&self, f: impl FnOnce(&Chrome)) {
        if let Some(chrome) = self.ivars().chrome.get() {
            f(chrome);
        }
    }

    pub fn chrome_exited(&self, run: u64) {
        self.with_chrome(|c| {
            if c.exited(run) {
                log("chrome exited");
                after(Duration::from_secs(2), App::place);
            }
        });
    }

    fn target_screen(&self) -> Option<Retained<NSScreen>> {
        let config = &self.ivars().config;
        if config.preview {
            return NSScreen::screens(self.mtm()).firstObject();
        }
        NSScreen::screens(self.mtm()).iter().find(|s| screens::ids(s).is_some_and(|d| config.display.matches(&d)))
    }

    /// Only ever uses the target display, and hides while it is not connected.
    fn place(&self) {
        let ivars = self.ivars();
        self.check_lid();
        let Some(screen) = self.target_screen() else {
            self.with_chrome(Chrome::stop);
            if let Some(kit) = ivars.webkit.get() {
                kit.window.orderOut(None);
            }
            if let Some(activity) = ivars.awake.take() {
                // SAFETY: this is the object beginActivity returned.
                unsafe { NSProcessInfo::processInfo().endActivity(&activity) };
            }
            return;
        };
        if !ivars.config.preview && ivars.awake.borrow().is_none() {
            let activity = NSProcessInfo::processInfo().beginActivityWithOptions_reason(
                NSActivityOptions::UserInitiated
                    | NSActivityOptions::IdleDisplaySleepDisabled
                    | NSActivityOptions::IdleSystemSleepDisabled,
                ns_string!("MOR Kiosk is showing a website on the external display"),
            );
            ivars.awake.replace(Some(activity));
        }
        if let Some(chrome) = ivars.chrome.get() {
            chrome.start(if ivars.config.preview {
                Bounds { x: 100, y: 100, width: PREVIEW_SIZE.width as i64, height: PREVIEW_SIZE.height as i64 }
            } else {
                screens::chrome_bounds(&screen, self.mtm())
            });
        } else if let Some(kit) = ivars.webkit.get() {
            if !ivars.config.preview {
                kit.window.setFrame_display(screen.frame(), true);
            }
            kit.window.orderFrontRegardless();
        }
    }

    fn home(&self) {
        self.with_chrome(Chrome::reload);
        if let Some(kit) = self.ivars().webkit.get()
            && let Some(url) = NSURL::URLWithString(&NSString::from_str(&self.ivars().config.url))
        {
            // SAFETY: a valid request on the main thread.
            unsafe { kit.web.loadRequest(&NSURLRequest::requestWithURL(&url)) };
        }
    }

    /// "Loaded" is not enough: if a script is cut off, for example when the network drops on
    /// wake, the page stays blank. Ask the page itself and load it again if it stays bad.
    fn check_health(&self) {
        self.with_chrome(Chrome::check);
        let Some(kit) = self.ivars().webkit.get() else { return };
        let answer = RcBlock::new(|value: *mut AnyObject, _error: *mut NSError| {
            // SAFETY: WebKit passes null or a live object for the length of the call.
            let healthy = unsafe { value.as_ref() }.and_then(|v| v.downcast_ref::<NSNumber>()).is_some_and(|v| v.as_bool());
            with_app(|app| {
                if let Some(kit) = app.ivars().webkit.get()
                    && kit.strikes.borrow_mut().record(healthy)
                {
                    log("page is blank or broken, reloading");
                    app.home();
                }
            });
        });
        let health = NSString::from_str(&self.ivars().config.health);
        // SAFETY: the completion handler has the documented signature.
        unsafe { kit.web.evaluateJavaScript_completionHandler(&health, Some(&answer)) };
    }

    fn check_lid(&self) {
        let ivars = self.ivars();
        if !ivars.config.saver_on_lid_close {
            return;
        }
        let closed = screens::lid_closed(self.mtm());
        if closed && !ivars.lid_was_closed.replace(closed) {
            log("lid closed");
            after(Duration::from_secs(2), |app| {
                if screens::lid_closed(app.mtm()) && app.target_screen().is_some() {
                    start_saver();
                }
            });
        }
        ivars.lid_was_closed.set(closed);
    }

    /// Lid still closed and Mac still locked, but nobody typing: bring the screen saver back.
    fn restore_saver(&self) {
        if screens::lid_closed(self.mtm())
            && self.target_screen().is_some()
            && !self.ivars().saver_running.get()
            && screens::locked()
            && screens::idle_seconds() > SAVER_IDLE
        {
            start_saver();
        }
    }

    fn is_same_site(&self, action: &WKNavigationAction) -> bool {
        // SAFETY: plain property reads.
        let url = unsafe { action.request() }.URL().and_then(|u| u.absoluteString());
        url.is_some_and(|u| same_site(&u.to_string(), &self.ivars().config.url))
    }

    /// `done` gets true when the first button was pressed.
    fn show_alert(&self, message: &NSString, buttons: &[&str], done: impl Fn(bool) + 'static) {
        let Some(kit) = self.ivars().webkit.get() else { return done(false) };
        let alert = NSAlert::new(self.mtm());
        alert.setMessageText(message);
        for title in buttons {
            alert.addButtonWithTitle(&NSString::from_str(title));
        }
        let handler = RcBlock::new(move |response| done(response == NSAlertFirstButtonReturn));
        alert.beginSheetModalForWindow_completionHandler(&kit.window, Some(&handler));
    }
}

fn start_saver() {
    log("starting screen saver");
    let url = NSURL::fileURLWithPath(ns_string!("/System/Library/CoreServices/ScreenSaverEngine.app"));
    NSWorkspace::sharedWorkspace().openApplicationAtURL_configuration_completionHandler(
        &url,
        &NSWorkspaceOpenConfiguration::configuration(),
        None,
    );
}

/// SIGTERM and SIGINT must take Chrome down too. They are blocked everywhere and collected by one
/// thread, which hands over to the main thread.
fn handle_signals() {
    // SAFETY: the set is initialised by sigemptyset before use, and no other thread exists yet.
    let set = unsafe {
        let mut set: libc::sigset_t = std::mem::zeroed();
        libc::sigemptyset(&mut set);
        libc::sigaddset(&mut set, libc::SIGTERM);
        libc::sigaddset(&mut set, libc::SIGINT);
        libc::pthread_sigmask(libc::SIG_BLOCK, &set, ptr::null_mut());
        set
    };
    std::thread::spawn(move || {
        let mut signal = 0;
        // SAFETY: both pointers are valid for the call.
        unsafe { libc::sigwait(&set, &mut signal) };
        on_main(|app| {
            app.with_chrome(Chrome::stop);
            std::process::exit(0);
        });
    });
}

pub fn run(config: Config, mtm: MainThreadMarker) {
    chrome::reserve_descriptors();
    handle_signals();
    let ns_app = NSApplication::sharedApplication(mtm);
    let app = App::new(config, mtm);
    ns_app.setDelegate(Some(ProtocolObject::from_ref(&*app)));
    APP.with(|slot| drop(slot.set(app)));
    ns_app.setActivationPolicy(NSApplicationActivationPolicy::Regular);
    ns_app.run();
}
