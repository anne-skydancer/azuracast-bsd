//! HTTP client for the seven "reverse callback" endpoints the engine calls
//! back into the PHP application, per `engine/SPEC.md` section D.
//!
//! ## Contract extracted from SPEC.md D.0
//!
//! - Route: `POST /api/internal/{station_id}/engine/{action}` where
//!   `action` is one of `cp`, `auth`, `djon`, `djoff`, `feedback`,
//!   `nextsong`, `savecache`. (D.0 documents the route as `GET|POST`, but
//!   the historical Liquidsoap-side caller this contract was extracted from
//!   — `azuracast.api_call`, C.2 — always used `http.post`, so this client
//!   always POSTs.) Phase 6 renamed this route (and the header/user-agent
//!   below) from its original `/liquidsoap/{action}` + `X-Liquidsoap-Api-Key`
//!   naming now that Liquidsoap has been fully removed -- the contract
//!   itself (payload shapes, timeouts, status handling) is unchanged.
//! - Full URL: `{callbacks.base_url}/api/internal/{callbacks.station_id}/engine/{action}`
//!   (`callbacks.base_url` plays the role of Liquidsoap's old
//!   `settings.azuracast.api_url` minus the `/api/internal/{station_id}/engine`
//!   suffix, which this client appends itself).
//! - Auth: header `X-Engine-Api-Key: {callbacks.api_key}`.
//! - Headers: `Content-Type: application/json`, `User-Agent: AzuraCast Engine`.
//! - Body: JSON-stringified payload, except `nextsong` which sends a
//!   literal empty string body (no JSON at all — see D.1).
//! - Response: HTTP 200 with a JSON body on success. Any non-200 status is
//!   treated as a hard failure (mirrors the original `azuracast.api_call`,
//!   which folded both transport errors and non-200 responses into a single
//!   `null` result and never inspected the error body).

use crate::feedback_store::{FeedbackStore, PendingFeedback, RETRY_LIFETIME_MS};
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::io::Read;
use std::sync::Arc;
use std::time::Duration;

use crate::config::CallbacksConfig;

/// Default per-call timeout, mirroring `settings.azuracast.http_timeout` (C.1).
const DEFAULT_TIMEOUT: Duration = Duration::from_secs(10);
/// `auth` uses its own fixed 5s timeout (D.2), distinct from the general default.
const AUTH_TIMEOUT: Duration = Duration::from_secs(5);

#[derive(Debug, Deserialize, Serialize)]
pub struct NextSongResponse {
    pub uri: String,
}

#[derive(Debug, Deserialize, Serialize, Default)]
pub struct DjAuthResponse {
    pub allow: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub username: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub display_name: Option<String>,
}

/// Metadata subset sent to `feedback`, per C.6. All fields are optional and
/// omitted from the JSON body when absent.
#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct FeedbackPayload {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub station_id: Option<i64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub evidence: Option<crate::reporting::StartEvidence>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub reporting: Option<crate::reporting::Report>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub playback: Option<crate::timeline::PlaybackEvent>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub song_id: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub media_id: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub playlist_id: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub sq_id: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub artist: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub title: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct CpResponse {
    pub uri: String,
    #[serde(rename = "isTemp")]
    pub is_temp: bool,
}

/// Client for the seven reverse callbacks documented in `engine/SPEC.md` section D.
#[derive(Debug, Clone)]
pub struct CallbackClient {
    instance: String,
    reporter: Arc<std::sync::OnceLock<crate::reporting::Reporter>>,
    event_sequence: Arc<std::sync::atomic::AtomicU64>,
    next_claim: Arc<tokio::sync::Mutex<u64>>,
    store: FeedbackStore,
    http: reqwest::Client,
    base_url: String,
    station_id: i64,
    api_key: String,
}

impl CallbackClient {
    pub fn new(cfg: &CallbacksConfig) -> Self {
        let mut random = [0u8; 16];
        std::fs::File::open("/dev/urandom")
            .and_then(|mut f| f.read_exact(&mut random))
            .expect("native random source");
        let nonce: String = random.iter().map(|b| format!("{b:02x}")).collect();
        let instance = format!("v1.{}.{nonce}", crate::feedback_store::now_ms());
        Self {
            instance,
            reporter: Arc::new(std::sync::OnceLock::new()),
            event_sequence: Arc::new(std::sync::atomic::AtomicU64::new(0)),
            next_claim: Arc::new(tokio::sync::Mutex::new(1)),
            store: FeedbackStore(
                cfg.feedback_spool_dir
                    .as_ref()
                    .map(std::path::PathBuf::from),
            ),
            http: reqwest::Client::builder()
                .redirect(reqwest::redirect::Policy::none())
                .build()
                .expect("HTTP client"),
            base_url: cfg.base_url.trim_end_matches('/').to_string(),
            station_id: cfg.station_id,
            api_key: cfg.api_key.clone(),
        }
    }

    fn endpoint(&self, action: &str) -> String {
        format!(
            "{}/api/internal/{}/engine/{}",
            self.base_url, self.station_id, action
        )
    }

    /// Shared POST primitive mirroring the original `azuracast.api_call`
    /// (C.2): always POSTs JSON with the fixed headers, treats non-200 as a
    /// failure, and returns the raw response body on success (callers parse
    /// it themselves, matching that pattern of not pre-parsing).
    async fn post(&self, action: &str, body: String, timeout: Duration) -> Result<String, String> {
        self.post_event(action, body, timeout, None, None, None)
            .await
    }

    async fn post_event(
        &self,
        action: &str,
        body: String,
        timeout: Duration,
        event_id: Option<&str>,
        claim_id: Option<u64>,
        instance: Option<&str>,
    ) -> Result<String, String> {
        let url = self.endpoint(action);
        let mut resp = self
            .http
            .post(&url)
            .header("Content-Type", "application/json")
            .header("User-Agent", "AzuraCast Engine")
            .header("X-Engine-Api-Key", &self.api_key)
            .header("X-Engine-Event-Id", event_id.unwrap_or_default())
            .header("X-Engine-Instance", instance.unwrap_or(&self.instance))
            .header(
                "X-Engine-Claim-Id",
                claim_id.map(|n| n.to_string()).unwrap_or_default(),
            )
            .timeout(timeout)
            .body(body)
            .send()
            .await
            .map_err(|e| format!("{action} request failed: {}", e.without_url()))?;

        let status = resp.status();
        if status != reqwest::StatusCode::OK {
            return Err(format!("{action} returned unsuccessful status: {status}"));
        }

        const MAX_RESPONSE_BYTES: usize = 65536;
        if resp
            .content_length()
            .is_some_and(|n| n > MAX_RESPONSE_BYTES as u64)
        {
            return Err(format!("{action} response exceeds 64KiB"));
        }
        let mut bytes = Vec::new();
        while let Some(chunk) = resp
            .chunk()
            .await
            .map_err(|_| format!("{action} response read failed"))?
        {
            if bytes.len() + chunk.len() > MAX_RESPONSE_BYTES {
                return Err(format!("{action} response exceeds 64KiB"));
            }
            bytes.extend_from_slice(&chunk);
        }
        String::from_utf8(bytes).map_err(|_| format!("{action} response is not UTF-8"))
    }

    /// D.1 `nextsong` — empty-string payload (no request-side parameters at
    /// all). Wired into an active polling loop in this phase (see
    /// `main.rs`); the other six callbacks below are spec-correct but not
    /// yet triggered by a real event source.
    pub async fn call_nextsong(&self) -> Result<NextSongResponse, String> {
        // Retained emitted evidence must settle before a new queue epoch reclaims prepared rows.
        if let Some(reporter) = self.reporter.get() {
            for _ in 0..25 {
                if reporter.recovered() {
                    break;
                }
                tokio::time::sleep(Duration::from_millis(10)).await;
            }
            if !reporter.recovered() {
                return Err("playback reconciliation pending; queue claims held, fallback/live remain available".into());
            }
        }
        // Retain the logical claim ID until its actual response is received and parsed.
        let mut claim = self.next_claim.lock().await;
        let mut last_error = String::new();
        for attempt in 1..=3 {
            match self
                .post_event(
                    "nextsong",
                    if let Some(reporter)=self.reporter.get(){serde_json::json!({"protocol_version":2,"previous_instance":reporter.previous()}).to_string()}else{String::new()},
                    DEFAULT_TIMEOUT,
                    None,
                    Some(*claim),
                    None,
                )
                .await
            {
                Ok(body) => match serde_json::from_str(&body) {
                    Ok(parsed) => {
                        *claim += 1;
                        return Ok(parsed);
                    }
                    Err(_) => last_error = "invalid nextsong response schema".into(),
                },
                Err(error) => last_error = error,
            }
            if attempt < 3 {
                tokio::time::sleep(Duration::from_millis(250 * attempt)).await;
            }
        }
        Err(last_error)
    }

    /// D.2 `auth` — `auth_info` is whatever fields the source-client's
    /// ICY/source-protocol handshake supplies (practically `user`/
    /// `password` at minimum); left as a generic JSON value since harbor
    /// doesn't fix the field set.
    pub async fn call_auth(&self, auth_info: serde_json::Value) -> Result<DjAuthResponse, String> {
        let body = serde_json::to_string(&auth_info).map_err(|e| e.to_string())?;
        let resp_body = self.post("auth", body, AUTH_TIMEOUT).await?;
        serde_json::from_str(&resp_body).map_err(|_| "invalid auth response schema".to_string())
    }

    /// D.3 `djon` — payload `{"user": ...}`. Response is ignored by the
    /// real Liquidsoap caller, but surfaced here for logging.
    pub async fn call_djon(&self, user: &str) -> Result<bool, String> {
        let body = serde_json::to_string(&json!({ "user": user })).map_err(|e| e.to_string())?;
        let resp_body = self.post("djon", body, DEFAULT_TIMEOUT).await?;
        serde_json::from_str(&resp_body).map_err(|_| "invalid djon response schema".to_string())
    }

    /// D.4 `djoff` — payload `{"user": ...}` (the PHP side does not
    /// actually read `user`, but the `.liq` caller sends it regardless, so
    /// this client does too for exactness).
    pub async fn call_djoff(&self, user: &str) -> Result<bool, String> {
        let body = serde_json::to_string(&json!({ "user": user })).map_err(|e| e.to_string())?;
        let resp_body = self.post("djoff", body, DEFAULT_TIMEOUT).await?;
        serde_json::from_str(&resp_body).map_err(|_| "invalid djoff response schema".to_string())
    }

    /// D.5 `feedback` — fire-and-forget from the `.liq` caller's
    /// perspective (it discards the result); this client still surfaces
    /// errors so the engine can log them.
    pub fn station_id(&self) -> i64 {
        self.station_id
    }
    pub fn next_native_event(&self, payload: FeedbackPayload) -> PendingFeedback {
        self.feedback_event(
            self.event_sequence
                .fetch_add(1, std::sync::atomic::Ordering::Relaxed)
                + 1,
            payload,
        )
    }
    pub fn start_reporting(&self, control: Arc<crate::control::ControlSignals>) {
        self.reporter.get_or_init(|| {
            crate::reporting::Reporter::start(self.clone(), self.store.0.clone(), control)
        });
    }
    pub fn offer_native(&self, payload: FeedbackPayload) -> bool {
        let record = self.next_native_event(payload);
        self.reporter.get().is_some_and(|r| r.offer(record))
    }
    pub async fn finish_reporting(&self) {
        if let Some(r) = self.reporter.get() {
            r.finish().await;
        }
    }

    pub fn instance_id(&self) -> &str {
        &self.instance
    }

    pub fn feedback_event(&self, sequence: u64, payload: FeedbackPayload) -> PendingFeedback {
        let nonce = self.instance.rsplit('.').next().unwrap();
        PendingFeedback {
            event_id: format!("v1.{}.{nonce}.{sequence}", crate::feedback_store::now_ms()),
            instance: self.instance.clone(),
            payload,
        }
    }

    pub fn persist_feedback(&self, record: &PendingFeedback) -> Result<(), String> {
        self.store.persist(record)
    }

    pub fn acknowledge_feedback(&self, event: &str) -> Result<(), String> {
        self.store.remove(event)
    }

    /// Drain the previous boot's durable outbox before resetting prepared queue claims.
    pub async fn recover_feedback(&self) -> Result<(), String> {
        for record in self.store.load()? {
            self.deliver_feedback(&record).await?;
            self.store.remove(&record.event_id)?;
        }
        Ok(())
    }

    pub async fn deliver_feedback(&self, record: &PendingFeedback) -> Result<(), String> {
        for attempt in 1u64.. {
            if record.expired() {
                tracing::error!(event_id=%record.event_id, "feedback retry deadline expired; reconciliation required");
                return self.store.remove(&record.event_id);
            }
            match self.call_feedback(record).await {
                Ok(true) => return Ok(()),
                result => {
                    tracing::warn!(event_id=%record.event_id, attempt, ?result, "feedback delivery not acknowledged");
                    tokio::time::sleep(Duration::from_millis((250 * attempt).min(5000))).await;
                }
            }
        }
        unreachable!("bounded retry loop exits at acknowledgement or deadline")
    }

    pub async fn call_feedback(&self, record: &PendingFeedback) -> Result<bool, String> {
        let body = serde_json::to_string(&record.payload).map_err(|e| e.to_string())?;
        let remaining = RETRY_LIFETIME_MS
            .saturating_sub(crate::feedback_store::now_ms().saturating_sub(record.issued_ms()));
        if remaining == 0 {
            return Err("feedback retry deadline expired".into());
        }
        let resp_body = self
            .post_event(
                "feedback",
                body,
                DEFAULT_TIMEOUT.min(Duration::from_millis(remaining)),
                Some(&record.event_id),
                None,
                Some(&record.instance),
            )
            .await?;
        match serde_json::from_str::<bool>(&resp_body) {
            Ok(true) => Ok(true),
            _ => Err("feedback response did not acknowledge a committed transaction".into()),
        }
    }

    /// D.6 `cp` — payload `{"uri": ...}`. The real caller computes a
    /// dynamic timeout (ms remaining until the request's `maxtime`); this
    /// client takes that as a parameter rather than hardcoding it.
    pub async fn call_cp(&self, uri: &str, timeout: Duration) -> Result<CpResponse, String> {
        let body = serde_json::to_string(&json!({ "uri": uri })).map_err(|e| e.to_string())?;
        let resp_body = self.post("cp", body, timeout).await?;
        serde_json::from_str(&resp_body).map_err(|_| "invalid cp response schema".to_string())
    }

    // D.7 `savecache` (payload `{"cache_key": ..., "data": {...}}`, fixed
    // 5s timeout) is deliberately NOT implemented here yet: Liquidsoap
    // called it to persist autocue analysis results, and this engine has
    // no autocue cache to persist. The PHP-side handler
    // (EngineCommands::SaveCache -> SaveCacheCommand) exists and works --
    // re-add a `call_savecache` client method alongside the autocue
    // implementation when that feature lands, rather than carrying dead
    // code (and its compiler warnings) in the meantime.
}

#[cfg(test)]
mod recovery_probe {
    use super::*;
    use std::io::{Read, Write};
    #[test]
    fn boot_ids_do_not_repeat_when_a_client_is_recreated_in_one_process() {
        let config = CallbacksConfig {
            base_url: "http://127.0.0.1:9".into(),
            api_key: "private-probe".into(),
            station_id: 1,
            feedback_spool_dir: None,
        };
        let a = CallbackClient::new(&config);
        let b = CallbackClient::new(&config);
        assert_ne!(a.instance, b.instance);
        assert_ne!(
            a.feedback_event(1, FeedbackPayload::default()).event_id,
            b.feedback_event(1, FeedbackPayload::default()).event_id
        );
    }
    #[tokio::test]
    async fn false_is_not_acknowledged() {
        let server = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let port = server.local_addr().unwrap().port();
        let thread = std::thread::spawn(move || {
            let (mut stream, _) = server.accept().unwrap();
            let mut request = [0; 8192];
            let _ = stream.read(&mut request);
            stream.write_all(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 5\r\nConnection: close\r\n\r\nfalse").unwrap();
        });
        let client = CallbackClient::new(&CallbacksConfig {
            base_url: format!("http://127.0.0.1:{port}"),
            api_key: "private-probe".into(),
            station_id: 1,
            feedback_spool_dir: None,
        });
        let result = client
            .call_feedback(&client.feedback_event(1, FeedbackPayload::default()))
            .await;
        thread.join().unwrap();
        assert!(
            result.is_err(),
            "false acknowledgement was accepted: {result:?}"
        );
    }
}
