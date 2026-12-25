//! Finds the compilers and interpreters on this computer, and turns a source file into something that can run.

use std::{
    collections::{BTreeMap, hash_map::DefaultHasher},
    env,
    ffi::OsString,
    fs,
    hash::{Hash, Hasher},
    io,
    path::{Path, PathBuf},
    process::Command,
    sync::{Arc, atomic::AtomicBool},
    time::Duration,
};

use serde::{Deserialize, Serialize};

use crate::run::{End, Limits, run};

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Kind {
    Cpp,
    C,
    Python,
    Pypy,
    Pascal,
    Java,
    Go,
    Rust,
}

impl Kind {
    pub const ALL: [Self; 8] =
        [Self::Cpp, Self::C, Self::Python, Self::Pypy, Self::Pascal, Self::Java, Self::Go, Self::Rust];

    /// Names of the program, the preferred one first.
    fn programs(self) -> &'static [&'static str] {
        match self {
            Self::Cpp => &["g++", "clang++"],
            Self::C => &["gcc", "clang"],
            // "py" finds the installed versions on Windows even when none of them is on the PATH
            Self::Python if cfg!(windows) => &["python", "python3", "py"],
            Self::Python => &["python3", "python"],
            Self::Pypy => &["pypy3"],
            Self::Pascal => &["fpc"],
            Self::Java => &["javac"],
            Self::Go => &["go"],
            Self::Rust => &["rustc"],
        }
    }

    fn version_argument(self) -> &'static str {
        match self {
            Self::Pascal => "-iV",
            // Java 8 knows only this spelling
            Self::Java => "-version",
            Self::Go => "version",
            _ => "--version",
        }
    }
}

#[derive(Clone, Debug, Serialize)]
pub struct Tool {
    pub kind: Kind,
    pub path: PathBuf,
    pub version: String,
    /// Picked by the person rather than found.
    pub chosen: bool,
}

pub type Tools = BTreeMap<Kind, Tool>;

const fn megabytes(count: u64) -> u64 {
    count << 20
}

/// Folders to look in besides the PATH, where the usual installers put things.
fn usual_folders() -> Vec<PathBuf> {
    if cfg!(target_os = "macos") {
        // What is started from the Dock does not get the PATH of the Terminal
        let mut folders: Vec<PathBuf> = [
            "/opt/homebrew/bin",
            "/usr/local/bin",
            "/opt/local/bin",
            "/Library/Frameworks/Python.framework/Versions/Current/bin",
            "/usr/local/go/bin",
            "/opt/homebrew/opt/openjdk/bin",
            "/usr/local/opt/openjdk/bin",
        ]
        .map(PathBuf::from)
        .into();
        folders.extend(subfolders(Path::new("/Library/Java/JavaVirtualMachines"), "", "Contents/Home/bin"));
        if let Some(home) = env::home_dir() {
            folders.extend([".local/bin", ".cargo/bin", "go/bin"].map(|folder| home.join(folder)));
        }
        folders.push("/usr/bin".into());
        return folders;
    }
    if !cfg!(windows) {
        let mut folders: Vec<PathBuf> =
            ["/usr/local/bin", "/usr/bin", "/usr/local/go/bin", "/snap/bin"].map(PathBuf::from).into();
        if let Some(home) = env::home_dir() {
            folders.extend([".local/bin", ".cargo/bin", "go/bin"].map(|folder| home.join(folder)));
        }
        return folders;
    }

    let from = |name: &str| env::var_os(name).map(PathBuf::from);
    let programs: Vec<PathBuf> =
        ["ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"].into_iter().filter_map(from).collect();
    let system = PathBuf::from(env::var("SystemDrive").unwrap_or_else(|_| "C:".into()) + "\\");
    let mut folders = Vec::new();
    for base in &programs {
        folders.extend(
            [
                "CodeBlocks\\MinGW\\bin",
                "Dev-Cpp\\MinGW64\\bin",
                "Dev-Cpp\\MinGW32\\bin",
                "Dev-Cpp\\TDM-GCC-64\\bin",
                "Embarcadero\\Dev-Cpp\\TDM-GCC-64\\bin",
                "Red Panda C++\\MinGW64\\bin",
                "RedPanda-Cpp\\mingw64\\bin",
                "LLVM\\bin",
                "Go\\bin",
            ]
            .map(|folder| base.join(folder)),
        );
        folders.extend(subfolders(base, "Python3", ""));
        folders.extend(subfolders(&base.join("Java"), "jdk", "bin"));
        folders.extend(subfolders(&base.join("Eclipse Adoptium"), "jdk", "bin"));
    }
    folders.extend(
        [
            "msys64\\ucrt64\\bin",
            "msys64\\mingw64\\bin",
            "msys64\\clang64\\bin",
            "mingw64\\bin",
            "MinGW\\bin",
            "TDM-GCC-64\\bin",
            "w64devkit\\bin",
            "CodeBlocks\\MinGW\\bin",
            "Dev-Cpp\\MinGW64\\bin",
        ]
        .map(|folder| system.join(folder)),
    );
    folders.extend(subfolders(&system, "Python3", ""));
    for (base, inside) in [(system.join("FPC"), "bin"), (system.join("lazarus").join("fpc"), "bin")] {
        for version in subfolders(&base, "", inside) {
            folders.extend(subfolders(&version, "", ""));
        }
    }
    if let Some(local) = from("LOCALAPPDATA") {
        folders.extend(subfolders(&local.join("Programs\\Python"), "Python3", ""));
        folders.push(local.join("Microsoft\\WinGet\\Links"));
    }
    if let Some(home) = env::home_dir() {
        folders.extend(["scoop\\shims", ".cargo\\bin"].map(|folder| home.join(folder)));
    }
    if let Some(java) = from("JAVA_HOME") {
        folders.push(java.join("bin"));
    }
    folders
}

/// `base/<start…>/inside` for every such folder, the newest version first.
fn subfolders(base: &Path, start: &str, inside: &str) -> Vec<PathBuf> {
    let mut found: Vec<PathBuf> = fs::read_dir(base)
        .into_iter()
        .flatten()
        .flatten()
        .filter(|entry| {
            let name = entry.file_name().to_string_lossy().to_lowercase();
            name.starts_with(&start.to_lowercase()) && entry.path().is_dir()
        })
        .map(|entry| if inside.is_empty() { entry.path() } else { entry.path().join(inside) })
        .collect();
    found.sort();
    found.reverse();
    found
}

/// The first line a program prints when asked for its version, or None when it does not work.
fn ask_version(kind: Kind, path: &Path) -> Option<String> {
    let mut command = Command::new(path);
    command.arg(kind.version_argument());
    with_own_folder(&mut command, path);
    let limits =
        Limits { cpu: Duration::from_secs(8), wall: Duration::from_secs(12), memory: megabytes(1024), output: 4096 };
    let outcome = run(command, Arc::from([]), &limits, &AtomicBool::new(false)).ok()?;
    if outcome.end != End::Finished {
        return None;
    }
    // Java 8 and Python 2 answer on the error stream
    let text = [outcome.stdout, outcome.stderr].concat();
    let text = String::from_utf8_lossy(&text);
    let line = text.lines().map(str::trim).find(|line| !line.is_empty())?;
    if matches!(kind, Kind::Python) && !line.starts_with("Python 3") {
        return None;
    }
    Some(line.chars().take(120).collect())
}

/// Compilers for Windows need the libraries that sit beside them.
fn with_own_folder(command: &mut Command, program: &Path) {
    let Some(folder) = program.parent().filter(|folder| !folder.as_os_str().is_empty()) else { return };
    let others = env::var_os("PATH").unwrap_or_default();
    let paths = std::iter::once(folder.to_path_buf()).chain(env::split_paths(&others));
    if let Ok(joined) = env::join_paths(paths) {
        command.env("PATH", joined);
    }
}

pub fn check(kind: Kind, path: &Path, chosen: bool) -> Option<Tool> {
    ask_version(kind, path).map(|version| Tool { kind, path: path.to_path_buf(), version, chosen })
}

/// The file that the person means: they may give the folder it is in, or copy the path with quotes around it.
pub fn meant(kind: Kind, given: &str) -> Option<PathBuf> {
    let path = PathBuf::from(given.trim().trim_matches('"').trim());
    if !path.is_absolute() {
        return None;
    }
    if path.is_dir() {
        let inside = |name: &&str| path.join(format!("{name}{}", env::consts::EXE_SUFFIX));
        return kind.programs().iter().map(inside).find(|file| file.is_file());
    }
    Some(path)
}

/// Programs with a number behind their name, like `g++-15`, the highest first.
fn numbered(name: &str, folders: &[PathBuf]) -> Vec<PathBuf> {
    let mut found: Vec<(u32, PathBuf)> = folders
        .iter()
        .flat_map(|folder| fs::read_dir(folder).into_iter().flatten().flatten())
        .filter_map(|entry| {
            let number = entry.file_name().to_str()?.strip_prefix(name)?.strip_prefix('-')?.parse().ok()?;
            Some((number, entry.path()))
        })
        .collect();
    found.sort_by_key(|(number, _)| std::cmp::Reverse(*number));
    found.into_iter().map(|(_, path)| path).collect()
}

/// In /usr/bin of macOS there are only stand-ins for compilers. Until the tools of Apple are installed, each of them
/// opens a dialog when it is started, so they must not even be asked for their version.
fn has_apple_tools() -> bool {
    Command::new("/usr/bin/xcode-select").arg("-p").output().is_ok_and(|output| output.status.success())
}

fn find(kind: Kind, folders: &[PathBuf]) -> Option<Tool> {
    // On macOS `g++` is another name for clang. The real one, which the judge has too, is called `g++-15` or so.
    if cfg!(target_os = "macos") && matches!(kind, Kind::Cpp | Kind::C) {
        let real = numbered(kind.programs()[0], folders);
        if let Some(tool) = real.iter().find_map(|path| check(kind, path, false)) {
            return Some(tool);
        }
    }
    kind.programs().iter().find_map(|name| {
        folders
            .iter()
            .map(|folder| folder.join(format!("{name}{}", env::consts::EXE_SUFFIX)))
            .filter(|path| path.is_file() || (cfg!(windows) && path.symlink_metadata().is_ok()))
            .find_map(|path| check(kind, &path, false))
    })
}

/// Everything usable. The person's own choices come first, unless they stopped working.
pub fn find_all(chosen: &BTreeMap<Kind, PathBuf>) -> Tools {
    let mut folders: Vec<PathBuf> = env::var_os("PATH").map_or_else(Vec::new, |path| env::split_paths(&path).collect());
    folders.extend(usual_folders());
    let mut seen = std::collections::HashSet::new();
    folders.retain(|folder| folder.is_absolute() && seen.insert(folder.clone()));
    if cfg!(target_os = "macos") && !has_apple_tools() {
        folders.retain(|folder| folder != Path::new("/usr/bin"));
    }

    std::thread::scope(|scope| {
        let searches = Kind::ALL.map(|kind| {
            let (folders, chosen) = (&folders, chosen.get(&kind));
            scope.spawn(move || {
                chosen.and_then(|path| check(kind, path, true)).or_else(|| find(kind, folders)).map(|tool| (kind, tool))
            })
        });
        searches.into_iter().filter_map(|search| search.join().ok().flatten()).collect()
    })
}

/// The tool and the version of the language that a language of the judge asks for.
pub fn for_language(key: &str) -> Option<(Kind, &'static str)> {
    Some(match key {
        "CPP03" => (Kind::Cpp, "c++03"),
        "CPP11" => (Kind::Cpp, "c++11"),
        "CPP14" | "CPPTHEMIS" => (Kind::Cpp, "c++14"),
        "CPP17" | "CLANGX" => (Kind::Cpp, "c++17"),
        "CPP20" => (Kind::Cpp, "c++20"),
        "CPP23" => (Kind::Cpp, "c++23"),
        "C" | "CLANG" => (Kind::C, "c99"),
        "C11" => (Kind::C, "c11"),
        "PY3" => (Kind::Python, ""),
        "PYPY3" => (Kind::Pypy, ""),
        "PAS" => (Kind::Pascal, ""),
        "GO" => (Kind::Go, ""),
        "RUST" => (Kind::Rust, ""),
        _ if key.starts_with("JAVA") => (Kind::Java, ""),
        _ => return None,
    })
}

/// What the judge defines, so that `#ifdef` goes the same way here. For C++ Themis it does as Themis itself, which knows
/// nothing of ONLINE_JUDGE: there, code that opens files only outside of a judge does open them.
fn defined_for(key: &str) -> &'static str {
    if key == "CPPTHEMIS" { "-DTHEMIS" } else { "-DONLINE_JUDGE" }
}

/// Old compilers know the newer standards by their draft names.
fn standard_for(version: &str, standard: &'static str) -> &'static str {
    let major = version
        .split_whitespace()
        .rev()
        .filter(|word| word.contains('.'))
        .find_map(|word| word.split('.').next()?.parse::<u32>().ok())
        .unwrap_or(99);
    match standard {
        "c++14" if major < 5 => "c++1y",
        "c++17" if major < 8 => "c++1z",
        "c++20" if major < 10 => "c++2a",
        "c++23" if major < 14 => "c++2b",
        other => other,
    }
}

/// A program that is ready to run.
#[derive(Clone, Debug)]
pub struct Program {
    path: PathBuf,
    arguments: Vec<OsString>,
    /// The compiler or interpreter: its folder may hold libraries that the program needs.
    tool: PathBuf,
    pub java: bool,
}

/// What Java itself may take on top of the memory of the program, in bytes.
const JAVA_ITSELF: u64 = 512 << 20;

impl Program {
    /// The command that starts the program, and the memory it may take in all.
    pub fn command(&self, folder: &Path, memory: u64) -> (Command, u64) {
        let mut command = Command::new(&self.path);
        if self.java {
            // Java takes much more than the program asks for, unless it is told the limit
            command.arg(format!("-Xmx{}m", memory >> 20)).args(["-Xms8m", "-XX:+UseSerialGC"]);
        }
        command.args(&self.arguments).current_dir(folder);
        // Without these, Python on Windows breaks on Vietnamese text
        command.env("PYTHONUTF8", "1").env("PYTHONIOENCODING", "utf-8").env("PYTHONDONTWRITEBYTECODE", "1");
        with_own_folder(&mut command, &self.tool);
        (command, if self.java { memory.saturating_add(JAVA_ITSELF) } else { memory })
    }
}

#[derive(Debug, Serialize)]
#[serde(tag = "problem", rename_all = "snake_case")]
pub enum BuildError {
    /// This language cannot be run here at all.
    Language,
    /// The compiler is not installed.
    Missing {
        kind: Kind,
    },
    /// The compiler refused the source.
    Source {
        message: String,
    },
    /// The compiler took too long.
    Slow,
    Stopped,
    System {
        message: String,
    },
}

impl From<io::Error> for BuildError {
    fn from(error: io::Error) -> Self {
        Self::System { message: error.to_string() }
    }
}

/// The name of the class that Java wants the file to have.
fn java_class(source: &str) -> &str {
    let is_name = |c: char| c.is_alphanumeric() || c == '_' || c == '$';
    let name_after = |marker: &str| {
        source.split_once(marker).map(|(_, rest)| {
            let rest = rest.trim_start();
            &rest[..rest.find(|c| !is_name(c)).unwrap_or(rest.len())]
        })
    };
    name_after("public class ")
        .or_else(|| name_after("public final class "))
        .or_else(|| name_after("class "))
        .filter(|name| !name.is_empty())
        .unwrap_or("Main")
}

const KEPT_BUILDS: usize = 12;

/// Removes the builds that were not used for the longest time.
fn forget_old_builds(folder: &Path) {
    let mut builds: Vec<_> = fs::read_dir(folder)
        .into_iter()
        .flatten()
        .flatten()
        .filter_map(|entry| Some((entry.metadata().ok()?.modified().ok()?, entry.path())))
        .collect();
    builds.sort();
    for (_, path) in builds.iter().rev().skip(KEPT_BUILDS) {
        let _ = fs::remove_dir_all(path);
    }
}

/// The short name Windows gives a folder, like `C:\\Users\\NGUYNV~1`, if that one is free of Vietnamese letters.
#[cfg(windows)]
fn short_name(folder: &Path) -> Option<PathBuf> {
    use std::os::windows::ffi::{OsStrExt, OsStringExt};
    use windows_sys::Win32::Storage::FileSystem::GetShortPathNameW;

    let long: Vec<u16> = folder.as_os_str().encode_wide().chain([0]).collect();
    let mut short = vec![0u16; 1024];
    // SAFETY: `long` ends with a zero, and `short` has the length that is given
    let length = unsafe { GetShortPathNameW(long.as_ptr(), short.as_mut_ptr(), short.len() as u32) } as usize;
    let short = PathBuf::from(std::ffi::OsString::from_wide(short.get(..length).filter(|name| !name.is_empty())?));
    short.to_str().is_some_and(str::is_ascii).then_some(short)
}

/// Where compilers for Windows can keep temporary files. They ask Windows for the full name of the folder, and cannot
/// open it when it has Vietnamese letters.
#[cfg(windows)]
fn temporary_folder(folder: &Path) -> Option<PathBuf> {
    if folder.to_str().is_some_and(str::is_ascii) {
        return Some(folder.to_owned());
    }
    short_name(folder).or_else(shared_folder)
}

/// A folder outside the person's own, for disks where short names are turned off.
#[cfg(windows)]
fn shared_folder() -> Option<PathBuf> {
    let shared = PathBuf::from(env::var_os("ProgramData")?).join("FMath Code");
    fs::create_dir_all(&shared).ok()?;
    shared.to_str().is_some_and(str::is_ascii).then_some(shared)
}

/// Compiles the source, or takes the result of last time when nothing has changed. `builds` holds one folder for each,
/// and lies next to the folders that the programs run in.
pub fn build(
    language: &str,
    source: &str,
    options: &str,
    tools: &Tools,
    builds: &Path,
    stop: &AtomicBool,
) -> Result<Program, BuildError> {
    let (kind, standard) = for_language(language).ok_or(BuildError::Language)?;
    let tool = match (kind, tools.get(&kind)) {
        (_, Some(tool)) => tool,
        // The same language, only slower
        (Kind::Pypy, None) => tools.get(&Kind::Python).ok_or(BuildError::Missing { kind })?,
        _ => return Err(BuildError::Missing { kind }),
    };

    let mut hasher = DefaultHasher::new();
    (language, source, options, &tool.path, &tool.version, env!("CARGO_PKG_VERSION")).hash(&mut hasher);
    let folder = builds.join(format!("{:016x}", hasher.finish()));
    let finished = folder.join("ok");
    let output = folder.join(format!("bai{}", env::consts::EXE_SUFFIX));

    // Every name given to the compiler is plain and relative to `folder`: compilers for Windows cannot open a path with
    // Vietnamese letters, and the folder of the person often has some.
    let class = java_class(source);
    let (file, arguments): (String, Vec<String>) = match kind {
        Kind::Cpp | Kind::C => {
            let file = if kind == Kind::Cpp { "bai.cpp" } else { "bai.c" };
            let mut arguments = vec![file.to_owned(), format!("-std={}", standard_for(&tool.version, standard))];
            arguments.extend(options.split_whitespace().map(str::to_owned));
            arguments.extend([defined_for(language), "-o"].map(str::to_owned));
            arguments.push(format!("bai{}", env::consts::EXE_SUFFIX));
            if cfg!(windows) {
                // One file that runs anywhere, with room for deep recursion
                arguments.extend(["-static", "-Wl,--stack,268435456"].map(str::to_owned));
            }
            if cfg!(target_os = "macos") {
                arguments.push("-Wl,-stack_size,0x10000000".to_owned());
                if kind == Kind::Cpp {
                    // Looked at last, for compilers that have no bits/stdc++.h
                    arguments.extend(["-idirafter", "more"].map(str::to_owned));
                }
                if cfg!(target_arch = "aarch64") {
                    // Apple's processors go on after a division by zero, with a zero. The judge does not.
                    let trap = match tool.version.contains("clang") {
                        true => "-fsanitize-trap=integer-divide-by-zero",
                        false => "-fsanitize-undefined-trap-on-error",
                    };
                    arguments.extend(["-fsanitize=integer-divide-by-zero", trap].map(str::to_owned));
                }
            }
            arguments.push("-lm".to_owned());
            (file.to_owned(), arguments)
        }
        Kind::Pascal => ("bai.pas".to_owned(), ["-O2", "-dONLINE_JUDGE", "bai.pas"].map(str::to_owned).into()),
        Kind::Java => {
            let file = format!("{class}.java");
            (file.clone(), vec!["-encoding".to_owned(), "UTF-8".to_owned(), file])
        }
        Kind::Go => {
            let output = format!("bai{}", env::consts::EXE_SUFFIX);
            ("bai.go".to_owned(), vec!["build".to_owned(), "-o".to_owned(), output, "bai.go".to_owned()])
        }
        Kind::Rust => {
            let output = format!("bai{}", env::consts::EXE_SUFFIX);
            let arguments = ["-O", "--edition=2021", "bai.rs", "-o"].map(str::to_owned);
            ("bai.rs".to_owned(), arguments.into_iter().chain([output]).collect())
        }
        Kind::Python | Kind::Pypy => ("bai.py".to_owned(), Vec::new()),
    };

    let program = match kind {
        Kind::Python | Kind::Pypy => Program {
            path: tool.path.clone(),
            arguments: vec![folder.join(&file).into()],
            tool: tool.path.clone(),
            java: false,
        },
        Kind::Java => {
            let java = tool.path.with_file_name(format!("java{}", env::consts::EXE_SUFFIX));
            // Programs run in a folder beside `builds`. This way Java needs no path with Vietnamese letters either.
            let classes: PathBuf =
                [Some("..".as_ref()), builds.file_name(), folder.file_name()].iter().flatten().collect();
            let arguments = ["-Xss128m".into(), "-cp".into(), classes.into(), class.into()];
            Program { path: java, arguments: arguments.into(), tool: tool.path.clone(), java: true }
        }
        _ => Program { path: output, arguments: Vec::new(), tool: tool.path.clone(), java: false },
    };
    if finished.is_file() {
        // Used again: not to be forgotten soon
        let _ = fs::write(&finished, b"");
        return Ok(program);
    }

    let _ = fs::remove_dir_all(&folder);
    fs::create_dir_all(&folder)?;
    fs::write(folder.join(&file), source)?;
    if cfg!(target_os = "macos") && kind == Kind::Cpp {
        fs::create_dir_all(folder.join("more/bits"))?;
        fs::write(folder.join("more/bits/stdc++.h"), include_str!("stdcpp.h"))?;
    }
    if !arguments.is_empty() {
        let mut command = Command::new(&tool.path);
        command.args(&arguments).current_dir(&folder);
        #[cfg(windows)]
        if let Some(temporary) = temporary_folder(&folder) {
            command.env("TMP", &temporary).env("TEMP", &temporary);
        }
        // Messages in English and without colours, for people to look up
        command.env("LC_ALL", "C.UTF-8").env("LANGUAGE", "en").env("GCC_COLORS", "");
        with_own_folder(&mut command, &tool.path);
        let limits = Limits {
            cpu: Duration::from_secs(60),
            wall: Duration::from_secs(90),
            memory: megabytes(4096),
            output: 256 * 1024,
        };
        let outcome = run(command, Arc::from([]), &limits, stop)?;
        match outcome.end {
            End::Finished => {}
            End::Stopped => return Err(BuildError::Stopped),
            End::Time | End::Memory => return Err(BuildError::Slow),
            End::Crashed | End::Output => {
                // Pascal and Go explain themselves on the normal output
                let text = [outcome.stderr, outcome.stdout].concat();
                let message = String::from_utf8_lossy(&text).trim().to_owned();
                return Err(BuildError::Source { message });
            }
        }
    }
    fs::write(&finished, b"")?;
    forget_old_builds(builds);
    Ok(program)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn old_compilers_get_the_draft_names() {
        assert_eq!(standard_for("g++ (x86_64-posix-seh-rev0) 8.1.0", "c++17"), "c++17");
        assert_eq!(standard_for("g++ (tdm64-1) 5.1.0", "c++17"), "c++1z");
        assert_eq!(standard_for("g++.exe (Rev3, Built by MSYS2 project) 9.3.0", "c++20"), "c++2a");
        assert_eq!(standard_for("g++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0", "c++20"), "c++20");
        assert_eq!(standard_for("no version at all", "c++20"), "c++20");
    }

    #[test]
    fn the_highest_number_comes_first() {
        let folder = env::temp_dir().join(format!("fmath-numbered-{}", std::process::id()));
        fs::create_dir_all(&folder).expect("creates");
        for name in ["g++-9", "g++-15", "g++-14", "g++", "g++-mp", "gcc-16"] {
            fs::write(folder.join(name), "").expect("writes");
        }
        let expected = ["g++-15", "g++-14", "g++-9"].map(|name| folder.join(name));
        assert_eq!(numbered("g++", &[folder.join("none"), folder.clone()]), expected);
        fs::remove_dir_all(folder).expect("removes");
    }

    #[test]
    fn a_folder_or_a_path_in_quotes_will_do() {
        let folder = env::temp_dir().join(format!("fmath-meant-{}", std::process::id()));
        fs::create_dir_all(&folder).expect("creates");
        let compiler = folder.join(format!("clang++{}", env::consts::EXE_SUFFIX));
        assert_eq!(meant(Kind::Cpp, folder.to_str().unwrap()), None);
        fs::write(&compiler, "").expect("writes");
        assert_eq!(meant(Kind::Cpp, &format!(" \"{}\" ", folder.display())), Some(compiler.clone()));
        assert_eq!(meant(Kind::Cpp, compiler.to_str().unwrap()), Some(compiler));
        assert_eq!(meant(Kind::Cpp, "g++"), None);
        assert_eq!(meant(Kind::Cpp, ""), None);
        fs::remove_dir_all(folder).expect("removes");
    }

    #[cfg(windows)]
    #[test]
    fn compilers_get_a_folder_they_can_open() {
        let folder = env::temp_dir().join(format!("fmath Nguyễn Văn Ử {}", std::process::id()));
        fs::create_dir_all(&folder).expect("creates");
        for found in [temporary_folder(&folder), shared_folder()] {
            let found = found.expect("finds a folder");
            assert!(found.to_str().is_some_and(str::is_ascii), "{}", found.display());
            let file = found.join(format!("{}.txt", std::process::id()));
            fs::write(&file, "x").expect("writes");
            fs::remove_file(file).expect("removes");
        }
        let _ = fs::remove_dir_all(folder);
    }

    #[test]
    fn java_files_are_named_after_their_class() {
        assert_eq!(java_class("import java.util.*;\npublic class TongHai {\n"), "TongHai");
        assert_eq!(java_class("class A{} public final class Bai2 {"), "Bai2");
        assert_eq!(java_class("class Main{"), "Main");
        assert_eq!(java_class("int x;"), "Main");
    }
}
