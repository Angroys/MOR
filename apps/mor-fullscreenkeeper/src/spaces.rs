//! Reports when a full-screen Space is created or closed.
//!
//! macOS has no public notification for this, so it comes from the window server through the
//! private SkyLight framework, which is loaded at run time. When that does not work, the agent
//! uses the public "active Space changed" notification instead.

use std::collections::BTreeSet;
use std::ffi::{CStr, c_int, c_void};
use std::ptr::{self, NonNull};
use std::sync::OnceLock;
use std::sync::atomic::{AtomicU64, Ordering::SeqCst};

use dispatch2::DispatchQueue;
use objc2::rc::autoreleasepool;
use objc2_core_foundation::{CFArray, CFDictionary, CFNumber, CFRetained, CFString, CFType};

const CREATED: u32 = 1327;
const DESTROYED: u32 = 1328;
/// The type of a Space that holds a full-screen window.
const FULLSCREEN_TYPE: c_int = 4;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SpaceEvent {
    Created(u64),
    Destroyed(u64),
}

type NotifyProc = unsafe extern "C" fn(u32, *mut c_void, usize, *mut c_void, c_int);
type NotifyCall = unsafe extern "C" fn(c_int, NotifyProc, u32, *mut c_void) -> i32;

struct Api {
    connection: c_int,
    space_type: unsafe extern "C" fn(c_int, u64) -> c_int,
    register: NotifyCall,
    remove: NotifyCall,
    copy_spaces: unsafe extern "C" fn(c_int) -> *mut CFArray,
}

fn api() -> Option<&'static Api> {
    static API: OnceLock<Option<Api>> = OnceLock::new();
    API.get_or_init(load).as_ref()
}

fn load() -> Option<Api> {
    const PATH: &CStr = c"/System/Library/PrivateFrameworks/SkyLight.framework/SkyLight";
    // SAFETY: a constant path to a system framework, never closed.
    let handle = unsafe { libc::dlopen(PATH.as_ptr(), libc::RTLD_NOW | libc::RTLD_LOCAL) };
    if handle.is_null() {
        return None;
    }
    let symbol = |name: &CStr| {
        // SAFETY: `handle` is a valid library handle.
        let symbol = unsafe { libc::dlsym(handle, name.as_ptr()) };
        (!symbol.is_null()).then_some(symbol)
    };
    // SAFETY: the signatures are the ones the original app uses for this undocumented framework.
    unsafe {
        let main_connection = std::mem::transmute::<*mut c_void, unsafe extern "C" fn() -> c_int>(
            symbol(c"SLSMainConnectionID")?,
        );
        let connection = main_connection();
        if connection <= 0 {
            return None;
        }
        Some(Api {
            connection,
            space_type: std::mem::transmute::<*mut c_void, unsafe extern "C" fn(c_int, u64) -> c_int>(
                symbol(c"SLSSpaceGetType")?,
            ),
            register: std::mem::transmute::<*mut c_void, NotifyCall>(symbol(
                c"SLSRegisterConnectionNotifyProc",
            )?),
            remove: std::mem::transmute::<*mut c_void, NotifyCall>(symbol(
                c"SLSRemoveConnectionNotifyProc",
            )?),
            copy_spaces: std::mem::transmute::<
                *mut c_void,
                unsafe extern "C" fn(c_int) -> *mut CFArray,
            >(symbol(c"SLSCopyManagedDisplaySpaces")?),
        })
    }
}

/// Odd while events are wanted. An event that was queued before a stop carries an old number.
static GENERATION: AtomicU64 = AtomicU64::new(0);

/// The window server subscription. AppKit's run loop delivers the events. Main thread only.
pub struct SpaceEvents(());

impl SpaceEvents {
    pub fn start() -> Option<Self> {
        let api = api()?;
        for (index, kind) in [CREATED, DESTROYED].into_iter().enumerate() {
            // SAFETY: the callback has the expected signature and uses no context.
            let error =
                unsafe { (api.register)(api.connection, space_changed, kind, ptr::null_mut()) };
            if error != 0 {
                if index > 0 {
                    unsubscribe(api, CREATED);
                }
                return None;
            }
        }
        GENERATION.fetch_add(1, SeqCst);
        Some(Self(()))
    }
}

impl Drop for SpaceEvents {
    fn drop(&mut self) {
        GENERATION.fetch_add(1, SeqCst);
        if let Some(api) = api() {
            unsubscribe(api, CREATED);
            unsubscribe(api, DESTROYED);
        }
    }
}

fn unsubscribe(api: &Api, kind: u32) {
    // SAFETY: the same arguments as in the subscription.
    unsafe { (api.remove)(api.connection, space_changed, kind, ptr::null_mut()) };
}

unsafe extern "C" fn space_changed(
    kind: u32,
    data: *mut c_void,
    length: usize,
    _: *mut c_void,
    connection: c_int,
) {
    let generation = GENERATION.load(SeqCst);
    if generation & 1 == 0 || data.is_null() || length < size_of::<u64>() {
        return;
    }
    // SAFETY: the payload starts with the Space identifier, and its length was checked.
    let space = unsafe { data.cast::<u64>().read_unaligned() };
    let event = match kind {
        CREATED => {
            // Ask for the type while the Space exists; a closed Space must not be queried.
            // SAFETY: a plain query. The function was loaded, or nothing could be registered.
            let fullscreen = api().is_some_and(|api| unsafe {
                (api.space_type)(connection, space) == FULLSCREEN_TYPE
            });
            if !fullscreen {
                return;
            }
            SpaceEvent::Created(space)
        }
        DESTROYED => SpaceEvent::Destroyed(space),
        _ => return,
    };
    // The app in front can change before the main queue gets to this event.
    let frontmost = autoreleasepool(|_| crate::agent::frontmost_pid());
    DispatchQueue::main().exec_async(move || {
        if GENERATION.load(SeqCst) == generation {
            crate::agent::space_event(event, frontmost);
        }
    });
}

/// A full-screen Space that existed before the agent started.
#[derive(Debug, PartialEq, Eq)]
pub struct ExistingSpace {
    pub id: u64,
    /// The app that fills it, unless that is unclear.
    pub owner: Option<i32>,
}

pub fn existing(frontmost: i32) -> Vec<ExistingSpace> {
    let Some(api) = api() else { return Vec::new() };
    // SAFETY: the call returns an array that the caller owns, or null.
    let displays = unsafe {
        NonNull::new((api.copy_spaces)(api.connection)).map(|array| CFRetained::from_raw(array))
    };
    // SAFETY: a plain query.
    let space_type = |space| unsafe { (api.space_type)(api.connection, space) };
    displays.map_or_else(Vec::new, |displays| {
        fullscreen_spaces(displays.as_ref(), frontmost, space_type)
    })
}

fn items(value: &CFType) -> Vec<CFRetained<CFType>> {
    value
        .downcast_ref::<CFArray>()
        .map_or_else(Vec::new, |array| {
            // SAFETY: the window server answers with property lists, which only contain CFTypes.
            unsafe { array.cast_unchecked::<CFType>() }.to_vec()
        })
}

fn field(value: &CFType, key: &str) -> Option<CFRetained<CFType>> {
    let dictionary = value.downcast_ref::<CFDictionary>()?;
    // SAFETY: as above; the keys of a property list are strings.
    unsafe { dictionary.cast_unchecked::<CFString, CFType>() }.get(&CFString::from_str(key))
}

fn integer(value: &CFType) -> Option<i64> {
    value.downcast_ref::<CFNumber>()?.as_i64()
}

fn fullscreen_spaces(
    displays: &CFType,
    frontmost: i32,
    space_type: impl Fn(u64) -> c_int,
) -> Vec<ExistingSpace> {
    items(displays)
        .iter()
        .filter_map(|display| field(display, "Spaces"))
        .flat_map(|spaces| items(&spaces))
        .filter_map(|space| {
            let id = field(&space, "id64").or_else(|| field(&space, "ManagedSpaceID"))?;
            let id = u64::try_from(integer(&id)?).ok().filter(|id| *id != 0)?;
            (space_type(id) == FULLSCREEN_TYPE).then(|| ExistingSpace {
                id,
                owner: owner(&owners(&space), frontmost),
            })
        })
        .collect()
}

/// The processes with a window in a Space. Split View has one entry for each tile.
fn owners(space: &CFType) -> BTreeSet<i32> {
    fn collect(value: Option<CFRetained<CFType>>, pids: &mut BTreeSet<i32>) {
        let Some(value) = value else { return };
        let pid = integer(&value).and_then(|pid| i32::try_from(pid).ok());
        pids.extend(pid.filter(|pid| *pid > 0));
        for item in items(&value) {
            collect(Some(item), pids);
        }
    }
    let mut pids = BTreeSet::new();
    collect(field(space, "pid"), &mut pids);
    if let Some(layout) = field(space, "TileLayoutManager") {
        collect(field(&layout, "pid"), &mut pids);
        for tile in field(&layout, "TileSpaces")
            .iter()
            .flat_map(|tiles| items(tiles))
        {
            collect(field(&tile, "pid"), &mut pids);
        }
    }
    pids
}

/// With several owners only the app in front is certain.
fn owner(pids: &BTreeSet<i32>, frontmost: i32) -> Option<i32> {
    if pids.contains(&frontmost) {
        Some(frontmost)
    } else if pids.len() == 1 {
        pids.first().copied()
    } else {
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn number(value: i64) -> CFRetained<CFType> {
        CFNumber::new_i64(value).into()
    }

    fn array(values: &[CFRetained<CFType>]) -> CFRetained<CFType> {
        let array = CFArray::from_retained_objects(values);
        // SAFETY: every CFArray is a CFType.
        unsafe { CFRetained::cast_unchecked(array) }
    }

    fn dictionary(entries: &[(&str, CFRetained<CFType>)]) -> CFRetained<CFType> {
        let keys: Vec<_> = entries
            .iter()
            .map(|(key, _)| CFString::from_str(key))
            .collect();
        let keys: Vec<&CFString> = keys.iter().map(|key| &**key).collect();
        let values: Vec<&CFType> = entries.iter().map(|(_, value)| &**value).collect();
        let dictionary = CFDictionary::from_slices(&keys, &values);
        // SAFETY: every CFDictionary is a CFType.
        unsafe { CFRetained::cast_unchecked(dictionary) }
    }

    #[test]
    fn finds_fullscreen_spaces_and_their_owners() {
        let tiles = array(&[
            dictionary(&[("pid", number(30))]),
            dictionary(&[("pid", array(&[number(31)]))]),
        ]);
        let split = dictionary(&[
            ("id64", number(4)),
            ("TileLayoutManager", dictionary(&[("TileSpaces", tiles)])),
        ]);
        let displays = array(&[dictionary(&[(
            "Spaces",
            array(&[
                dictionary(&[("id64", number(1)), ("pid", number(10))]),
                dictionary(&[("id64", number(2)), ("pid", number(20))]),
                dictionary(&[("ManagedSpaceID", number(3)), ("pid", array(&[number(21)]))]),
                split,
            ]),
        )])]);
        let kind = |space| if space == 1 { 0 } else { FULLSCREEN_TYPE };
        let found = |frontmost| fullscreen_spaces(&displays, frontmost, kind);
        let space = |id, owner| ExistingSpace { id, owner };
        assert_eq!(
            found(99),
            [space(2, Some(20)), space(3, Some(21)), space(4, None)]
        );
        assert_eq!(found(31)[2], space(4, Some(31)));
    }

    #[test]
    fn unexpected_answers_are_empty() {
        assert_eq!(fullscreen_spaces(&number(1), 1, |_| FULLSCREEN_TYPE), []);
        let displays = array(&[number(1), dictionary(&[("Spaces", number(2))])]);
        assert_eq!(fullscreen_spaces(&displays, 1, |_| FULLSCREEN_TYPE), []);
        assert!(owners(&dictionary(&[("pid", number(-1))])).is_empty());
    }
}
