//! Bounded native filesystem outbox for feedback that must survive process death.
use crate::callbacks::FeedbackPayload;
use serde::{Deserialize, Serialize};
use std::io::Write;
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

pub const RETRY_LIFETIME_MS: u64 = 300_000;
pub const MAX_PENDING: usize = 64;
const MAX_RECORD_BYTES: usize = 20 * 1024;

pub fn now_ms() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .expect("clock before Unix epoch")
        .as_millis() as u64
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PendingFeedback {
    pub event_id: String,
    pub instance: String,
    pub payload: FeedbackPayload,
}
impl PendingFeedback {
    pub fn issued_ms(&self) -> u64 {
        self.event_id
            .split('.')
            .nth(1)
            .and_then(|s| s.parse().ok())
            .unwrap_or(0)
    }
    pub fn expired(&self) -> bool {
        now_ms().saturating_sub(self.issued_ms()) >= RETRY_LIFETIME_MS
    }
}

#[derive(Debug, Clone)]
pub struct FeedbackStore(pub Option<PathBuf>);
impl FeedbackStore {
    pub fn load(&self) -> Result<Vec<PendingFeedback>, String> {
        let Some(dir) = &self.0 else {
            return Ok(Vec::new());
        };
        std::fs::create_dir_all(dir).map_err(|e| format!("feedback outbox directory: {e}"))?;
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            std::fs::set_permissions(dir, std::fs::Permissions::from_mode(0o700))
                .map_err(|e| e.to_string())?;
        }
        let mut pending = Vec::new();
        for entry in std::fs::read_dir(dir).map_err(|e| e.to_string())? {
            let path = entry.map_err(|e| e.to_string())?.path();
            // Interrupted atomic writes were never admitted to playback.
            if path.extension().is_some_and(|s| s == "tmp") {
                std::fs::remove_file(path).map_err(|e| e.to_string())?;
                continue;
            }
            if path.extension().is_none_or(|s| s != "json") {
                continue;
            }
            if std::fs::metadata(&path).map_err(|e| e.to_string())?.len() > MAX_RECORD_BYTES as u64
            {
                return Err("feedback outbox record exceeds its bound".into());
            }
            let record: PendingFeedback =
                serde_json::from_slice(&std::fs::read(&path).map_err(|e| e.to_string())?)
                    .map_err(|_| "invalid feedback outbox record")?;
            if path.file_stem().and_then(|s| s.to_str()) != Some(record.event_id.as_str())
                || !record.event_id.starts_with("v1.")
                || record.event_id.contains('/')
            {
                return Err("feedback outbox identity mismatch".into());
            }
            if record.expired() {
                tracing::error!(event_id=%record.event_id, "feedback retry deadline expired; reconciliation required");
                self.remove(&record.event_id)?;
            } else {
                pending.push(record);
            }
            if pending.len() > MAX_PENDING {
                return Err("feedback outbox exceeds admission bound".into());
            }
        }
        pending.sort_by_key(|record| {
            (
                record.issued_ms(),
                record
                    .event_id
                    .rsplit('.')
                    .next()
                    .and_then(|v| v.parse::<u64>().ok())
                    .unwrap_or(0),
            )
        });
        Ok(pending)
    }

    pub fn persist(&self, record: &PendingFeedback) -> Result<(), String> {
        let Some(dir) = &self.0 else { return Ok(()) };
        let count = std::fs::read_dir(dir)
            .map_err(|e| e.to_string())?
            .filter_map(Result::ok)
            .filter(|e| e.path().extension().is_some_and(|s| s == "json"))
            .count();
        if count >= MAX_PENDING {
            return Err("feedback outbox full; event not admitted".into());
        }
        let data = serde_json::to_vec(record).map_err(|e| e.to_string())?;
        if data.len() > MAX_RECORD_BYTES {
            return Err("feedback outbox record exceeds 20KiB".into());
        }
        let temp = dir.join(format!("{}.tmp", record.event_id));
        let dest = dir.join(format!("{}.json", record.event_id));
        let mut options = std::fs::OpenOptions::new();
        options.write(true).create_new(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            options.mode(0o600);
        }
        let mut file = options.open(&temp).map_err(|e| e.to_string())?;
        file.write_all(&data)
            .and_then(|_| file.sync_all())
            .map_err(|e| e.to_string())?;
        std::fs::rename(temp, dest).map_err(|e| e.to_string())?;
        std::fs::File::open(dir)
            .and_then(|f| f.sync_all())
            .map_err(|e| e.to_string())
    }

    pub fn remove(&self, event: &str) -> Result<(), String> {
        let Some(dir) = &self.0 else { return Ok(()) };
        match std::fs::remove_file(dir.join(format!("{event}.json"))) {
            Ok(()) => std::fs::File::open(dir)
                .and_then(|f| f.sync_all())
                .map_err(|e| e.to_string()),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(()),
            Err(e) => Err(e.to_string()),
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    fn directory(label: &str) -> PathBuf {
        std::env::temp_dir().join(format!(
            "feedback-{label}-{}-{}",
            std::process::id(),
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ))
    }
    fn record(sequence: usize, issued: u64) -> PendingFeedback {
        PendingFeedback {
            event_id: format!("v1.{issued}.0123456789abcdef0123456789abcdef.{sequence}"),
            instance: format!("v1.{issued}.0123456789abcdef0123456789abcdef"),
            payload: FeedbackPayload {
                media_id: Some("1".into()),
                ..FeedbackPayload::default()
            },
        }
    }
    #[test]
    fn durable_records_are_reloaded_and_removed_after_acknowledgement() {
        let dir = directory("recovery");
        let store = FeedbackStore(Some(dir.clone()));
        assert!(store.load().unwrap().is_empty());
        let item = record(1, now_ms());
        store.persist(&item).unwrap();
        let restarted = FeedbackStore(Some(dir.clone()));
        let restored = restarted.load().unwrap();
        assert_eq!(restored.len(), 1);
        assert_eq!(restored[0].event_id, item.event_id);
        assert_eq!(restored[0].payload.media_id.as_deref(), Some("1"));
        restarted.remove(&item.event_id).unwrap();
        assert!(restarted.load().unwrap().is_empty());
        std::fs::remove_dir_all(dir).unwrap();
    }
    #[test]
    fn outbox_admission_is_bounded_and_never_overwrites_accepted_records() {
        let dir = directory("bound");
        let store = FeedbackStore(Some(dir.clone()));
        store.load().unwrap();
        for i in 1..=MAX_PENDING {
            store.persist(&record(i, now_ms())).unwrap();
        }
        assert!(store.persist(&record(MAX_PENDING + 1, now_ms())).is_err());
        assert_eq!(store.load().unwrap().len(), MAX_PENDING);
        std::fs::remove_dir_all(dir).unwrap();
    }
    #[test]
    fn expiration_and_interrupted_temporary_writes_do_not_grow_the_outbox() {
        let dir = directory("expiry");
        let store = FeedbackStore(Some(dir.clone()));
        store.load().unwrap();
        let expired = record(1, now_ms() - RETRY_LIFETIME_MS - 1);
        store.persist(&expired).unwrap();
        std::fs::write(dir.join("orphan.tmp"), b"incomplete").unwrap();
        assert!(store.load().unwrap().is_empty());
        assert_eq!(std::fs::read_dir(&dir).unwrap().count(), 0);
        std::fs::remove_dir_all(dir).unwrap();
    }
}

#[cfg(test)]
mod causal_order_tests {
    use super::*;
    #[test]
    fn restart_sorts_same_millisecond_events_by_numeric_sequence() {
        let dir = std::env::temp_dir().join(format!(
            "feedback-order-{}-{}",
            std::process::id(),
            now_ms()
        ));
        let store = FeedbackStore(Some(dir.clone()));
        store.load().unwrap();
        let issued = now_ms();
        for n in [10, 2, 1] {
            store
                .persist(&PendingFeedback {
                    event_id: format!("v1.{issued}.0123456789abcdef0123456789abcdef.{n}"),
                    instance: format!("v1.{issued}.0123456789abcdef0123456789abcdef"),
                    payload: FeedbackPayload::default(),
                })
                .unwrap();
        }
        let events = store.load().unwrap();
        assert_eq!(
            events
                .iter()
                .map(|e| e.event_id.rsplit('.').next().unwrap())
                .collect::<Vec<_>>(),
            vec!["1", "2", "10"]
        );
        std::fs::remove_dir_all(dir).unwrap();
    }
}
