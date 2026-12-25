//! Process inspection through libproc and sysctl, without spawning `ps` or `lsof`.

use std::{ffi::CStr, mem, os::raw::c_void, ptr};

const PROCARGS_HEADER: usize = mem::size_of::<libc::c_int>();

#[repr(C)]
struct Timebase {
    numer: u32,
    denom: u32,
}

unsafe extern "C" {
    fn mach_timebase_info(info: *mut Timebase) -> libc::c_int;
}

/// Facts about one process that stay fixed for its lifetime, plus its CPU time so far.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Info {
    pub tdev: i32,
    /// Start time in microseconds since the Unix epoch.
    pub started_us: u64,
    /// User plus system CPU time in nanoseconds.
    pub cpu_ns: u64,
}

pub struct Procs {
    pids: Vec<libc::pid_t>,
    args: Vec<u8>,
    timebase: Timebase,
}

impl Procs {
    pub fn new() -> Self {
        let mut timebase = Timebase { numer: 1, denom: 1 };
        // SAFETY: the pointer is valid for the call; on failure the 1/1 default stays usable.
        if unsafe { mach_timebase_info(&mut timebase) } != 0 || timebase.denom == 0 {
            timebase = Timebase { numer: 1, denom: 1 };
        }
        let mut argmax: libc::c_int = 0;
        let mut size = mem::size_of_val(&argmax);
        let mut mib = [libc::CTL_KERN, libc::KERN_ARGMAX];
        // SAFETY: argmax and size describe one valid c_int buffer.
        let ok = unsafe {
            libc::sysctl(mib.as_mut_ptr(), 2, (&raw mut argmax).cast(), &mut size, ptr::null_mut(), 0)
        };
        let len = if ok == 0 && argmax > 0 { argmax as usize } else { 1 << 20 };
        Self { pids: Vec::new(), args: vec![0; len], timebase }
    }

    pub fn pids(&mut self) -> Vec<libc::pid_t> {
        // SAFETY: a null buffer asks for the current process count only.
        let count = unsafe { libc::proc_listallpids(ptr::null_mut(), 0) };
        if count <= 0 {
            return Vec::new();
        }
        // Leave room for processes that start between the two calls.
        self.pids.resize(count as usize + 64, 0);
        let bytes = mem::size_of_val(self.pids.as_slice()) as libc::c_int;
        // SAFETY: the buffer is `bytes` long.
        let got = unsafe { libc::proc_listallpids(self.pids.as_mut_ptr().cast(), bytes) };
        let got = (got.max(0) as usize).min(self.pids.len());
        self.pids[..got].iter().copied().filter(|&p| p > 0).collect()
    }

    /// The command line as `ps -ww -o command=` prints it: arguments joined by spaces.
    /// `None` when the process is gone or belongs to another user.
    pub fn command(&mut self, pid: libc::pid_t) -> Option<String> {
        let mut mib = [libc::CTL_KERN, libc::KERN_PROCARGS2, pid];
        let mut size = self.args.len();
        // SAFETY: the buffer is `size` bytes long and the kernel updates `size` to what it wrote.
        let ok = unsafe {
            libc::sysctl(mib.as_mut_ptr(), 3, self.args.as_mut_ptr().cast(), &mut size, ptr::null_mut(), 0)
        };
        if ok != 0 {
            return None;
        }
        parse_procargs(self.args.get(..size)?)
    }

    pub fn info(&self, pid: libc::pid_t) -> Option<Info> {
        let all: libc::proc_taskallinfo = pid_info(pid, libc::PROC_PIDTASKALLINFO)?;
        let ticks = all.ptinfo.pti_total_user + all.ptinfo.pti_total_system;
        let ns = u128::from(ticks) * u128::from(self.timebase.numer) / u128::from(self.timebase.denom);
        Some(Info {
            tdev: all.pbsd.e_tdev as i32,
            started_us: all.pbsd.pbi_start_tvsec * 1_000_000 + all.pbsd.pbi_start_tvusec,
            cpu_ns: ns as u64,
        })
    }

    pub fn cwd(&self, pid: libc::pid_t) -> String {
        let Some(paths) = pid_info::<libc::proc_vnodepathinfo>(pid, libc::PROC_PIDVNODEPATHINFO) else {
            return String::new();
        };
        let raw = &paths.pvi_cdir.vip_path;
        // SAFETY: same memory viewed as bytes; the slice covers exactly the array.
        let bytes = unsafe { std::slice::from_raw_parts(raw.as_ptr().cast::<u8>(), mem::size_of_val(raw)) };
        CStr::from_bytes_until_nul(bytes).map(|s| s.to_string_lossy().into_owned()).unwrap_or_default()
    }
}

/// `T` must be the plain C struct that `flavor` fills in.
fn pid_info<T>(pid: libc::pid_t, flavor: libc::c_int) -> Option<T> {
    let mut out = mem::MaybeUninit::<T>::zeroed();
    let size = mem::size_of::<T>() as libc::c_int;
    // SAFETY: the buffer is `size` bytes; the value is used only if the kernel filled all of it.
    unsafe {
        let got = libc::proc_pidinfo(pid, flavor, 0, out.as_mut_ptr().cast::<c_void>(), size);
        (got == size).then(|| out.assume_init())
    }
}

/// Layout: argc, executable path, NUL padding, then argc NUL-terminated arguments, then the
/// environment. Only the arguments are ever read.
fn parse_procargs(buf: &[u8]) -> Option<String> {
    let argc = i32::from_ne_bytes(buf.get(..PROCARGS_HEADER)?.try_into().ok()?);
    let rest = &buf[PROCARGS_HEADER..];
    let path_end = rest.iter().position(|&b| b == 0)?;
    let args_start = path_end + rest[path_end..].iter().position(|&b| b != 0)?;
    let mut out = String::new();
    for (i, arg) in rest[args_start..].split(|&b| b == 0).take(argc.max(0) as usize).enumerate() {
        if i > 0 {
            out.push(' ');
        }
        for c in String::from_utf8_lossy(arg).chars() {
            // ps escapes control characters too, so an argument can never fake a separate word.
            if c.is_ascii_control() && c != '\t' {
                out.push_str(&format!("\\{:03o}", c as u32));
            } else {
                out.push(c);
            }
        }
    }
    Some(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_arguments_and_never_the_environment() {
        let mut buf = 3i32.to_ne_bytes().to_vec();
        buf.extend(b"/usr/bin/node\0\0\0\0node\0a\nb\0x y\0TOKEN=secret\0");
        assert_eq!(parse_procargs(&buf).unwrap(), "node a\\012b x y");
        assert_eq!(parse_procargs(&[1, 0]), None);
        assert_eq!(parse_procargs(&[1, 0, 0, 0]), None);
    }

    #[test]
    fn reads_this_process() {
        let mut p = Procs::new();
        let me = std::process::id() as i32;
        assert!(p.pids().contains(&me));
        assert!(p.command(me).unwrap().contains("mor_watcher"));
        assert_eq!(p.cwd(me), std::env::current_dir().unwrap().to_string_lossy());
        let before = p.info(me).unwrap();
        let t = std::time::Instant::now();
        while t.elapsed().as_millis() < 100 {
            std::hint::spin_loop();
        }
        let after = p.info(me).unwrap();
        assert_eq!(before.started_us, after.started_us);
        // Wrong time units would be off by a factor of about 42 on Apple silicon.
        let used = after.cpu_ns - before.cpu_ns;
        assert!((20_000_000..2_000_000_000).contains(&used), "{used}");
    }
}
