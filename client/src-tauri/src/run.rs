//! Runs a program with limits on time, memory and output, and ends everything that it started.

use std::{
    io::{self, Read, Write},
    process::{ChildStderr, ChildStdout, Command, Stdio},
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
        mpsc,
    },
    thread,
    time::{Duration, Instant},
};

use serde::Serialize;

#[derive(Clone, Copy)]
pub struct Limits {
    pub cpu: Duration,
    /// For programs that wait instead of working.
    pub wall: Duration,
    /// In bytes.
    pub memory: u64,
    /// In bytes, of the standard output.
    pub output: usize,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum End {
    Finished,
    Crashed,
    Time,
    Memory,
    Output,
    Stopped,
}

/// Why a program crashed, when the system tells.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Cause {
    BadAddress,
    Arithmetic,
    /// Only Windows tells this apart from `BadAddress`.
    #[cfg_attr(not(windows), expect(dead_code))]
    StackOverflow,
    Aborted,
    #[cfg_attr(not(windows), expect(dead_code))]
    MissingLibrary,
    ExitCode,
    Other,
}

#[derive(Debug)]
pub struct Outcome {
    pub end: End,
    pub cause: Option<Cause>,
    pub code: i32,
    pub cpu: Duration,
    /// The most memory held at once, in bytes. Zero when the program was too quick to measure.
    pub memory: u64,
    pub stdout: Vec<u8>,
    pub stderr: Vec<u8>,
}

struct Exit {
    code: i32,
    cause: Option<Cause>,
    cpu: Duration,
    memory: u64,
}

struct Usage {
    cpu: Duration,
    memory: u64,
}

const STDERR_LIMIT: usize = 128 * 1024;

/// Reads a pipe to its end in the background, keeping at most `limit` bytes.
struct Collector {
    result: mpsc::Receiver<Vec<u8>>,
    full: Arc<AtomicBool>,
}

impl Collector {
    fn new(mut pipe: impl Read + Send + 'static, limit: usize) -> Self {
        let (sender, result) = mpsc::channel();
        let full = Arc::new(AtomicBool::new(false));
        let is_full = full.clone();
        thread::spawn(move || {
            let mut kept = Vec::new();
            let mut buffer = [0; 32 * 1024];
            loop {
                match pipe.read(&mut buffer) {
                    Ok(0) | Err(_) => break,
                    Ok(count) => {
                        let room = limit - kept.len();
                        kept.extend_from_slice(&buffer[..count.min(room)]);
                        if count > room {
                            is_full.store(true, Ordering::Relaxed);
                        }
                    }
                }
            }
            let _ = sender.send(kept);
        });
        Self { result, full }
    }

    fn finish(self) -> Vec<u8> {
        // The pipe stays open as long as any process that got away still holds it, so do not wait for ever
        self.result.recv_timeout(Duration::from_secs(2)).unwrap_or_default()
    }
}

pub fn run(mut command: Command, input: Arc<[u8]>, limits: &Limits, stop: &AtomicBool) -> io::Result<Outcome> {
    command.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped());
    let mut process = system::Process::start(command, limits)?;
    let started = Instant::now();

    if let Some(mut stdin) = process.child.stdin.take() {
        // A program may well stop reading before the end: the broken pipe is not an error
        thread::spawn(move || drop(stdin.write_all(&input)));
    }
    let stdout: ChildStdout = process.child.stdout.take().expect("piped above");
    let stderr: ChildStderr = process.child.stderr.take().expect("piped above");
    let stdout = Collector::new(stdout, limits.output);
    let stderr = Collector::new(stderr, STDERR_LIMIT);

    let mut end = None;
    let mut pause = Duration::from_micros(300);
    let exit = loop {
        if let Some(exit) = process.try_wait()? {
            break exit;
        }
        let usage = process.usage();
        end = if stop.load(Ordering::Relaxed) {
            Some(End::Stopped)
        } else if usage.cpu > limits.cpu || started.elapsed() > limits.wall {
            Some(End::Time)
        } else if usage.memory > limits.memory {
            Some(End::Memory)
        } else if stdout.full.load(Ordering::Relaxed) {
            Some(End::Output)
        } else {
            None
        };
        if end.is_some() {
            process.kill();
            break process.wait()?;
        }
        thread::sleep(pause);
        pause = (pause * 5 / 4).min(Duration::from_millis(8));
    };
    // Whatever the program started must not outlive it
    process.kill();

    let is_full = stdout.full.clone();
    let (stdout, stderr) = (stdout.finish(), stderr.finish());
    let end = end.unwrap_or_else(|| {
        if exit.memory > limits.memory {
            End::Memory
        } else if exit.cpu > limits.cpu {
            End::Time
        } else if is_full.load(Ordering::Relaxed) {
            End::Output
        } else if exit.cause.is_some() {
            End::Crashed
        } else {
            End::Finished
        }
    });
    Ok(Outcome {
        end,
        cause: exit.cause.filter(|_| end == End::Crashed),
        code: exit.code,
        cpu: exit.cpu,
        memory: exit.memory,
        stdout,
        stderr,
    })
}

#[cfg(unix)]
mod system {
    use std::{
        io,
        os::unix::process::CommandExt,
        process::{Child, Command},
        time::Duration,
    };

    use super::{Cause, Exit, Limits, Usage};

    #[cfg(target_os = "linux")]
    type Resource = libc::__rlimit_resource_t;
    #[cfg(not(target_os = "linux"))]
    type Resource = libc::c_int;

    pub struct Process {
        pub child: Child,
        id: libc::pid_t,
        /// The most memory seen so far, in bytes.
        peak: u64,
        /// The kernel counts the memory of this program into the child's record, because the child starts as a copy.
        inherited: u64,
        done: bool,
    }

    fn limit(resource: Resource, soft: u64, hard: u64) {
        let limit = libc::rlimit { rlim_cur: soft, rlim_max: hard };
        // SAFETY: setrlimit only reads the struct
        unsafe { libc::setrlimit(resource, &limit) };
    }

    fn duration(time: libc::timeval) -> Duration {
        Duration::new(time.tv_sec.max(0) as u64, time.tv_usec.max(0) as u32 * 1000)
    }

    /// Linux tells in /proc what a process uses.
    #[cfg(target_os = "linux")]
    mod kernel {
        use std::{fs, time::Duration};

        /// What `ru_maxrss` counts in.
        pub const RECORD_UNIT: u64 = 1024;

        /// Ends the process with this program, however that ends. May be called between fork and exec.
        pub fn end_with_parent(_: &super::Limits) {
            // SAFETY: only sets a flag of this process
            unsafe { libc::prctl(libc::PR_SET_PDEATHSIG, libc::SIGKILL) };
        }

        /// A line such as "VmHWM:     1234 kB" from /proc/…/status, in bytes.
        fn status_field(path: &str, name: &str) -> Option<u64> {
            let status = fs::read_to_string(path).ok()?;
            let line = status.lines().find_map(|line| line.strip_prefix(name))?;
            line.split_whitespace().next()?.parse::<u64>().ok().map(|kilobytes| kilobytes * 1024)
        }

        /// The memory of this program that a new process starts with.
        pub fn inherited() -> u64 {
            status_field("/proc/self/status", "VmHWM:").unwrap_or(0)
        }

        /// The most memory held so far, in bytes.
        pub fn memory(id: libc::pid_t) -> Option<u64> {
            status_field(&format!("/proc/{id}/status"), "VmHWM:")
        }

        /// Time used by the process and by its children that have ended.
        pub fn cpu_time(id: libc::pid_t) -> Option<Duration> {
            let stat = fs::read_to_string(format!("/proc/{id}/stat")).ok()?;
            // The name in brackets may contain spaces, so start after it
            let fields: Vec<&str> = stat[stat.rfind(')')? + 1..].split_whitespace().collect();
            let ticks: u64 = fields.get(11..15)?.iter().filter_map(|field| field.parse::<u64>().ok()).sum();
            // SAFETY: sysconf has no preconditions
            let per_second = unsafe { libc::sysconf(libc::_SC_CLK_TCK) }.max(1) as u64;
            Some(Duration::from_millis(ticks * 1000 / per_second))
        }
    }

    /// macOS has a call for it.
    #[cfg(target_os = "macos")]
    mod kernel {
        use std::{mem::zeroed, time::Duration};

        pub const RECORD_UNIT: u64 = 1;

        /// There is no such thing here, so the process gets an alarm that ends it a little after its time.
        pub fn end_with_parent(limits: &super::Limits) {
            // SAFETY: only sets the alarm of this process
            unsafe { libc::alarm(limits.wall.as_secs() as libc::c_uint + 5) };
        }

        pub fn inherited() -> u64 {
            0
        }

        fn record(id: libc::pid_t) -> Option<libc::rusage_info_v4> {
            // SAFETY: plain data, filled in by the call, which is told what kind it is
            unsafe {
                let mut record: libc::rusage_info_v4 = zeroed();
                let result = libc::proc_pid_rusage(id, libc::RUSAGE_INFO_V4, (&raw mut record).cast());
                (result == 0).then_some(record)
            }
        }

        pub fn memory(id: libc::pid_t) -> Option<u64> {
            record(id).map(|record| record.ri_lifetime_max_phys_footprint)
        }

        /// The kernel counts in ticks, and those of Apple's own processors are not nanoseconds.
        #[expect(deprecated, reason = "one call is not worth another crate")]
        pub fn cpu_time(id: libc::pid_t) -> Option<Duration> {
            let record = record(id)?;
            let ticks = u128::from(record.ri_user_time + record.ri_system_time);
            // SAFETY: plain data, filled in by the call
            let base = unsafe {
                let mut base: libc::mach_timebase_info = zeroed();
                libc::mach_timebase_info(&mut base);
                base
            };
            let nanoseconds = ticks * u128::from(base.numer) / u128::from(base.denom.max(1));
            Some(Duration::from_nanos(nanoseconds as u64))
        }
    }

    impl Process {
        pub fn start(mut command: Command, limits: &Limits) -> io::Result<Self> {
            let limits = *limits;
            let seconds = limits.cpu.as_secs() + 2;
            // SAFETY: only calls that are allowed between fork and exec
            unsafe {
                command.pre_exec(move || {
                    // A group of its own, so that all it starts can be ended together
                    libc::setpgid(0, 0);
                    kernel::end_with_parent(&limits);
                    limit(libc::RLIMIT_CPU, seconds, seconds + 1);
                    limit(libc::RLIMIT_CORE, 0, 0);
                    limit(libc::RLIMIT_FSIZE, 256 << 20, 256 << 20);
                    // Deep recursion works on the judge, so it has to work here
                    let mut stack = libc::rlimit { rlim_cur: 0, rlim_max: 0 };
                    if libc::getrlimit(libc::RLIMIT_STACK, &mut stack) == 0 {
                        limit(libc::RLIMIT_STACK, stack.rlim_max, stack.rlim_max);
                    }
                    Ok(())
                });
            }
            let inherited = kernel::inherited();
            let child = command.spawn()?;
            let id = child.id() as libc::pid_t;
            Ok(Self { child, id, peak: 0, inherited, done: false })
        }

        pub fn usage(&mut self) -> Usage {
            if let Some(memory) = kernel::memory(self.id) {
                self.peak = self.peak.max(memory);
            }
            Usage { cpu: kernel::cpu_time(self.id).unwrap_or_default(), memory: self.peak }
        }

        fn collect(&mut self, options: libc::c_int) -> io::Result<Option<Exit>> {
            let mut status = 0;
            // SAFETY: rusage is plain data, filled in by wait4
            let mut usage: libc::rusage = unsafe { std::mem::zeroed() };
            loop {
                // SAFETY: the pointers are valid for the call
                match unsafe { libc::wait4(self.id, &mut status, options, &mut usage) } {
                    0 => return Ok(None),
                    -1 => {
                        let error = io::Error::last_os_error();
                        if error.kind() != io::ErrorKind::Interrupted {
                            return Err(error);
                        }
                    }
                    _ => break,
                }
            }
            self.done = true;
            let recorded = usage.ru_maxrss.max(0) as u64 * kernel::RECORD_UNIT;
            let memory = if recorded > self.inherited { recorded } else { self.peak };
            let (code, cause) = if libc::WIFSIGNALED(status) {
                let signal = libc::WTERMSIG(status);
                let cause = match signal {
                    libc::SIGSEGV | libc::SIGBUS => Cause::BadAddress,
                    libc::SIGFPE => Cause::Arithmetic,
                    // See the options for Apple's processors in tools.rs
                    libc::SIGTRAP if cfg!(target_os = "macos") => Cause::Arithmetic,
                    libc::SIGABRT => Cause::Aborted,
                    _ => Cause::Other,
                };
                (signal, Some(cause))
            } else {
                let code = libc::WEXITSTATUS(status);
                (code, (code != 0).then_some(Cause::ExitCode))
            };
            Ok(Some(Exit { code, cause, cpu: duration(usage.ru_utime) + duration(usage.ru_stime), memory }))
        }

        pub fn try_wait(&mut self) -> io::Result<Option<Exit>> {
            self.collect(libc::WNOHANG)
        }

        pub fn wait(&mut self) -> io::Result<Exit> {
            Ok(self.collect(0)?.expect("wait4 without WNOHANG waits"))
        }

        pub fn kill(&self) {
            // SAFETY: a negative id means the whole group, which was made for this process alone
            unsafe { libc::kill(-self.id, libc::SIGKILL) };
        }
    }

    impl Drop for Process {
        fn drop(&mut self) {
            if !self.done {
                self.kill();
                let _ = self.wait();
            }
        }
    }
}

#[cfg(windows)]
mod system {
    use std::{
        ffi::c_void,
        io,
        mem::{size_of, zeroed},
        os::windows::{io::AsRawHandle, process::CommandExt},
        process::{Child, Command},
        ptr::null,
        time::Duration,
    };

    use windows_sys::Win32::{
        Foundation::{
            CloseHandle, HANDLE, STATUS_ACCESS_VIOLATION, STATUS_DLL_NOT_FOUND, STATUS_ENTRYPOINT_NOT_FOUND,
            STATUS_FLOAT_DIVIDE_BY_ZERO, STATUS_INTEGER_DIVIDE_BY_ZERO, STATUS_INTEGER_OVERFLOW,
            STATUS_STACK_BUFFER_OVERRUN, STATUS_STACK_OVERFLOW,
        },
        System::{
            JobObjects::{
                AssignProcessToJobObject, CreateJobObjectW, JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION,
                JOB_OBJECT_LIMIT_JOB_MEMORY, JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
                JOBOBJECT_BASIC_ACCOUNTING_INFORMATION, JOBOBJECT_EXTENDED_LIMIT_INFORMATION, JOBOBJECTINFOCLASS,
                JobObjectBasicAccountingInformation, JobObjectExtendedLimitInformation, QueryInformationJobObject,
                SetInformationJobObject, TerminateJobObject,
            },
            Threading::CREATE_NO_WINDOW,
        },
    };

    use super::{Cause, Exit, Limits, Usage};

    /// Everything the program starts belongs to this job, and ends when the job is closed.
    struct Job(HANDLE);

    // SAFETY: a job handle may be used from any thread
    unsafe impl Send for Job {}

    impl Job {
        fn new(memory: u64) -> io::Result<Self> {
            // SAFETY: both arguments may be null
            let handle = unsafe { CreateJobObjectW(null(), null()) };
            if handle.is_null() {
                return Err(io::Error::last_os_error());
            }
            let job = Self(handle);
            // SAFETY: plain data
            let mut limits: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = unsafe { zeroed() };
            limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
                | JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION
                | JOB_OBJECT_LIMIT_JOB_MEMORY;
            // Some room above the limit, so that the program is caught at it and does not crash first
            limits.JobMemoryLimit = memory.saturating_add(64 << 20).try_into().unwrap_or(usize::MAX);
            // SAFETY: the pointer and the size describe `limits`
            let done = unsafe {
                SetInformationJobObject(
                    job.0,
                    JobObjectExtendedLimitInformation,
                    (&raw const limits).cast::<c_void>(),
                    size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
                )
            };
            if done == 0 { Err(io::Error::last_os_error()) } else { Ok(job) }
        }

        fn ask<T>(&self, class: JOBOBJECTINFOCLASS) -> Option<T> {
            // SAFETY: only used with the plain structs that belong to `class`
            unsafe {
                let mut answer: T = zeroed();
                let pointer = (&raw mut answer).cast::<c_void>();
                let done =
                    QueryInformationJobObject(self.0, class, pointer, size_of::<T>() as u32, std::ptr::null_mut());
                (done != 0).then_some(answer)
            }
        }

        fn usage(&self) -> Usage {
            let times: Option<JOBOBJECT_BASIC_ACCOUNTING_INFORMATION> = self.ask(JobObjectBasicAccountingInformation);
            let memory: Option<JOBOBJECT_EXTENDED_LIMIT_INFORMATION> = self.ask(JobObjectExtendedLimitInformation);
            Usage {
                // In units of 100 nanoseconds
                cpu: times.map_or(Duration::ZERO, |times| {
                    Duration::from_nanos((times.TotalUserTime + times.TotalKernelTime).max(0) as u64 * 100)
                }),
                memory: memory.map_or(0, |memory| memory.PeakJobMemoryUsed as u64),
            }
        }
    }

    impl Drop for Job {
        fn drop(&mut self) {
            // SAFETY: the handle is open and is not used again
            unsafe { CloseHandle(self.0) };
        }
    }

    pub struct Process {
        pub child: Child,
        job: Job,
    }

    impl Process {
        pub fn start(mut command: Command, limits: &Limits) -> io::Result<Self> {
            let job = Job::new(limits.memory)?;
            let child = command.creation_flags(CREATE_NO_WINDOW).spawn()?;
            // SAFETY: both handles are open
            if unsafe { AssignProcessToJobObject(job.0, child.as_raw_handle()) } == 0 {
                let error = io::Error::last_os_error();
                let mut child = child;
                // A program that has already ended cannot join, and does not need to
                if child.try_wait()?.is_none() {
                    let _ = child.kill();
                    return Err(error);
                }
                return Ok(Self { child, job });
            }
            Ok(Self { child, job })
        }

        pub fn usage(&mut self) -> Usage {
            self.job.usage()
        }

        fn exit(&self, code: i32) -> Exit {
            let usage = self.job.usage();
            let cause = match code {
                0 => None,
                STATUS_ACCESS_VIOLATION => Some(Cause::BadAddress),
                STATUS_STACK_OVERFLOW => Some(Cause::StackOverflow),
                STATUS_INTEGER_DIVIDE_BY_ZERO | STATUS_INTEGER_OVERFLOW | STATUS_FLOAT_DIVIDE_BY_ZERO => {
                    Some(Cause::Arithmetic)
                }
                STATUS_DLL_NOT_FOUND | STATUS_ENTRYPOINT_NOT_FOUND => Some(Cause::MissingLibrary),
                // What abort() ends with, in the old and in the new library of C
                3 | STATUS_STACK_BUFFER_OVERRUN => Some(Cause::Aborted),
                code if code < 0 => Some(Cause::Other),
                _ => Some(Cause::ExitCode),
            };
            Exit { code, cause, cpu: usage.cpu, memory: usage.memory }
        }

        pub fn try_wait(&mut self) -> io::Result<Option<Exit>> {
            Ok(self.child.try_wait()?.map(|status| self.exit(status.code().unwrap_or(-1))))
        }

        pub fn wait(&mut self) -> io::Result<Exit> {
            let status = self.child.wait()?;
            Ok(self.exit(status.code().unwrap_or(-1)))
        }

        pub fn kill(&self) {
            // SAFETY: the job is open
            unsafe { TerminateJobObject(self.job.0, 1) };
        }
    }
}
