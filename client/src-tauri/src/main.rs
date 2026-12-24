//! FMath Code: read, solve, try and submit the problems of FMath in one window.
//!
//! The page in ../ui draws everything. It asks for what a web page cannot do, through the commands in this file:
//! talking to the website (api), keeping files (store), running programs (practice, tools, run).

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod api;
mod compare;
#[cfg(feature = "driver")]
mod driver;
mod fonts;
mod practice;
mod run;
mod store;
mod system;
mod tools;
mod window;

use std::{
    collections::{BTreeMap, HashMap},
    path::PathBuf,
    sync::{
        Arc, Mutex, PoisonError,
        atomic::{AtomicBool, Ordering},
    },
};

use serde::Serialize;
use serde_json::Value;
use tauri::{AppHandle, State, WebviewWindow, ipc::Channel};

use crate::{
    api::{Api, Failure},
    fonts::Font,
    practice::{Bounds, BuildFailure, Code, Duel, DuelStep, Examined, Fighters, Files, Step, Test},
    store::{Entry, Shelf, Store},
    tools::{BuildError, Kind, Tool, Tools},
};

const SETTINGS: &str = "settings.json";
const CHOSEN_TOOLS: &str = "tools.json";

struct App {
    store: Arc<Store>,
    api: Arc<Api>,
    tools: Arc<Mutex<Option<Arc<Tools>>>>,
    jobs: Arc<Mutex<HashMap<u32, Arc<AtomicBool>>>>,
    /// Keeps a second copy of the program from opening.
    _lock: std::fs::File,
}

impl App {
    /// The compilers of this computer, searched for only once.
    fn tools(&self) -> impl FnOnce() -> Arc<Tools> + Send + 'static {
        let (cell, store) = (self.tools.clone(), self.store.clone());
        move || {
            let mut found = cell.lock().unwrap_or_else(PoisonError::into_inner);
            found
                .get_or_insert_with(|| {
                    let chosen: BTreeMap<Kind, PathBuf> = store.read(CHOSEN_TOOLS).unwrap_or_default();
                    Arc::new(tools::find_all(&chosen))
                })
                .clone()
        }
    }

    fn forget_tools(&self) {
        *self.tools.lock().unwrap_or_else(PoisonError::into_inner) = None;
    }

    /// A flag that `stop` raises.
    fn job(&self, id: u32) -> Job {
        let stop = Arc::new(AtomicBool::new(false));
        self.jobs.lock().unwrap_or_else(PoisonError::into_inner).insert(id, stop.clone());
        Job { id, stop, jobs: self.jobs.clone() }
    }
}

struct Job {
    id: u32,
    stop: Arc<AtomicBool>,
    jobs: Arc<Mutex<HashMap<u32, Arc<AtomicBool>>>>,
}

impl Drop for Job {
    fn drop(&mut self) {
        self.jobs.lock().unwrap_or_else(PoisonError::into_inner).remove(&self.id);
    }
}

/// Runs work that takes a while away from the window.
async fn aside<T: Send + 'static>(work: impl FnOnce() -> T + Send + 'static) -> Result<T, String> {
    tauri::async_runtime::spawn_blocking(work).await.map_err(|error| error.to_string())
}

fn lost(message: String) -> Failure {
    Failure { status: 0, code: "unknown".into(), detail: message, more: Default::default() }
}

// ------------------------------------------------------------------------------------------------ the website

#[derive(Serialize)]
struct Beginning {
    version: &'static str,
    system: &'static str,
    server: String,
    username: Option<String>,
    settings: Option<Value>,
}

#[tauri::command]
fn begin(app: State<'_, App>) -> Beginning {
    Beginning {
        version: env!("CARGO_PKG_VERSION"),
        system: std::env::consts::OS,
        server: app.api.server().to_owned(),
        username: app.api.username(),
        settings: app.store.read(SETTINGS),
    }
}

#[tauri::command]
async fn login(app: State<'_, App>, username: String, password: String, remember: bool) -> Result<String, Failure> {
    let api = app.api.clone();
    aside(move || api.login(&username, &password, remember)).await.map_err(lost)?
}

#[tauri::command]
async fn logout(app: State<'_, App>) -> Result<(), Failure> {
    let api = app.api.clone();
    aside(move || api.logout()).await.map_err(lost)
}

#[tauri::command]
async fn request(app: State<'_, App>, method: String, path: String, body: Option<Value>) -> Result<Value, Failure> {
    let api = app.api.clone();
    aside(move || api.request(&method, &path, body.as_ref())).await.map_err(lost)?
}

// ------------------------------------------------------------------------------------------------ files

#[tauri::command]
fn save_settings(app: State<'_, App>, settings: Value) -> Result<(), String> {
    app.store.write(SETTINGS, &settings).map_err(|error| error.to_string())
}

#[tauri::command]
fn take(app: State<'_, App>, shelf: Shelf, key: String) -> Option<String> {
    app.store.take(app.api.username().as_deref(), shelf, &key)
}

#[tauri::command]
fn put(app: State<'_, App>, shelf: Shelf, key: String, text: String) -> Result<(), String> {
    app.store.put(app.api.username().as_deref(), shelf, &key, &text).map_err(|error| error.to_string())
}

#[tauri::command]
fn remove(app: State<'_, App>, shelf: Shelf, key: String) -> Result<(), String> {
    app.store.remove(app.api.username().as_deref(), shelf, &key).map_err(|error| error.to_string())
}

#[tauri::command]
fn list(app: State<'_, App>, shelf: Shelf) -> Vec<Entry> {
    app.store.list(app.api.username().as_deref(), shelf)
}

#[tauri::command]
async fn open_source(window: WebviewWindow) -> Result<Option<system::SourceFile>, String> {
    system::open_source(&window).await
}

/// Returns false when the person changed their mind.
#[tauri::command]
async fn save_source(window: WebviewWindow, name: String, text: String) -> Result<bool, String> {
    system::save_source(&window, &name, &text).await
}

// ------------------------------------------------------------------------------------------------ running programs

#[tauri::command]
async fn find_tools(app: State<'_, App>, again: bool) -> Result<Vec<Tool>, String> {
    if again {
        app.forget_tools();
    }
    let tools = aside(app.tools()).await?;
    Ok(tools.values().cloned().collect())
}

/// Asks the person for the file of a compiler. Returns None when they changed their mind.
#[tauri::command]
async fn pick_tool(window: WebviewWindow) -> Result<Option<PathBuf>, String> {
    system::pick_program(&window).await
}

/// Tries a compiler that the person named, without using it for anything else yet.
#[tauri::command]
async fn check_tool(app: State<'_, App>, kind: Kind, path: String) -> Result<Examined, String> {
    let work = app.store.work();
    aside(move || {
        tools::meant(kind, &path).map_or_else(Examined::default, |path| practice::examine(kind, &path, &work))
    })
    .await
}

/// Uses this compiler from now on, or the one that is found when the path is empty.
#[tauri::command]
fn set_tool(app: State<'_, App>, kind: Kind, path: String) -> Result<(), String> {
    let mut chosen: BTreeMap<Kind, PathBuf> = app.store.read(CHOSEN_TOOLS).unwrap_or_default();
    match tools::meant(kind, &path) {
        Some(path) => chosen.insert(kind, path),
        None if path.is_empty() => chosen.remove(&kind),
        None => return Err("not a program".into()),
    };
    app.store.write(CHOSEN_TOOLS, &chosen).map_err(|error| error.to_string())?;
    app.forget_tools();
    Ok(())
}

#[tauri::command]
async fn list_fonts() -> Result<Vec<Font>, String> {
    aside(fonts::list).await?.map_err(|error| error.to_string())
}

fn job_lost(message: String) -> BuildFailure {
    BuildFailure { part: "solution", error: BuildError::System { message } }
}

#[tauri::command]
async fn try_tests(
    app: State<'_, App>,
    job: u32,
    code: Code,
    tests: Vec<Test>,
    files: Files,
    bounds: Bounds,
    steps: Channel<Step>,
) -> Result<(), BuildFailure> {
    let (job, tools, work) = (app.job(job), app.tools(), app.store.work());
    aside(move || {
        let tell = |step| drop(steps.send(step));
        practice::try_tests(&code, &tests, &files, bounds, &tools(), &work, &job.stop, &tell)
    })
    .await
    .map_err(job_lost)?
}

#[tauri::command]
async fn duel(
    app: State<'_, App>,
    job: u32,
    fighters: Fighters,
    rounds: u64,
    files: Files,
    bounds: Bounds,
    steps: Channel<DuelStep>,
) -> Result<Duel, BuildFailure> {
    let (job, tools, work) = (app.job(job), app.tools(), app.store.work());
    aside(move || {
        let tell = |step| drop(steps.send(step));
        practice::duel(&fighters, rounds, &files, bounds, &tools(), &work, &job.stop, &tell)
    })
    .await
    .map_err(job_lost)?
}

#[tauri::command]
fn stop(app: State<'_, App>, job: u32) {
    if let Some(stop) = app.jobs.lock().unwrap_or_else(PoisonError::into_inner).get(&job) {
        stop.store(true, Ordering::Relaxed);
    }
}

// ------------------------------------------------------------------------------------------------ the window

#[tauri::command]
fn open_link(app: State<'_, App>, address: String) -> Result<(), String> {
    system::open_link(&address, app.api.server())
}

#[tauri::command]
fn full_screen(window: WebviewWindow, on: bool) -> Result<(), String> {
    window.set_fullscreen(on).map_err(|error| error.to_string())
}

#[tauri::command]
fn dark(window: WebviewWindow, app: State<'_, App>, on: bool) {
    window::set_dark(&window, &app.store, on);
}

/// The page has saved everything.
#[tauri::command]
fn quit(window: WebviewWindow) {
    let _ = window.destroy();
}

fn open(app: &AppHandle) -> Result<(), Box<dyn std::error::Error>> {
    use tauri::Manager;

    let store = Arc::new(Store::new(app.path().app_local_data_dir()?, app.path().app_cache_dir()?)?);
    let Some(lock) = store.lock()? else {
        store.knock();
        std::process::exit(0);
    };
    let work = store.work();
    std::thread::spawn(move || practice::clean(&work));
    let api = Arc::new(Api::new(store.clone()));
    app.manage(App { store: store.clone(), api, tools: Arc::default(), jobs: Arc::default(), _lock: lock });
    window::open(app, store)?;
    Ok(())
}

fn main() {
    system::prepare();
    let builder = tauri::Builder::default();
    #[cfg(target_os = "macos")]
    let builder = builder.menu(system::menu).on_menu_event(|app, event| {
        use tauri::Manager;

        if event.id() == system::QUIT {
            app.webview_windows().values().for_each(|window| drop(window.close()));
        }
    });
    let result = builder
        .invoke_handler(tauri::generate_handler![
            begin,
            login,
            logout,
            request,
            save_settings,
            take,
            put,
            remove,
            list,
            open_source,
            save_source,
            find_tools,
            pick_tool,
            check_tool,
            set_tool,
            list_fonts,
            try_tests,
            duel,
            stop,
            open_link,
            full_screen,
            dark,
            quit,
        ])
        .setup(|app| open(app.handle()))
        .run(tauri::generate_context!());
    if let Err(error) = result {
        system::cannot_start(&error.to_string());
    }
}
