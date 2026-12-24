//! What stays on this computer: the login, the settings, the drafts and the problems read before.

use std::{
    env, fs,
    io::{self, Write},
    path::{Path, PathBuf},
    sync::atomic::{AtomicU64, Ordering},
};

use serde::{Deserialize, Serialize, de::DeserializeOwned};

const LARGEST: usize = 8 << 20;

pub struct Store {
    data: PathBuf,
    cache: PathBuf,
}

#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Shelf {
    /// Written by the person: never deleted by the program.
    Drafts,
    /// Copies of what the server sent, for reading without a network.
    Pages,
}

impl Shelf {
    fn name(self) -> &'static str {
        match self {
            Self::Drafts => "drafts",
            Self::Pages => "pages",
        }
    }
}

#[derive(Serialize)]
pub struct Entry {
    pub key: String,
    /// Seconds since 1970.
    pub saved: u64,
}

#[derive(Deserialize, Serialize)]
pub struct SavedLogin {
    pub username: String,
    pub token: String,
}

/// A file name for any text. Letters that some systems mix up or refuse are written as numbers.
fn file_name(key: &str) -> String {
    let mut name = String::from("k-");
    for byte in key.bytes() {
        match byte {
            b'a'..=b'z' | b'0'..=b'9' | b'-' | b'_' => name.push(byte as char),
            _ => name.push_str(&format!("~{byte:02x}")),
        }
    }
    name
}

fn key_of(file_name: &str) -> Option<String> {
    let mut bytes = Vec::new();
    let mut rest = file_name.strip_suffix(".json")?.strip_prefix("k-")?;
    while let Some(first) = rest.chars().next() {
        if first == '~' {
            bytes.push(u8::from_str_radix(rest.get(1..3)?, 16).ok()?);
            rest = &rest[3..];
        } else {
            bytes.push(u8::try_from(first).ok()?);
            rest = &rest[1..];
        }
    }
    String::from_utf8(bytes).ok()
}

static NEXT: AtomicU64 = AtomicU64::new(0);

/// Replaces the file in one step, so that a crash or a power cut leaves the old or the new text and never half of it.
fn write_whole(path: &Path, bytes: &[u8]) -> io::Result<()> {
    if let Some(folder) = path.parent() {
        fs::create_dir_all(folder)?;
    }
    let number = NEXT.fetch_add(1, Ordering::Relaxed);
    let temporary = path.with_extension(format!("{}-{number}.tmp", std::process::id()));
    let mut options = fs::OpenOptions::new();
    options.write(true).create(true).truncate(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut options, 0o600);
    let result = options.open(&temporary).and_then(|mut file| {
        file.write_all(bytes)?;
        file.sync_all()
    });
    result.and_then(|()| fs::rename(&temporary, path)).inspect_err(|_| {
        let _ = fs::remove_file(&temporary);
    })
}

impl Store {
    pub fn new(data: PathBuf, cache: PathBuf) -> io::Result<Self> {
        // For tests, and for running from a USB stick
        let store = match env::var_os("FMATH_CODE_DATA") {
            Some(folder) => Self { data: PathBuf::from(&folder), cache: PathBuf::from(folder).join("cache") },
            None => Self { data, cache },
        };
        for folder in [&store.data, &store.cache] {
            fs::create_dir_all(folder)?;
            #[cfg(unix)]
            fs::set_permissions(folder, std::os::unix::fs::PermissionsExt::from_mode(0o700))?;
        }
        Ok(store)
    }

    /// Where programs are built and run.
    pub fn work(&self) -> PathBuf {
        self.cache.join("work")
    }

    /// Where the window keeps its own files.
    pub fn browser(&self) -> PathBuf {
        self.cache.join("window")
    }

    /// Only one program at a time may use the drafts. The lock ends with the program.
    pub fn lock(&self) -> io::Result<Option<fs::File>> {
        let file = fs::OpenOptions::new().write(true).create(true).truncate(false).open(self.data.join("lock"))?;
        match file.try_lock() {
            Ok(()) => Ok(Some(file)),
            Err(fs::TryLockError::WouldBlock) => Ok(None),
            Err(fs::TryLockError::Error(error)) => Err(error),
        }
    }

    /// Asks the program that is already open to come to the front.
    pub fn knock(&self) {
        let _ = fs::write(self.data.join("knock"), b"");
    }

    pub fn answer_knock(&self) -> bool {
        fs::remove_file(self.data.join("knock")).is_ok()
    }

    pub fn read<T: DeserializeOwned>(&self, name: &str) -> Option<T> {
        serde_json::from_slice(&fs::read(self.data.join(name)).ok()?).ok()
    }

    pub fn write<T: Serialize>(&self, name: &str, value: &T) -> io::Result<()> {
        write_whole(&self.data.join(name), &serde_json::to_vec_pretty(value)?)
    }

    pub fn saved_login(&self) -> Option<SavedLogin> {
        serde_json::from_slice(&secret::open(&fs::read(self.data.join("login")).ok()?)?).ok()
    }

    pub fn save_login(&self, login: &SavedLogin) -> io::Result<()> {
        let sealed = secret::seal(&serde_json::to_vec(login)?).ok_or_else(io::Error::last_os_error)?;
        write_whole(&self.data.join("login"), &sealed)
    }

    pub fn forget_login(&self) {
        let _ = fs::remove_file(self.data.join("login"));
    }

    /// Everybody who logs in on this computer has their own drafts.
    fn shelf(&self, person: Option<&str>, shelf: Shelf) -> PathBuf {
        let folder = person.map_or_else(|| "nobody".to_owned(), |name| file_name(&name.to_lowercase()));
        self.data.join("people").join(folder).join(shelf.name())
    }

    pub fn take(&self, person: Option<&str>, shelf: Shelf, key: &str) -> Option<String> {
        fs::read_to_string(self.shelf(person, shelf).join(file_name(key) + ".json")).ok()
    }

    pub fn put(&self, person: Option<&str>, shelf: Shelf, key: &str, text: &str) -> io::Result<()> {
        if key.is_empty() || key.len() > 60 || text.len() > LARGEST {
            return Err(io::ErrorKind::InvalidInput.into());
        }
        write_whole(&self.shelf(person, shelf).join(file_name(key) + ".json"), text.as_bytes())
    }

    pub fn remove(&self, person: Option<&str>, shelf: Shelf, key: &str) -> io::Result<()> {
        match fs::remove_file(self.shelf(person, shelf).join(file_name(key) + ".json")) {
            Err(error) if error.kind() != io::ErrorKind::NotFound => Err(error),
            _ => Ok(()),
        }
    }

    /// The newest first.
    pub fn list(&self, person: Option<&str>, shelf: Shelf) -> Vec<Entry> {
        let mut entries: Vec<Entry> = fs::read_dir(self.shelf(person, shelf))
            .into_iter()
            .flatten()
            .flatten()
            .filter_map(|entry| {
                let saved = entry.metadata().ok()?.modified().ok()?;
                let saved = saved.duration_since(std::time::UNIX_EPOCH).ok()?.as_secs();
                Some(Entry { key: key_of(&entry.file_name().to_string_lossy())?, saved })
            })
            .collect();
        entries.sort_by(|a, b| b.saved.cmp(&a.saved).then_with(|| a.key.cmp(&b.key)));
        entries
    }
}

/// On Windows the login is encrypted for the current user. Elsewhere the permissions of the file protect it.
#[cfg(not(windows))]
mod secret {
    pub fn seal(plain: &[u8]) -> Option<Vec<u8>> {
        Some(plain.to_vec())
    }

    pub fn open(sealed: &[u8]) -> Option<Vec<u8>> {
        Some(sealed.to_vec())
    }
}

#[cfg(windows)]
mod secret {
    use std::{
        ffi::c_void,
        ptr::{null, null_mut},
    };

    use windows_sys::Win32::{
        Foundation::LocalFree,
        Security::Cryptography::{CRYPT_INTEGER_BLOB, CRYPTPROTECT_UI_FORBIDDEN, CryptProtectData, CryptUnprotectData},
    };

    fn blob(bytes: &[u8]) -> Option<CRYPT_INTEGER_BLOB> {
        Some(CRYPT_INTEGER_BLOB { cbData: bytes.len().try_into().ok()?, pbData: bytes.as_ptr().cast_mut() })
    }

    /// Copies what Windows returned, and gives its memory back.
    fn take(result: i32, output: &CRYPT_INTEGER_BLOB) -> Option<Vec<u8>> {
        if result == 0 {
            return None;
        }
        // SAFETY: Windows filled in a block of this size, which is ours to free
        unsafe {
            let bytes = std::slice::from_raw_parts(output.pbData, output.cbData as usize).to_vec();
            LocalFree(output.pbData.cast::<c_void>());
            Some(bytes)
        }
    }

    pub fn seal(plain: &[u8]) -> Option<Vec<u8>> {
        let input = blob(plain)?;
        let mut output = CRYPT_INTEGER_BLOB { cbData: 0, pbData: null_mut() };
        // SAFETY: `input` lives through the call and the rest may be null
        let result =
            unsafe { CryptProtectData(&input, null(), null(), null(), null(), CRYPTPROTECT_UI_FORBIDDEN, &mut output) };
        take(result, &output)
    }

    pub fn open(sealed: &[u8]) -> Option<Vec<u8>> {
        let input = blob(sealed)?;
        let mut output = CRYPT_INTEGER_BLOB { cbData: 0, pbData: null_mut() };
        // SAFETY: as above
        let result = unsafe {
            CryptUnprotectData(&input, null_mut(), null(), null(), null(), CRYPTPROTECT_UI_FORBIDDEN, &mut output)
        };
        take(result, &output)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn store(name: &str) -> Store {
        let folder = env::temp_dir().join(format!("fmath-store-{name}-{}", std::process::id()));
        let _ = fs::remove_dir_all(&folder);
        Store::new(folder.join("data"), folder.join("cache")).unwrap()
    }

    #[test]
    fn file_names_are_safe_and_can_be_read_back() {
        for key in ["p:tong", "c:thi-hsg:0", "CON", "Đề", "..", "a/b\\c", "~41", "A", "a"] {
            let name = file_name(key);
            assert!(
                name.bytes().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b"-_~".contains(&b)),
                "{name}"
            );
            assert_eq!(key_of(&(name + ".json")).as_deref(), Some(key));
        }
        assert_ne!(file_name("A"), file_name("a"));
        assert_eq!(key_of("k-a.1-2.tmp"), None);
        assert_eq!(key_of("k-~zz.json"), None);
    }

    #[test]
    fn drafts_belong_to_one_person() {
        let store = store("drafts");
        store.put(Some("linh"), Shelf::Drafts, "p:tong", "một").unwrap();
        store.put(Some("linh"), Shelf::Drafts, "p:tong", "hai").unwrap();
        store.put(None, Shelf::Drafts, "p:tong", "không tên").unwrap();
        assert_eq!(store.take(Some("Linh"), Shelf::Drafts, "p:tong").as_deref(), Some("hai"));
        assert_eq!(store.take(Some("nam"), Shelf::Drafts, "p:tong"), None);
        assert_eq!(store.take(Some("linh"), Shelf::Pages, "p:tong"), None);
        let keys: Vec<String> = store.list(Some("linh"), Shelf::Drafts).into_iter().map(|entry| entry.key).collect();
        assert_eq!(keys, ["p:tong"]);
        store.remove(Some("linh"), Shelf::Drafts, "p:tong").unwrap();
        store.remove(Some("linh"), Shelf::Drafts, "p:tong").unwrap();
        assert!(store.list(Some("linh"), Shelf::Drafts).is_empty());
        assert!(store.put(None, Shelf::Drafts, &"x".repeat(61), "").is_err());
    }

    #[test]
    fn the_login_is_kept_until_it_is_forgotten() {
        let store = store("login");
        assert!(store.saved_login().is_none());
        store.save_login(&SavedLogin { username: "linh".into(), token: "bí mật".into() }).unwrap();
        let saved = store.saved_login().unwrap();
        assert_eq!((saved.username.as_str(), saved.token.as_str()), ("linh", "bí mật"));
        #[cfg(windows)]
        assert!(!fs::read(store.data.join("login")).unwrap().windows(4).any(|part| part == b"linh"));
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            assert_eq!(fs::metadata(store.data.join("login")).unwrap().permissions().mode() & 0o777, 0o600);
        }
        store.forget_login();
        assert!(store.saved_login().is_none());
    }

    #[test]
    fn only_one_program_gets_the_lock() {
        let store = store("lock");
        let first = store.lock().unwrap();
        assert!(first.is_some());
        assert!(store.lock().unwrap().is_none());
        drop(first);
        assert!(store.lock().unwrap().is_some());
        assert!(!store.answer_knock());
        store.knock();
        assert!(store.answer_knock() && !store.answer_knock());
    }
}
