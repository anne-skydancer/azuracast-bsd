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

use serde::{Deserialize, Serialize};
use serde_json::json;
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
#[derive(Debug, Clone, Serialize, Default)]
pub struct FeedbackPayload {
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
    http: reqwest::Client,
    base_url: String,
    station_id: i64,
    api_key: String,
}

impl CallbackClient {
    pub fn new(cfg: &CallbacksConfig) -> Self {
        Self {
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
        self.post_event(action, body, timeout, None).await
    }

    async fn post_event(
        &self,
        action: &str,
        body: String,
        timeout: Duration,
        event_id: Option<u64>,
    ) -> Result<String, String> {
        let url = self.endpoint(action);
        let mut resp = self
            .http
            .post(&url)
            .header("Content-Type", "application/json")
            .header("User-Agent", "AzuraCast Engine")
            .header("X-Engine-Api-Key", &self.api_key)
            .header(
                "X-Engine-Event-Id",
                event_id
                    .map(|id| format!("{}-{}-{id}", self.station_id, std::process::id()))
                    .unwrap_or_default(),
            )
            .timeout(timeout)
            .body(body)
            .send()
            .await
            .map_err(|e| format!("{action} request failed: {}", e.without_url()))?;

        let status = resp.status();
        if !status.is_success() {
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
        let body = self
            .post("nextsong", String::new(), DEFAULT_TIMEOUT)
            .await?;
        serde_json::from_str(&body).map_err(|_| "invalid nextsong response schema".to_string())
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
    pub async fn call_feedback(
        &self,
        payload: FeedbackPayload,
        event_id: u64,
    ) -> Result<bool, String> {
        let body = serde_json::to_string(&payload).map_err(|e| e.to_string())?;
        let resp_body = self
            .post_event("feedback", body, DEFAULT_TIMEOUT, Some(event_id))
            .await?;
        serde_json::from_str(&resp_body).map_err(|_| "invalid feedback response schema".to_string())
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
