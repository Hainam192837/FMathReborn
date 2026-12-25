//! Trying a solution on this computer: on the examples, and against a slow but correct one on random tests.

use std::{
    fs,
    path::{Path, PathBuf},
    sync::{
        Arc,
        atomic::{AtomicBool, AtomicU64, Ordering},
    },
    time::{Duration, Instant},
};

use serde::{Deserialize, Serialize};

use crate::{
    compare::{Difference, first_difference, same},
    run::{Cause, End, Limits, Outcome, run},
    tools::{BuildError, Kind, Program, Tools, build, check},
};

/// How a problem is read and answered: the keyboard and the screen, or two files.
#[derive(Clone, Default, Deserialize)]
pub struct Files {
    pub input: Option<String>,
    pub output: Option<String>,
}

#[derive(Clone, Deserialize)]
pub struct Code {
    pub language: String,
    pub source: String,
    /// Options for the compiler.
    #[serde(default)]
    pub options: String,
}

#[derive(Clone, Copy, Deserialize)]
pub struct Bounds {
    /// Seconds.
    pub time: f64,
    /// Kilobytes, as the judge has it.
    pub memory: u64,
}

impl Bounds {
    /// A slow program may go on for a while past the limit: "correct, but takes 1.8 s" says more than "too slow".
    fn limits(self) -> Limits {
        let time = self.time.clamp(0.1, 60.0);
        Limits {
            cpu: Duration::from_secs_f64(time * 2.0 + 0.5),
            wall: Duration::from_secs_f64(time * 3.0 + 3.0),
            memory: self.memory.clamp(16 << 10, 8 << 20) << 10,
            output: 16 << 20,
        }
    }
}

#[derive(Deserialize)]
pub struct Test {
    pub input: String,
    pub expected: Option<String>,
}

#[derive(Serialize)]
pub struct Report {
    pub end: End,
    pub cause: Option<Cause>,
    pub code: i32,
    /// Seconds.
    pub time: f64,
    /// Kilobytes.
    pub memory: u64,
    pub output: String,
    /// The output was longer than what is shown.
    pub cut: bool,
    pub errors: String,
    /// None when there is nothing to compare with, or the program did not finish.
    pub correct: Option<bool>,
    pub difference: Option<Difference>,
    /// The output file that the problem asks for was not written.
    pub no_file: bool,
}

#[derive(Serialize)]
#[serde(tag = "step", rename_all = "snake_case")]
pub enum Step {
    Building { part: &'static str },
    Running { index: usize },
    Result { index: usize, report: Box<Report> },
}

#[derive(Serialize)]
#[serde(tag = "step", rename_all = "snake_case")]
pub enum DuelStep {
    Building { part: &'static str },
    Progress { rounds: u64, seconds: f64 },
}

/// How a duel of two solutions ended.
#[derive(Serialize)]
#[serde(tag = "result", rename_all = "snake_case")]
pub enum Duel {
    /// The same answers every time.
    Equal {
        rounds: u64,
    },
    Stopped {
        rounds: u64,
    },
    /// The answers differ on this input.
    Differ {
        round: u64,
        input: String,
        expected: String,
        report: Box<Report>,
    },
    /// One of the two helpers failed, so there is nothing to compare with.
    Helper {
        part: &'static str,
        round: u64,
        input: String,
        report: Box<Report>,
    },
}

#[derive(Debug, Serialize)]
pub struct BuildFailure {
    pub part: &'static str,
    #[serde(flatten)]
    pub error: BuildError,
}

const SHOWN_OUTPUT: usize = 256 * 1024;

fn show(bytes: &[u8]) -> (String, bool) {
    let cut = bytes.len() > SHOWN_OUTPUT;
    (String::from_utf8_lossy(&bytes[..bytes.len().min(SHOWN_OUTPUT)]).into_owned(), cut)
}

static NEXT_FOLDER: AtomicU64 = AtomicU64::new(0);

/// An empty folder for one run, removed afterwards.
struct Workplace(PathBuf);

impl Workplace {
    fn new(work: &Path) -> std::io::Result<Self> {
        let number = NEXT_FOLDER.fetch_add(1, Ordering::Relaxed);
        let folder = work.join(format!("run-{}-{number}", std::process::id()));
        let _ = fs::remove_dir_all(&folder);
        fs::create_dir_all(&folder)?;
        Ok(Self(folder))
    }
}

impl Drop for Workplace {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

/// A plain file name, not a path that leads elsewhere.
fn plain_name(name: &Option<String>) -> Option<&str> {
    name.as_deref().filter(|name| {
        !name.is_empty() && !name.starts_with('.') && !name.contains(['/', '\\', ':', '\0']) && name.len() < 100
    })
}

fn says(output: &[u8], words: &str) -> bool {
    output.windows(words.len()).any(|part| part == words.as_bytes())
}

struct Ran {
    outcome: Outcome,
    answer: Vec<u8>,
    no_file: bool,
}

fn run_once(
    program: &Program,
    argument: Option<&str>,
    input: &[u8],
    files: &Files,
    limits: &Limits,
    work: &Path,
    stop: &AtomicBool,
) -> Result<Ran, String> {
    let failed = |error: std::io::Error| error.to_string();
    let place = Workplace::new(work).map_err(failed)?;
    if let Some(name) = plain_name(&files.input) {
        fs::write(place.0.join(name), input).map_err(failed)?;
    }
    let (mut command, memory) = program.command(&place.0, limits.memory);
    command.args(argument);
    let mut outcome = run(command, Arc::from(input), &Limits { memory, ..*limits }, stop).map_err(failed)?;
    if program.java && outcome.end == End::Crashed && says(&outcome.stderr, "java.lang.OutOfMemoryError") {
        outcome.end = End::Memory;
    }
    let (answer, no_file) = match plain_name(&files.output) {
        Some(name) => match fs::read(place.0.join(name)) {
            Ok(written) => (written, false),
            Err(_) => (std::mem::take(&mut outcome.stdout), true),
        },
        None => (std::mem::take(&mut outcome.stdout), false),
    };
    Ok(Ran { outcome, answer, no_file })
}

fn report(ran: &Ran, expected: Option<&[u8]>, bounds: Bounds) -> Report {
    let Outcome { end, cause, code, cpu, memory, stderr, .. } = &ran.outcome;
    let time = cpu.as_secs_f64();
    let end = if *end == End::Finished && time > bounds.time { End::Time } else { *end };
    let compared =
        expected.filter(|_| matches!(end, End::Finished) || (end == End::Time && ran.outcome.end == End::Finished));
    let correct = compared.map(|expected| same(expected, &ran.answer) && !ran.no_file);
    let (output, cut) = show(&ran.answer);
    Report {
        end,
        cause: *cause,
        code: *code,
        time,
        memory: memory >> 10,
        output,
        cut,
        errors: show(stderr).0,
        correct,
        difference: compared
            .filter(|_| correct == Some(false))
            .and_then(|expected| first_difference(expected, &ran.answer)),
        no_file: ran.no_file,
    }
}

fn prepare(
    part: &'static str,
    code: &Code,
    tools: &Tools,
    work: &Path,
    stop: &AtomicBool,
) -> Result<Program, BuildFailure> {
    build(&code.language, &code.source, &code.options, tools, &work.join("build"), stop)
        .map_err(|error| BuildFailure { part, error })
}

fn system_failure(message: String) -> BuildFailure {
    BuildFailure { part: "solution", error: BuildError::System { message } }
}

/// Runs the solution on every test, telling about each as soon as it is done.
#[allow(clippy::too_many_arguments)]
pub fn try_tests(
    code: &Code,
    tests: &[Test],
    files: &Files,
    bounds: Bounds,
    tools: &Tools,
    work: &Path,
    stop: &AtomicBool,
    tell: &dyn Fn(Step),
) -> Result<(), BuildFailure> {
    tell(Step::Building { part: "solution" });
    let program = prepare("solution", code, tools, work, stop)?;
    let limits = bounds.limits();
    for (index, test) in tests.iter().enumerate() {
        if stop.load(Ordering::Relaxed) {
            break;
        }
        tell(Step::Running { index });
        let ran =
            run_once(&program, None, test.input.as_bytes(), files, &limits, work, stop).map_err(system_failure)?;
        let expected = test.expected.as_deref().map(str::as_bytes);
        tell(Step::Result { index, report: Box::new(report(&ran, expected, bounds)) });
    }
    Ok(())
}

/// What a compiler can do, found out by using it.
#[derive(Debug, Default, Serialize)]
pub struct Examined {
    /// Where it is, when the person named only the folder.
    pub path: Option<PathBuf>,
    /// None when this is not the compiler it should be.
    pub version: Option<String>,
    pub works: bool,
    /// Which C++ it knows. Empty for the other languages.
    pub standards: Vec<Standard>,
    /// What it complained about, when nothing works.
    pub message: String,
}

#[derive(Debug, Serialize)]
pub struct Standard {
    pub name: &'static str,
    pub works: bool,
}

/// A name for people, a language of the judge, and a program that prints 42 with something new in that language.
type Trial = (&'static str, &'static str, &'static str);

const CPP_TRIALS: [Trial; 5] = [
    (
        "C++11",
        "CPP11",
        "#include <iostream>\n#include <vector>\nint main() { std::vector<int> a{40, 2}; int s = 0; \
         for (auto x : a) s += x; std::cout << s; }",
    ),
    (
        "C++14",
        "CPP14",
        "#include <iostream>\nint main() { auto add = [](auto a, auto b) { return a + b; }; std::cout << add(40, 2); }",
    ),
    (
        "C++17",
        "CPP17",
        "#include <iostream>\n#include <optional>\n#include <utility>\n\
         int main() { auto [a, b] = std::pair(40, std::optional(2)); std::cout << a + *b; }",
    ),
    (
        "C++20",
        "CPP20",
        "#include <bit>\n#include <iostream>\n\
         template <typename T> concept Small = sizeof(T) < 5;\n\
         template <Small T> int size(T value) { return std::popcount(value); }\n\
         int main() { std::cout << 40 + size(3u); }",
    ),
    (
        "C++ Themis",
        "CPPTHEMIS",
        "#include <iostream>\n#include <memory>\n#if defined(THEMIS) && !defined(ONLINE_JUDGE)\n\
         int main() { auto p = std::make_unique<int>(42); std::cout << *p; }\n#endif",
    ),
];

fn trials(kind: Kind) -> &'static [Trial] {
    match kind {
        Kind::Cpp => &CPP_TRIALS,
        Kind::C => &[("C", "C11", "#include <stdio.h>\nint main(void) { printf(\"42\"); return 0; }")],
        Kind::Python => &[("Python", "PY3", "print(f'{40 + 2}')")],
        Kind::Pypy => &[("PyPy", "PYPY3", "print(f'{40 + 2}')")],
        Kind::Pascal => &[("Pascal", "PAS", "begin write(42); end.")],
        Kind::Java => {
            &[("Java", "JAVA8", "class Main { public static void main(String[] a) { System.out.print(42); } }")]
        }
        Kind::Go => &[("Go", "GO", "package main\nimport \"fmt\"\nfunc main() { fmt.Print(42) }")],
        Kind::Rust => &[("Rust", "RUST", "fn main() { print!(\"42\"); }")],
    }
}

/// Builds and runs small programs with this compiler.
pub fn examine(kind: Kind, path: &Path, work: &Path) -> Examined {
    let path = Some(path.to_owned());
    let Some(tool) = path.as_deref().and_then(|path| check(kind, path, true)) else {
        return Examined { path, ..Default::default() };
    };
    let version = Some(tool.version.clone());
    let tools = Tools::from([(kind, tool)]);
    let limits = Bounds { time: 5.0, memory: 512 << 10 }.limits();
    // A folder of its own, or this would push the builds of the person out
    let builds = work.join("check");
    let attempt = |&(_, language, source): &Trial| -> Result<(), String> {
        let stop = AtomicBool::new(false);
        let program = build(language, source, "", &tools, &builds, &stop).map_err(|error| match error {
            BuildError::Source { message } | BuildError::System { message } => message,
            other => format!("{other:?}"),
        })?;
        let ran = run_once(&program, None, b"", &Files::default(), &limits, work, &stop)?;
        if ran.answer.trim_ascii() == b"42" { Ok(()) } else { Err(show(&ran.outcome.stderr).0) }
    };
    let results: Vec<_> = std::thread::scope(|scope| {
        let running: Vec<_> = trials(kind).iter().map(|trial| scope.spawn(|| attempt(trial))).collect();
        running.into_iter().map(|one| one.join().unwrap_or_else(|_| Err(String::new()))).collect()
    });
    let works = results.iter().any(Result::is_ok);
    Examined {
        path,
        version,
        works,
        message: if works {
            String::new()
        } else {
            results.iter().find_map(|one| one.clone().err()).unwrap_or_default()
        },
        standards: match kind {
            Kind::Cpp => {
                let names = trials(kind).iter().zip(&results);
                names.map(|(trial, result)| Standard { name: trial.0, works: result.is_ok() }).collect()
            }
            _ => Vec::new(),
        },
    }
}

#[derive(Deserialize)]
pub struct Fighters {
    pub solution: Code,
    /// Slow but certainly correct.
    pub brute: Code,
    /// Prints a random test. Gets the number of the round as its first argument and on its input.
    pub generator: Code,
}

/// Compares two solutions on random tests until they differ.
#[allow(clippy::too_many_arguments)]
pub fn duel(
    fighters: &Fighters,
    rounds: u64,
    files: &Files,
    bounds: Bounds,
    tools: &Tools,
    work: &Path,
    stop: &AtomicBool,
    tell: &dyn Fn(DuelStep),
) -> Result<Duel, BuildFailure> {
    let mut programs = Vec::new();
    for (part, code) in
        [("solution", &fighters.solution), ("brute", &fighters.brute), ("generator", &fighters.generator)]
    {
        tell(DuelStep::Building { part });
        programs.push(prepare(part, code, tools, work, stop)?);
    }
    let [solution, brute, generator] = programs.try_into().expect("three programs");

    let limits = bounds.limits();
    // The helpers do not have to be quick
    let patient = Bounds { time: bounds.time.max(5.0), memory: bounds.memory.max(512 << 10) };
    let started = Instant::now();
    let mut told = Instant::now();
    for round in 1..=rounds {
        let seed = round.to_string();
        let no_files = Files::default();
        let one = |program: &Program, argument: Option<&str>, input: &[u8], files: &Files, limits: &Limits| {
            run_once(program, argument, input, files, limits, work, stop).map_err(system_failure)
        };
        let made = one(&generator, Some(&seed), format!("{seed}\n").as_bytes(), &no_files, &patient.limits())?;
        let finished = |ran: &Ran| ran.outcome.end == End::Finished;
        if stop.load(Ordering::Relaxed) {
            return Ok(Duel::Stopped { rounds: round - 1 });
        }
        let helper_failed = |part, ran: &Ran, input: &[u8]| Duel::Helper {
            part,
            round,
            input: show(input).0,
            report: Box::new(report(ran, None, patient)),
        };
        if !finished(&made) || made.answer.is_empty() {
            return Ok(helper_failed("generator", &made, &[]));
        }
        let input = &made.answer;
        let wanted = one(&brute, None, input, files, &patient.limits())?;
        if stop.load(Ordering::Relaxed) {
            return Ok(Duel::Stopped { rounds: round - 1 });
        }
        if !finished(&wanted) {
            return Ok(helper_failed("brute", &wanted, input));
        }
        let got = one(&solution, None, input, files, &limits)?;
        if stop.load(Ordering::Relaxed) {
            return Ok(Duel::Stopped { rounds: round - 1 });
        }
        let verdict = report(&got, Some(&wanted.answer), bounds);
        if verdict.end != End::Finished || verdict.correct != Some(true) {
            let (input, expected) = (show(input).0, show(&wanted.answer).0);
            return Ok(Duel::Differ { round, input, expected, report: Box::new(verdict) });
        }
        if told.elapsed() > Duration::from_millis(120) {
            told = Instant::now();
            tell(DuelStep::Progress { rounds: round, seconds: started.elapsed().as_secs_f64() });
        }
    }
    Ok(Duel::Equal { rounds })
}

/// Builds and folders of runs that a crash left behind.
pub fn clean(work: &Path) {
    for entry in fs::read_dir(work).into_iter().flatten().flatten() {
        if entry.file_name().to_string_lossy().starts_with("run-") {
            let _ = fs::remove_dir_all(entry.path());
        }
    }
}

#[cfg(test)]
mod tests {
    use std::sync::Mutex;

    use super::*;
    use crate::tools::{Kind, find_all};

    struct Place {
        work: PathBuf,
        tools: Tools,
    }

    /// A folder with Vietnamese letters and a space, because the names of people have them.
    fn place(name: &str) -> Place {
        let work = std::env::temp_dir().join(format!("fmath thử {name} {}", std::process::id()));
        let _ = fs::remove_dir_all(&work);
        fs::create_dir_all(&work).unwrap();
        // To try another compiler than the one that is found
        let chosen = std::env::var_os("FMATH_TEST_CPP").map(|path| (Kind::Cpp, path.into()));
        Place { work, tools: find_all(&chosen.into_iter().collect()) }
    }

    impl Drop for Place {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.work);
        }
    }

    fn code(language: &str, source: &str) -> Code {
        Code { language: language.into(), source: source.into(), options: "-O2".into() }
    }

    const BOUNDS: Bounds = Bounds { time: 1.0, memory: 256 << 10 };

    impl Place {
        fn try_with(
            &self,
            code: &Code,
            tests: &[(&str, Option<&str>)],
            files: Files,
        ) -> Result<Vec<Report>, BuildFailure> {
            let tests: Vec<Test> = tests
                .iter()
                .map(|(input, expected)| Test { input: (*input).into(), expected: expected.map(str::to_owned) })
                .collect();
            let reports = Mutex::new(Vec::new());
            let stop = AtomicBool::new(false);
            try_tests(code, &tests, &files, BOUNDS, &self.tools, &self.work, &stop, &|step| {
                if let Step::Result { report, .. } = step {
                    reports.lock().unwrap().push(*report);
                }
            })?;
            Ok(reports.into_inner().unwrap())
        }

        fn try_one(&self, source: &str) -> Report {
            self.try_with(&code("CPP17", source), &[("", None)], Files::default()).expect("compiles").remove(0)
        }
    }

    #[test]
    fn cpp_on_examples() {
        let place = place("cpp");
        let sum = code(
            "CPP17",
            "#include <bits/stdc++.h>\nint main() { long long a, b; std::cin >> a >> b; std::cout << a + b << '\\n'; }",
        );
        let reports =
            place.try_with(&sum, &[("1 2\n", Some("3\n")), ("5 5", Some("11")), ("7 8", None)], Files::default());
        let reports = reports.expect("compiles");
        assert_eq!(reports.iter().map(|report| report.correct).collect::<Vec<_>>(), [Some(true), Some(false), None]);
        assert_eq!(reports[2].output.trim(), "15");
        assert_eq!(reports[1].difference.as_ref().unwrap().expected.as_deref(), Some("11"));
        assert!(reports[0].time < 0.5, "{}", reports[0].time);

        let broken = place.try_with(&code("CPP17", "int main() { return x; }"), &[("", None)], Files::default());
        match broken.err().expect("does not compile").error {
            BuildError::Source { message } => {
                assert!(message.contains("bai.cpp:1") && message.contains('x'), "{message}")
            }
            other => panic!("{other:?}"),
        }
        assert!(matches!(
            place.try_with(&code("SED", ""), &[], Files::default()).err().unwrap().error,
            BuildError::Language
        ));
    }

    #[test]
    fn cpp_themis_is_compiled_as_on_the_judge() {
        let place = place("themis");
        let source = "#include <iostream>\nint main() {\n    std::cout << __cplusplus;\n#ifdef THEMIS\n    std::cout << \" THEMIS\";\n#endif\n#ifdef ONLINE_JUDGE\n    std::cout << \" ONLINE_JUDGE\";\n#endif\n}\n";
        for (language, says) in [("CPPTHEMIS", "201402 THEMIS"), ("CPP14", "201402 ONLINE_JUDGE")] {
            let reports = place.try_with(&code(language, source), &[("", Some(says))], Files::default());
            let report = reports.expect("compiles").remove(0);
            assert_eq!((report.output.as_str(), report.correct), (says, Some(true)), "{language}");
        }
        // The judge gives it as much room for recursion as the other versions of C++
        let deep = "#include <cstdio>\nint f(int n) { volatile char a[80]; a[n % 80] = 1; return n ? f(n - 1) + a[n % 80] : 0; }\nint main() { printf(\"%d\", f(1000000)); }";
        let report = place.try_with(&code("CPPTHEMIS", deep), &[("", Some("1000000"))], Files::default());
        assert_eq!(report.expect("compiles").remove(0).correct, Some(true));
    }

    #[test]
    fn compilers_are_tried_for_real() {
        let place = place("kiểm tra");
        for (kind, tool) in &place.tools {
            let examined = examine(*kind, &tool.path, &place.work);
            assert!(examined.works && examined.version.is_some(), "{kind:?}: {examined:?}");
            assert_eq!(examined.standards.len(), if *kind == Kind::Cpp { 5 } else { 0 });
        }
        let cpp = &place.tools[&Kind::Cpp].path;
        let standards = examine(Kind::Cpp, cpp, &place.work).standards;
        assert!(standards.iter().filter(|one| one.name != "C++20").all(|one| one.works), "{standards:?}");
        // Something that runs, but is no Python
        let other = examine(Kind::Python, cpp, &place.work);
        assert!(!other.works && other.version.is_none(), "{other:?}");
        assert!(!examine(Kind::Cpp, Path::new("/không/có"), &place.work).works);
    }

    #[test]
    fn limits_and_crashes() {
        let place = place("giới hạn");
        let loops = place.try_one("int main() { volatile long long x = 0; for (;;) x = x + 1; }");
        assert_eq!(loops.end, End::Time);
        assert!(loops.time > 2.2 && loops.time < 4.5, "{}", loops.time);
        let slow = place.try_one("#include <ctime>\nint main() { while (clock() < 1.5 * CLOCKS_PER_SEC); }");
        assert_eq!(slow.end, End::Time);
        assert!(slow.time > 1.2 && slow.time < 2.5, "{}", slow.time);

        let hungry =
            "#include <vector>\nint main() { std::vector<std::vector<int>> v; for (;;) v.emplace_back(1 << 20, 7); }";
        assert_eq!(place.try_one(hungry).end, End::Memory);
        let holds = "#include <vector>\n#include <cstdio>\nint main() { std::vector<int> v(25 << 20, 7); printf(\"%d\", v[12345]); }";
        let holds = place.try_one(holds);
        assert_eq!((holds.end, holds.output.as_str()), (End::Finished, "7"));
        assert!((95 << 10..130 << 10).contains(&holds.memory), "{}", holds.memory);

        assert_eq!(
            place.try_one("#include <cstdio>\nint main() { for (;;) puts(\"FMath FMath FMath FMath\"); }").end,
            End::Output
        );
        assert_eq!(
            place.try_one("int main() { volatile int* volatile p = nullptr; *p = 1; }").cause,
            Some(Cause::BadAddress)
        );
        assert_eq!(place.try_one("int main() { volatile int x = 0; return 5 / x; }").cause, Some(Cause::Arithmetic));
        let known = "#include <bits/stdc++.h>\nusing namespace std;\nint main() { cout << __gcd(12, 18) << __lg(40) << __builtin_popcount(7); }";
        assert_eq!(place.try_one(known).output, "653");
        assert_eq!(place.try_one("#include <cstdlib>\nint main() { abort(); }").cause, Some(Cause::Aborted));
        let exits = place.try_one("int main() { return 7; }");
        assert_eq!((exits.cause, exits.code), (Some(Cause::ExitCode), 7));
        let deep = "#include <cstdio>\nint f(int n) { volatile char a[80]; a[n % 80] = 1; return n ? f(n - 1) + a[n % 80] : 0; }\nint main() { printf(\"%d\", f(1000000)); }";
        assert_eq!((place.try_one(deep).end, place.try_one(deep).output.as_str()), (End::Finished, "1000000"));
    }

    #[test]
    fn a_program_that_waits_is_ended() {
        let place = place("chờ");
        let started = Instant::now();
        let source = if cfg!(windows) {
            "#include <windows.h>\nint main() { Sleep(60000); }"
        } else {
            "#include <unistd.h>\nint main() { if (fork() == 0) sleep(50); sleep(60); }"
        };
        assert_eq!(place.try_one(source).end, End::Time);
        assert!(started.elapsed() < Duration::from_secs(20));
    }

    #[test]
    fn python_and_files() {
        let place = place("tệp");
        assert!(place.tools.contains_key(&Kind::Python), "Python 3 is needed for the tests");
        let files = Files { input: Some("tong.inp".into()), output: Some("tong.out".into()) };
        let reads =
            code("PY3", "a, b = map(int, open('tong.inp').read().split())\nopen('tong.out', 'w').write(str(a + b))");
        let report = place.try_with(&reads, &[("3 4", Some("7"))], files.clone()).unwrap().remove(0);
        assert_eq!((report.correct, report.no_file), (Some(true), false), "{}", report.errors);
        let prints = place.try_with(&code("PYPY3", "print('Đúng rồi')"), &[("", Some("Đúng rồi"))], files);
        let report = prints.unwrap().remove(0);
        assert_eq!((report.output.trim(), report.correct, report.no_file), ("Đúng rồi", Some(false), true));
        let fails = place.try_with(&code("PY3", "print(1 // 0)"), &[("", None)], Files::default()).unwrap().remove(0);
        assert_eq!((fails.end, fails.cause), (End::Crashed, Some(Cause::ExitCode)));
        assert!(fails.errors.contains("ZeroDivisionError"), "{}", fails.errors);
    }

    #[test]
    fn java_and_pascal() {
        let place = place("ngôn ngữ khác");
        let java = "import java.util.*;\npublic class TongHai {\n    public static void main(String[] a) {\n        Scanner in = new Scanner(System.in);\n        System.out.println(in.nextInt() + in.nextInt());\n    }\n}\n";
        let pascal = "var a, b: longint;\nbegin\n  read(a, b);\n  writeln(a + b);\nend.\n";
        for (kind, language, source) in [(Kind::Java, "JAVA", java), (Kind::Pascal, "PAS", pascal)] {
            if !place.tools.contains_key(&kind) {
                // The computers of GitHub have Java, so there the test may not pass by doing nothing
                assert!(kind != Kind::Java || std::env::var_os("CI").is_none(), "Java is missing");
                continue;
            }
            let reports = place.try_with(&code(language, source), &[("3 4", Some("7"))], Files::default());
            let report = reports.expect("compiles").remove(0);
            assert_eq!((report.end, report.correct), (End::Finished, Some(true)), "{}", report.errors);
        }
        if place.tools.contains_key(&Kind::Java) {
            let hungry = "import java.util.*;\nclass Doi {\n    public static void main(String[] a) {\n        List<int[]> all = new ArrayList<>();\n        for (;;) all.add(new int[1 << 20]);\n    }\n}\n";
            let report = place.try_with(&code("JAVA", hungry), &[("", None)], Files::default());
            assert_eq!(report.expect("compiles").remove(0).end, End::Memory);
        }
    }

    #[test]
    fn duels() {
        let place = place("đối chiếu");
        let generator = "#include <bits/stdc++.h>\nint main(int, char** v) { std::mt19937 r(atoi(v[1])); std::cout << r() % 40 << ' ' << r() % 40; }";
        let sum = "#include <iostream>\nint main() { int a, b; std::cin >> a >> b; std::cout << a + b; }";
        let wrong =
            "#include <iostream>\nint main() { int a, b; std::cin >> a >> b; std::cout << (a == b ? 0 : a + b); }";
        let fight = |solution: &str, brute: Code, rounds, stop: bool| {
            let fighters = Fighters { solution: code("CPP17", solution), brute, generator: code("CPP17", generator) };
            let stop = AtomicBool::new(stop);
            duel(&fighters, rounds, &Files::default(), BOUNDS, &place.tools, &place.work, &stop, &|_| ())
        };
        let brute = || code("PY3", "print(sum(map(int, input().split())))");
        assert!(matches!(fight(sum, brute(), 15, false), Ok(Duel::Equal { rounds: 15 })));
        match fight(wrong, code("CPP17", sum), 2000, false) {
            Ok(Duel::Differ { input, expected, report, .. }) => {
                let numbers: Vec<&str> = input.split_whitespace().collect();
                assert_eq!((numbers[0], report.output.as_str()), (numbers[1], "0"));
                assert_ne!(expected, "0");
            }
            Ok(_) => panic!("the mistake was not found"),
            Err(failure) => panic!("{failure:?}"),
        }
        assert!(matches!(
            fight(sum, code("PY3", "raise SystemExit(3)"), 5, false),
            Ok(Duel::Helper { part: "brute", .. })
        ));
        assert!(matches!(
            fight(sum, code("CPP17", "int main( {"), 5, false),
            Err(BuildFailure { part: "brute", error: BuildError::Source { .. } })
        ));
        assert!(matches!(
            fight(&format!("{sum} // mới"), brute(), 5, true),
            Err(BuildFailure { error: BuildError::Stopped, .. })
        ));
    }

    #[test]
    fn file_names_stay_in_the_folder() {
        let name = |text: &str| plain_name(&Some(text.to_owned())).map(str::to_owned);
        assert_eq!(name("tong.inp").as_deref(), Some("tong.inp"));
        for bad in ["", "../a", "/etc/passwd", "a/b", "C:\\x", "..", ".hidden"] {
            assert_eq!(name(bad), None, "{bad}");
        }
    }
}
