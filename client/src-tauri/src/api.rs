//! Talks to the website. The page never sees the tokens: it names an address and gets the answer.

use std::{
    env, io,
    sync::{Arc, Mutex, MutexGuard, PoisonError},
    time::Duration,
};

use serde::Serialize;
use serde_json::{Map, Value, json};
use ureq::{
    Agent,
    http::Response,
    tls::{RootCerts, TlsConfig},
};

use crate::store::{SavedLogin, Store};

const SERVER: &str = "https://hnpct.io.vn";
const LARGEST_ANSWER: u64 = 32 << 20;

/// Sent to the page, which has a sentence for every code.
#[derive(Debug, Serialize)]
pub struct Failure {
    /// 0 when no answer came.
    pub status: u16,
    pub code: String,
    pub detail: String,
    #[serde(flatten)]
    pub more: Map<String, Value>,
}

impl Failure {
    fn new(status: u16, code: &str, detail: impl Into<String>) -> Self {
        Self { status, code: code.into(), detail: detail.into(), more: Map::new() }
    }

    fn signed_out() -> Self {
        Self::new(401, "signed_out", "Log in again")
    }
}

impl From<ureq::Error> for Failure {
    fn from(error: ureq::Error) -> Self {
        let code = match &error {
            ureq::Error::Tls(_) | ureq::Error::Rustls(_) => "certificate",
            ureq::Error::Timeout(_) => "timeout",
            // Certificates that were refused arrive wrapped
            ureq::Error::Io(inner) if inner.kind() == io::ErrorKind::InvalidData => "certificate",
            _ => "offline",
        };
        Self::new(0, code, error.to_string())
    }
}

struct Session {
    username: String,
    access: Option<String>,
    refresh: String,
    remember: bool,
}

pub struct Api {
    server: String,
    agent: Agent,
    store: Arc<Store>,
    session: Mutex<Option<Session>>,
    /// Held while asking for a new access token, so that many requests at once ask only once.
    renewing: Mutex<()>,
}

fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    mutex.lock().unwrap_or_else(PoisonError::into_inner)
}

/// The address of the website, or the one of a test server on this computer.
fn server_address() -> String {
    match env::var("FMATH_CODE_SERVER") {
        Ok(other) if other.starts_with("http://127.0.0.1:") || other.starts_with("https://") => {
            other.trim_end_matches('/').to_owned()
        }
        _ => SERVER.to_owned(),
    }
}

fn text_of(value: Option<Value>) -> String {
    match value {
        Some(Value::String(text)) => text,
        Some(other) => other.to_string(),
        None => String::new(),
    }
}

fn read_answer(mut response: Response<ureq::Body>) -> Result<Value, Failure> {
    let status = response.status().as_u16();
    let body = response.body_mut().with_config().limit(LARGEST_ANSWER).read_to_vec()?;
    let answer: Option<Value> = serde_json::from_slice(&body).ok();
    if (200..300).contains(&status) {
        // Networks that ask people to log in first answer everything with a page of their own
        return answer.ok_or_else(|| Failure::new(0, "not_fmath", "The answer did not come from FMath"));
    }
    let Some(Value::Object(mut more)) = answer else {
        let code = match status {
            429 => "too_fast",
            502..=504 => "maintenance",
            _ => "unknown",
        };
        return Err(Failure::new(status, code, format!("HTTP {status}")));
    };
    let detail = text_of(more.remove("detail"));
    let code = match more.remove("code") {
        Some(Value::String(code)) => code,
        _ if status == 429 => "too_fast".to_owned(),
        _ => "unknown".to_owned(),
    };
    more.remove("status");
    Err(Failure { status, code, detail, more })
}

/// Only addresses made for this program, so that a mistake in the page cannot reach anything else.
fn is_allowed(path: &str) -> bool {
    path.starts_with("/client/")
        && !path.contains("..")
        && !path.contains("//")
        && path.bytes().all(|byte| byte.is_ascii_graphic() && !matches!(byte, b'#' | b'\\'))
}

impl Api {
    pub fn new(store: Arc<Store>) -> Self {
        Self::with_server(store, server_address())
    }

    fn with_server(store: Arc<Store>, server: String) -> Self {
        let agent = Agent::config_builder()
            .http_status_as_error(false)
            .max_redirects(0)
            .timeout_connect(Some(Duration::from_secs(10)))
            .timeout_global(Some(Duration::from_secs(40)))
            .tls_config(TlsConfig::builder().root_certs(RootCerts::PlatformVerifier).build())
            .user_agent(concat!("FMathCode/", env!("CARGO_PKG_VERSION")))
            .build()
            .new_agent();
        let session = store.saved_login().map(|saved| Session {
            username: saved.username,
            access: None,
            refresh: saved.token,
            remember: true,
        });
        Self { server, agent, store, session: Mutex::new(session), renewing: Mutex::new(()) }
    }

    pub fn server(&self) -> &str {
        &self.server
    }

    pub fn username(&self) -> Option<String> {
        lock(&self.session).as_ref().map(|session| session.username.clone())
    }

    fn send(&self, method: &str, path: &str, token: Option<&str>, body: Option<&Value>) -> Result<Value, Failure> {
        let address = format!("{}/api/v3{path}", self.server);
        let bearer = token.map(|token| format!("Bearer {token}"));
        let response = if method == "GET" {
            let mut request = self.agent.get(address).header("Accept", "application/json");
            if let Some(bearer) = &bearer {
                request = request.header("Authorization", bearer);
            }
            request.call()?
        } else {
            let mut request = self.agent.post(address).header("Accept", "application/json");
            if let Some(bearer) = &bearer {
                request = request.header("Authorization", bearer);
            }
            let text = body.map_or_else(|| "{}".to_owned(), Value::to_string);
            request.content_type("application/json").send(text)?
        };
        read_answer(response)
    }

    pub fn login(&self, username: &str, password: &str, remember: bool) -> Result<String, Failure> {
        let body = json!({ "username": username.trim(), "password": password });
        let tokens = self.send("POST", "/auth/login", None, Some(&body)).map_err(|mut failure| {
            if failure.status == 401 {
                failure.code = "wrong_password".into();
            }
            failure
        })?;
        let (access, refresh) = read_tokens(&tokens)?;
        // The server forgives a different spelling of the name, so ask for the right one
        let person = self.send("GET", "/me", Some(&access), None)?;
        let username = person["username"].as_str().unwrap_or(username).to_owned();
        self.keep(Session { username: username.clone(), access: Some(access), refresh, remember });
        Ok(username)
    }

    fn keep(&self, session: Session) {
        if session.remember {
            let saved = SavedLogin { username: session.username.clone(), token: session.refresh.clone() };
            // Without a place to write, the login lasts until the program is closed
            let _ = self.store.save_login(&saved);
        } else {
            self.store.forget_login();
        }
        *lock(&self.session) = Some(session);
    }

    pub fn logout(&self) {
        let session = lock(&self.session).take();
        self.store.forget_login();
        if let Some(Session { access: Some(access), refresh, .. }) = session {
            // The person is logged out here in any case. This also ends the tokens on the server.
            let _ = self.send("POST", "/auth/logout", Some(&access), Some(&json!({ "refresh_token": refresh })));
        }
    }

    /// The access token, a new one when the last one was `refused`.
    fn access(&self, refused: Option<&str>) -> Result<String, Failure> {
        let _only_one = lock(&self.renewing);
        let refresh = match lock(&self.session).as_ref() {
            None => return Err(Failure::signed_out()),
            Some(Session { access: Some(access), .. }) if refused != Some(access) => return Ok(access.clone()),
            Some(session) => session.refresh.clone(),
        };
        let answer = self.send("POST", "/auth/refresh", None, Some(&json!({ "refresh_token": refresh })));
        let mut session = lock(&self.session);
        // Somebody else may have logged in meanwhile
        let Some(current) = session.as_mut().filter(|session| session.refresh == refresh) else {
            return Err(Failure::signed_out());
        };
        match answer {
            Ok(tokens) => {
                let (access, refresh) = read_tokens(&tokens)?;
                current.access = Some(access.clone());
                current.refresh = refresh;
                if current.remember {
                    let saved = SavedLogin { username: current.username.clone(), token: current.refresh.clone() };
                    let _ = self.store.save_login(&saved);
                }
                Ok(access)
            }
            Err(failure) if failure.status == 401 => {
                *session = None;
                self.store.forget_login();
                Err(Failure::signed_out())
            }
            Err(failure) => Err(failure),
        }
    }

    pub fn request(&self, method: &str, path: &str, body: Option<&Value>) -> Result<Value, Failure> {
        if !is_allowed(path) || !matches!(method, "GET" | "POST") {
            return Err(Failure::new(0, "not_allowed", path));
        }
        if path == "/client/info" {
            return self.send(method, path, None, None);
        }
        let token = self.access(None)?;
        match self.send(method, path, Some(&token), body) {
            Err(failure) if failure.status == 401 => self.send(method, path, Some(&self.access(Some(&token))?), body),
            answer => answer,
        }
    }
}

fn read_tokens(answer: &Value) -> Result<(String, String), Failure> {
    let token = |name: &str| answer[name].as_str().map(str::to_owned);
    token("access_token")
        .zip(token("refresh_token"))
        .ok_or_else(|| Failure::new(0, "not_fmath", "The answer holds no tokens"))
}

#[cfg(test)]
mod tests {
    use std::{
        io::{BufRead, BufReader, Read, Write},
        net::TcpListener,
        thread,
    };

    use super::*;

    /// A server that answers each request with the next of `answers`, and reports what it was asked.
    fn serve(answers: Vec<(u16, &'static str)>) -> (String, thread::JoinHandle<Vec<String>>) {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = format!("http://{}", listener.local_addr().unwrap());
        let served = thread::spawn(move || {
            let mut asked = Vec::new();
            for (status, body) in answers {
                let (mut stream, _) = listener.accept().unwrap();
                let mut reader = BufReader::new(stream.try_clone().unwrap());
                let (mut first, mut token, mut length) = (String::new(), String::new(), 0);
                reader.read_line(&mut first).unwrap();
                loop {
                    let mut line = String::new();
                    reader.read_line(&mut line).unwrap();
                    let lower = line.to_lowercase();
                    if let Some(value) = lower.strip_prefix("content-length:") {
                        length = value.trim().parse().unwrap();
                    }
                    if lower.starts_with("authorization:") {
                        token = line["authorization:".len()..].trim().to_owned();
                    }
                    if line.trim().is_empty() {
                        break;
                    }
                }
                let mut sent = vec![0; length];
                reader.read_exact(&mut sent).unwrap();
                let first: Vec<&str> = first.split_whitespace().take(2).collect();
                asked.push(format!("{} [{token}] {}", first.join(" "), String::from_utf8_lossy(&sent)));
                write!(
                    stream,
                    "HTTP/1.1 {status} X\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                    body.len()
                )
                .unwrap();
            }
            asked
        });
        (address, served)
    }

    fn api(name: &str, server: String) -> Api {
        let folder = env::temp_dir().join(format!("fmath-api-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&folder);
        Api::with_server(Arc::new(Store::new(folder.join("data"), folder.join("cache")).unwrap()), server)
    }

    #[test]
    fn logs_in_and_renews_the_token() {
        let (server, asked) = serve(vec![
            (200, r#"{"access_token":"a1","refresh_token":"r1"}"#),
            (200, r#"{"username":"Linh"}"#),
            (401, r#"{"detail":"Unauthorized"}"#),
            (200, r#"{"access_token":"a2","refresh_token":"r2"}"#),
            (200, r#"{"ok":true}"#),
            (403, r#"{"detail":"No","code":"locked","needed":3}"#),
        ]);
        let api = api("login", server);
        assert_eq!(api.request("GET", "/client/start", None).unwrap_err().code, "signed_out");
        assert_eq!(api.login(" linh ", "mật khẩu", true).unwrap(), "Linh");
        assert_eq!(api.request("GET", "/client/start", None).unwrap(), json!({ "ok": true }));
        let failure = api.request("POST", "/client/problems/a/submit", Some(&json!({ "source": "x" }))).unwrap_err();
        assert_eq!((failure.status, failure.code.as_str(), &failure.more["needed"]), (403, "locked", &json!(3)));
        assert_eq!(api.store.saved_login().unwrap().token, "r2");
        let asked = asked.join().unwrap();
        assert_eq!(asked[0], r#"POST /api/v3/auth/login [] {"password":"mật khẩu","username":"linh"}"#);
        assert_eq!(asked[2], "GET /api/v3/client/start [Bearer a1] ");
        assert_eq!(asked[3], r#"POST /api/v3/auth/refresh [] {"refresh_token":"r1"}"#);
        assert_eq!(asked[4], "GET /api/v3/client/start [Bearer a2] ");
    }

    #[test]
    fn an_ended_session_is_forgotten() {
        let (server, asked) = serve(vec![
            (200, r#"{"access_token":"a1","refresh_token":"r1"}"#),
            (200, r#"{"username":"linh"}"#),
            (401, "{}"),
            (401, r#"{"detail":"Invalid or expired refresh token"}"#),
        ]);
        let api = api("ended", server);
        api.login("linh", "x", true).unwrap();
        assert_eq!(api.request("GET", "/client/start", None).unwrap_err().code, "signed_out");
        assert!(api.username().is_none() && api.store.saved_login().is_none());
        asked.join().unwrap();
    }

    #[test]
    fn the_login_is_not_written_down_unless_asked() {
        let (server, asked) =
            serve(vec![(200, r#"{"access_token":"a","refresh_token":"r"}"#), (200, r#"{"username":"linh"}"#)]);
        let api = api("remember", server);
        api.login("linh", "x", false).unwrap();
        assert!(api.username().is_some() && api.store.saved_login().is_none());
        asked.join().unwrap();
    }

    #[test]
    fn strange_answers_have_a_name() {
        let (server, asked) = serve(vec![
            (401, r#"{"detail":"Invalid credentials"}"#),
            (503, "<h1>FMath đang bảo trì</h1>"),
            (200, "<h1>Đăng nhập Wi-Fi</h1>"),
            (429, r#"{"detail":"Too many requests"}"#),
        ]);
        let api = api("strange", server);
        assert_eq!(api.login("linh", "sai", true).unwrap_err().code, "wrong_password");
        let codes: Vec<String> = (0..3).map(|_| api.request("GET", "/client/info", None).unwrap_err().code).collect();
        assert_eq!(codes, ["maintenance", "not_fmath", "too_fast"]);
        asked.join().unwrap();
        // Nothing listens there any more
        assert_eq!(api.request("GET", "/client/info", None).unwrap_err().code, "offline");
    }

    #[test]
    fn only_the_addresses_of_this_program() {
        assert!(is_allowed("/client/problems?search=%C4%91o%E1%BA%A1n&page=2"));
        for path in ["/me", "/client/../me", "/client//x", "/client/a b", "/client/đ", "/client/a#b", "client/a"] {
            assert!(!is_allowed(path), "{path}");
        }
    }
}
