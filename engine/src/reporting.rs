//! Bounded M8 feedback owner. Only this detached disk thread touches the journal.
//! The renderer offers immutable events through try_send; HTTP has a separate task.
use crate::{
    callbacks::{CallbackClient, FeedbackPayload},
    control::ControlSignals,
    feedback_store::{now_ms, PendingFeedback, MAX_PENDING, RETRY_LIFETIME_MS},
    timeline::{PlaybackEvent, Position},
};
use serde::{Deserialize, Serialize};
use std::{
    io::Write,
    path::PathBuf,
    sync::{
        atomic::{AtomicBool, AtomicU64, Ordering},
        mpsc, Arc,
    },
    time::Duration,
};

pub const SUMMARY_CAPACITY: usize = 512;
pub const MAX_STATE_BYTES: usize = 16 * 1024 * 1024;
const MAX_EXECUTIONS: usize = 16;
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StartEvidence {
    pub event_id: String,
    pub playback: PlaybackEvent,
}
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct Loss {
    #[serde(default)]
    pub instance: String,
    pub first_sequence: u64,
    pub last_sequence: u64,
    pub unadmitted_events: u64,
    pub expired_events: u64,
    pub capacity_compactions: u64,
    pub evicted_occurrences: u64,
    pub unknown_older_history: bool,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Execution {
    pub instance: String,
    pub last_durable_sequence: u64,
    pub unknown_tail: bool,
    pub clean: bool,
    pub reported: bool,
    #[serde(default)]
    pub loss: Loss,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EmittedPosition {
    pub occurrence_id: String,
    pub position_frames: u64,
    pub duration_frames: Option<u64>,
    pub cue_in_frames: u64,
}
impl From<Position> for EmittedPosition {
    fn from(p: Position) -> Self {
        Self {
            occurrence_id: p.occurrence_id,
            position_frames: p.position_frames,
            duration_frames: p.duration_frames,
            cue_in_frames: p.cue_in_frames,
        }
    }
}
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Checkpoint {
    pub source_active: bool,
    #[serde(flatten)]
    pub position: EmittedPosition,
    pub observed_at_ms: u64,
    pub output_frame: u64,
}
impl std::ops::Deref for Checkpoint {
    type Target = EmittedPosition;
    fn deref(&self) -> &EmittedPosition {
        &self.position
    }
}
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Report {
    pub version: u8,
    pub original: Option<Box<PendingFeedback>>,
    pub terminated: bool,
    pub start: Option<StartEvidence>,
    pub checkpoint: Option<Checkpoint>,
    pub loss: Loss,
    pub executions: Vec<Execution>,
}
#[derive(Debug, Clone, Default, Serialize)]
pub struct Diagnostics {
    pub initialized: bool,
    pub durable: bool,
    pub recovery_pending: bool,
    pub pending_events: usize,
    pub retained_occurrences: usize,
    pub oldest_pending_ms: Option<u64>,
    pub last_acknowledged_ms: Option<u64>,
    pub last_durable_sequence: u64,
    pub unadmitted_events: u64,
    pub expired_events: u64,
    pub capacity_compactions: u64,
    pub evicted_occurrences: u64,
    pub storage_failures: u64,
    pub error: Option<String>,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
struct Summary {
    latest: PendingFeedback,
    start: Option<StartEvidence>,
    dirty: bool,
    terminated: bool,
    checkpoint: Option<Checkpoint>,
    reported_position: u64,
    last_report_ms: u64,
}
#[derive(Debug, Default, Serialize, Deserialize)]
struct State {
    version: u8,
    #[serde(default)]
    station_id: Option<i64>,
    pending: Vec<PendingFeedback>,
    summaries: Vec<Summary>,
    executions: Vec<Execution>,
    loss: Loss,
    loss_acked: u64,
    last_ack: Option<u64>,
    legacy_imported: Vec<String>,
}
fn sequence(id: &str) -> u64 {
    id.rsplit('.')
        .next()
        .and_then(|v| v.parse().ok())
        .unwrap_or(0)
}
impl Loss {
    fn range(&mut self, seq: u64) {
        if seq == 0 {
            return;
        }
        self.first_sequence = if self.first_sequence == 0 {
            seq
        } else {
            self.first_sequence.min(seq)
        };
        self.last_sequence = self.last_sequence.max(seq);
    }
}
fn closed(record: &PendingFeedback) -> bool {
    record
        .payload
        .playback
        .as_ref()
        .is_some_and(|p| matches!(p.kind.as_str(), "completed" | "interrupted"))
}
impl State {
    fn load(dir: Option<&PathBuf>) -> Result<Self, String> {
        let Some(dir) = dir else {
            return Ok(Self {
                version: 2,
                ..Self::default()
            });
        };
        std::fs::create_dir_all(dir).map_err(|e| e.to_string())?;
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            std::fs::set_permissions(dir, std::fs::Permissions::from_mode(0o700))
                .map_err(|e| e.to_string())?;
        }
        let file = dir.join("reporting-v2.json");
        if file.exists() {
            if file.metadata().map_err(|e| e.to_string())?.len() > MAX_STATE_BYTES as u64 {
                return Err("feedback state exceeds 16 MiB; operator recovery required".into());
            }
            let state: Self = serde_json::from_slice(
                &std::fs::read(file).map_err(|e| e.to_string())?,
            )
            .map_err(|_| {
                "invalid feedback state; restore retained state before admitting new programming"
                    .to_string()
            })?;
            if state.version != 2
                || state.pending.len() > MAX_PENDING
                || state.summaries.len() > SUMMARY_CAPACITY
                || state.executions.len() > MAX_EXECUTIONS
                || state
                    .pending
                    .iter()
                    .chain(state.summaries.iter().map(|s| &s.latest))
                    .any(|r| serde_json::to_vec(r).map_or(true, |v| v.len() > 20480))
                || state.legacy_imported.len() > MAX_PENDING
            {
                return Err("invalid feedback state bounds".into());
            }
            return Ok(state);
        }
        // Import accepted M7 files without invoking its destructive expiry cleanup.
        let mut records = vec![];
        for entry in std::fs::read_dir(dir).map_err(|e| e.to_string())? {
            let path = entry.map_err(|e| e.to_string())?.path();
            if path.extension().is_none_or(|s| s != "json") {
                continue;
            }
            if path.metadata().map_err(|e| e.to_string())?.len() > 20480 {
                return Err("legacy feedback record exceeds 20 KiB".into());
            }
            let rec: PendingFeedback =
                serde_json::from_slice(&std::fs::read(&path).map_err(|e| e.to_string())?)
                    .map_err(|_| "invalid legacy feedback record".to_string())?;
            if path.file_stem().and_then(|v| v.to_str()) != Some(rec.event_id.as_str()) {
                return Err("legacy feedback identity mismatch".into());
            }
            records.push(rec);
            if records.len() > MAX_PENDING {
                return Err("legacy outbox exceeds accepted capacity".into());
            }
        }
        records.sort_by_key(|r| (r.instance.clone(), sequence(&r.event_id)));
        let mut state = Self {
            version: 2,
            ..Self::default()
        };
        for record in records {
            state.legacy_imported.push(record.event_id.clone());
            state.add(record);
        }
        Ok(state)
    }
    fn save(&self, dir: Option<&PathBuf>) -> Result<(), String> {
        let Some(dir) = dir else { return Ok(()) };
        let bytes = serde_json::to_vec(self).map_err(|e| e.to_string())?;
        if bytes.len() > MAX_STATE_BYTES {
            return Err("feedback state exceeds 16 MiB".into());
        }
        let temp = dir.join("reporting-v2.tmp");
        let dest = dir.join("reporting-v2.json");
        let mut options = std::fs::OpenOptions::new();
        options.write(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            options.mode(0o600);
        }
        if std::fs::symlink_metadata(&temp).is_ok() {
            std::fs::remove_file(&temp).map_err(|e| e.to_string())?;
        }
        options.create_new(true);
        let mut f = options.open(temp.clone()).map_err(|e| e.to_string())?;
        f.write_all(&bytes)
            .and_then(|_| f.sync_all())
            .map_err(|e| e.to_string())?;
        std::fs::rename(temp, dest).map_err(|e| e.to_string())?;
        std::fs::File::open(dir)
            .and_then(|f| f.sync_all())
            .map_err(|e| e.to_string())?;
        for id in &self.legacy_imported {
            if !id.contains('/') {
                let p = dir.join(format!("{id}.json"));
                if p.exists() {
                    std::fs::remove_file(p).map_err(|e| e.to_string())?;
                }
            }
        }
        Ok(())
    }
    fn begin(&mut self, instance: &str) {
        if let Some(e) = self.executions.last_mut() {
            e.loss = self.loss.clone();
        }
        self.loss = Loss {
            instance: instance.into(),
            ..Loss::default()
        };
        self.loss_acked = 0;
        for e in &mut self.executions {
            if e.instance != instance && !e.clean {
                e.unknown_tail = true;
                e.reported = false;
            }
        }
        for s in &mut self.summaries {
            if s.latest.instance != instance {
                s.terminated = !closed(&s.latest);
                s.dirty = true;
            }
        }
        if self.executions.len() == MAX_EXECUTIONS {
            self.executions.remove(0);
            self.loss.unknown_older_history = true;
        }
        self.executions.push(Execution {
            instance: instance.into(),
            last_durable_sequence: 0,
            unknown_tail: false,
            clean: false,
            reported: false,
            loss: Loss::default(),
        });
    }
    fn add(&mut self, mut record: PendingFeedback) {
        if let Some(p) = record.payload.playback.clone() {
            let index = self.summaries.iter().position(|s| {
                s.latest
                    .payload
                    .playback
                    .as_ref()
                    .is_some_and(|q| q.occurrence_id == p.occurrence_id)
            });
            let mut summary = if let Some(i) = index {
                self.summaries.remove(i)
            } else {
                Summary {
                    latest: record.clone(),
                    start: None,
                    dirty: true,
                    terminated: false,
                    checkpoint: None,
                    reported_position: 0,
                    last_report_ms: 0,
                }
            };
            if p.kind == "started" {
                summary.start = Some(StartEvidence {
                    event_id: record.event_id.clone(),
                    playback: p,
                });
            }
            if record
                .payload
                .playback
                .as_ref()
                .is_some_and(|p| p.version == 2)
                && record.payload.evidence.is_none()
            {
                record.payload.evidence = summary.start.clone();
            }
            if record
                .payload
                .playback
                .as_ref()
                .is_some_and(|p| matches!(p.kind.as_str(), "started" | "resumed"))
            {
                summary.terminated = false;
            }
            summary.latest = record.clone();
            summary.dirty = true;
            if self.summaries.len() == SUMMARY_CAPACITY {
                self.summaries.remove(0);
                self.loss.evicted_occurrences += 1;
            }
            self.summaries.push(summary);
        }
        if !self
            .executions
            .iter()
            .any(|e| e.instance == record.instance)
        {
            if self.executions.len() == MAX_EXECUTIONS {
                self.executions.remove(0);
                self.loss.unknown_older_history = true;
            }
            self.executions.push(Execution {
                instance: record.instance.clone(),
                last_durable_sequence: 0,
                unknown_tail: true,
                clean: false,
                reported: false,
                loss: Loss::default(),
            });
        }
        if let Some(e) = self
            .executions
            .iter_mut()
            .find(|e| e.instance == record.instance)
        {
            e.last_durable_sequence = e.last_durable_sequence.max(sequence(&record.event_id));
        }
        if self.pending.len() < MAX_PENDING {
            self.pending.push(record);
        } else {
            self.loss.capacity_compactions += 1;
            self.loss.range(sequence(&record.event_id));
        }
    }
    fn expire_record(&mut self, record: &PendingFeedback) {
        if record.instance == self.loss.instance {
            self.loss.expired_events += 1;
            self.loss.range(sequence(&record.event_id));
        } else if let Some(execution) = self
            .executions
            .iter_mut()
            .find(|e| e.instance == record.instance)
        {
            execution.loss.instance = record.instance.clone();
            execution.loss.expired_events += 1;
            execution.loss.range(sequence(&record.event_id));
            execution.reported = false;
        } else {
            self.loss.unknown_older_history = true;
        }
    }
    fn expire(&mut self, now: u64) {
        let pending = std::mem::take(&mut self.pending);
        for record in pending {
            if now.saturating_sub(record.issued_ms()) >= RETRY_LIFETIME_MS {
                self.expire_record(&record);
            } else {
                self.pending.push(record);
            }
        }
    }
    fn needs_recovery(&self, instance: &str) -> bool {
        self.pending.iter().any(|r| r.instance != instance)
            || self
                .summaries
                .iter()
                .any(|s| s.latest.instance != instance && s.dirty)
            || self.executions.iter().any(|e| {
                e.instance != instance
                    && !e.reported
                    && (e.unknown_tail || e.loss.expired_events > 0)
            })
    }
    fn next(&mut self, client: &CallbackClient) -> Option<PendingFeedback> {
        self.expire(now_ms());
        if let Some(r) = self.pending.first() {
            return Some(r.clone());
        }
        let candidate = self.summaries.iter().find(|s| s.dirty);
        let loss_count = self.loss.unadmitted_events
            + self.loss.expired_events
            + self.loss.capacity_compactions
            + self.loss.evicted_occurrences
            + u64::from(self.loss.unknown_older_history);
        if candidate.is_none()
            && loss_count == self.loss_acked
            && !self
                .executions
                .iter()
                .any(|e| !e.reported && (e.unknown_tail || e.loss.expired_events > 0))
        {
            return None;
        }
        let report = Report {
            version: 2,
            original: candidate.map(|s| Box::new(s.latest.clone())),
            terminated: candidate.is_some_and(|s| s.terminated),
            start: candidate.and_then(|s| {
                if s.latest.payload.evidence.is_none() {
                    s.start.clone()
                } else {
                    None
                }
            }),
            checkpoint: candidate.and_then(|s| {
                s.checkpoint.clone().filter(|point| {
                    s.latest
                        .payload
                        .playback
                        .as_ref()
                        .is_some_and(|p| point.position_frames >= p.position_frames)
                })
            }),
            loss: self.loss.clone(),
            executions: self
                .executions
                .iter()
                .find(|e| {
                    candidate.map_or(
                        !e.reported && (e.unknown_tail || e.loss.expired_events > 0),
                        |s| e.instance == s.latest.instance,
                    )
                })
                .cloned()
                .into_iter()
                .collect(),
        };
        let rec = client.next_native_event(FeedbackPayload {
            station_id: Some(client.station_id()),
            reporting: Some(report),
            ..FeedbackPayload::default()
        });
        if serde_json::to_vec(&rec).map_or(true, |v| v.len() > 20480) {
            self.loss.evicted_occurrences += 1;
            if let Some(s) = self.summaries.iter_mut().find(|s| s.dirty) {
                s.dirty = false;
            }
            return None;
        }
        self.pending.push(rec.clone());
        Some(rec)
    }
    fn ack(&mut self, id: &str) {
        let Some(record) = self.pending.iter().find(|r| r.event_id == id).cloned() else {
            return;
        };
        self.pending.retain(|r| r.event_id != id);
        self.last_ack = Some(now_ms());
        let original = record
            .payload
            .reporting
            .as_ref()
            .and_then(|r| r.original.as_deref())
            .unwrap_or(&record);
        if let Some(s) = self
            .summaries
            .iter_mut()
            .find(|s| s.latest.event_id == original.event_id)
        {
            s.dirty = false;
            s.last_report_ms = now_ms();
            if let Some(p) = record
                .payload
                .reporting
                .as_ref()
                .and_then(|r| r.checkpoint.as_ref())
            {
                s.reported_position = p.position_frames;
            }
        }
        self.summaries.retain(|s| {
            !(s.latest.event_id == original.event_id && (closed(&s.latest) || s.terminated))
        });
        if let Some(report) = &record.payload.reporting {
            self.loss_acked = report.loss.unadmitted_events
                + report.loss.expired_events
                + report.loss.capacity_compactions
                + report.loss.evicted_occurrences
                + u64::from(report.loss.unknown_older_history);
            for note in &report.executions {
                if let Some(e) = self.executions.iter_mut().find(|e| {
                    e.instance == note.instance
                        && e.last_durable_sequence <= note.last_durable_sequence
                }) {
                    e.reported = true;
                }
            }
        }
    }
}
#[derive(Debug, Default)]
struct Shared {
    lost: AtomicU64,
    first: AtomicU64,
    last: AtomicU64,
    stopping: AtomicBool,
    recovered: AtomicBool,
    previous: std::sync::Mutex<Option<String>>,
}
#[derive(Debug)]
struct Delivery {
    record: PendingFeedback,
    deadline: std::time::Instant,
}
#[derive(Debug)]
enum Command {
    Next(tokio::sync::oneshot::Sender<Option<Delivery>>),
    Ack(String),
    Finish(tokio::sync::oneshot::Sender<()>),
}
#[derive(Debug, Clone)]
pub struct Reporter {
    events: mpsc::SyncSender<PendingFeedback>,
    commands: mpsc::SyncSender<Command>,
    shared: Arc<Shared>,
}
impl Reporter {
    pub fn offer(&self, record: PendingFeedback) -> bool {
        let seq = sequence(&record.event_id);
        let fits = serde_json::to_vec(&record.payload).is_ok_and(|v| v.len() <= 16384);
        if fits && self.events.try_send(record).is_ok() {
            true
        } else {
            self.shared
                .first
                .compare_exchange(0, seq, Ordering::Relaxed, Ordering::Relaxed)
                .ok();
            self.shared.last.store(seq, Ordering::Relaxed);
            self.shared.lost.fetch_add(1, Ordering::Release);
            false
        }
    }
    pub fn previous(&self) -> Option<String> {
        self.shared.previous.lock().unwrap().clone()
    }
    pub fn recovered(&self) -> bool {
        self.shared.recovered.load(Ordering::Acquire)
    }
    pub async fn finish(&self) {
        let (tx, rx) = tokio::sync::oneshot::channel();
        if self.commands.try_send(Command::Finish(tx)).is_ok() {
            let _ = tokio::time::timeout(Duration::from_secs(1), rx).await;
        }
        for _ in 0..8 {
            tokio::time::sleep(Duration::from_millis(100)).await;
        }
        self.shared.stopping.store(true, Ordering::Release);
    }
    pub fn start(
        client: CallbackClient,
        dir: Option<PathBuf>,
        control: Arc<ControlSignals>,
    ) -> Self {
        let (events, rx) = mpsc::sync_channel(MAX_PENDING);
        let (commands, cmds) = mpsc::sync_channel(8);
        let shared = Arc::new(Shared::default());
        let result = Self {
            events,
            commands,
            shared: shared.clone(),
        };
        let disk_client = client.clone();
        let disk_shared = shared.clone();
        std::thread::Builder::new()
            .name("playback-feedback-disk".into())
            .spawn(move || {
                let mut loaded = false;
                let mut state = State::default();
                let mut durable = false;
                let mut errors = 0;
                let mut checkpoint_at = std::time::Instant::now();
                let mut report_at = std::time::Instant::now();
                let mut finished = false;
                let mut spool_lock: Option<std::fs::File> = None;
                let mut deadlines = std::collections::HashMap::<String, std::time::Instant>::new();
                let mut last_durable_sequence = 0;
                while !disk_shared.stopping.load(Ordering::Acquire) {
                    if !loaded {
                        if let Some(dir) = dir.as_ref() {
                            if spool_lock.is_none() {
                                let lock = (|| -> Result<std::fs::File, String> {
                                    std::fs::create_dir_all(dir).map_err(|e| e.to_string())?;
                                    let mut opts = std::fs::OpenOptions::new();
                                    opts.write(true).create(true);
                                    #[cfg(unix)]
                                    {
                                        use std::os::unix::fs::OpenOptionsExt;
                                        opts.mode(0o600);
                                    }
                                    let file = opts
                                        .open(dir.join("reporting-v2.lock"))
                                        .map_err(|e| e.to_string())?;
                                    file.try_lock().map_err(|e| e.to_string())?;
                                    Ok(file)
                                })();
                                match lock {
                                    Ok(file) => spool_lock = Some(file),
                                    Err(error) => {
                                        control.feedback.lock().unwrap().error = Some(format!(
                                            "exclusive feedback owner unavailable: {error}"
                                        ));
                                        std::thread::sleep(Duration::from_millis(250));
                                        continue;
                                    }
                                }
                            }
                        }
                        match State::load(dir.as_ref()) {
                            Ok(mut s) => {
                                if s.station_id
                                    .is_some_and(|id| id != disk_client.station_id())
                                {
                                    control.feedback.lock().unwrap().error =
                                        Some("feedback state belongs to another station".into());
                                    std::thread::sleep(Duration::from_millis(250));
                                    continue;
                                }
                                s.station_id = Some(disk_client.station_id());
                                *disk_shared.previous.lock().unwrap() =
                                    s.executions.last().map(|e| e.instance.clone());
                                s.begin(disk_client.instance_id());
                                state = s;
                                loaded = true;
                            }
                            Err(error) => {
                                errors += 1;
                                let mut diag = control.feedback.lock().unwrap();
                                diag.error = Some(error);
                                diag.storage_failures = errors;
                                drop(diag);
                                std::thread::sleep(Duration::from_millis(250));
                                continue;
                            }
                        }
                    }
                    let mut dirty = !durable;
                    let mut finish_reply = None;
                    let mut next_reply = None;
                    if let Ok(cmd) = cmds.try_recv() {
                        match cmd {
                            Command::Next(tx) => {
                                let before = (state.pending.len(), state.loss.expired_events);
                                next_reply = Some((tx, state.next(&disk_client)));
                                dirty |= before != (state.pending.len(), state.loss.expired_events);
                            }
                            Command::Ack(id) => {
                                state.ack(&id);
                                dirty = true;
                            }
                            Command::Finish(tx) => {
                                finished = true;
                                finish_reply = Some(tx);
                                dirty = true;
                            }
                        }
                    }
                    match rx.recv_timeout(Duration::from_millis(20)) {
                        Ok(event) => {
                            state.add(event);
                            dirty = true;
                        }
                        Err(mpsc::RecvTimeoutError::Disconnected) => break,
                        Err(_) => {}
                    }
                    while let Ok(event) = rx.try_recv() {
                        state.add(event);
                        dirty = true;
                    }
                    // Creation-time expiry survives restart; monotonic deadlines also bound each live-process retry.
                    let wall = now_ms();
                    let monotonic = std::time::Instant::now();
                    for record in &state.pending {
                        deadlines.entry(record.event_id.clone()).or_insert_with(|| {
                            monotonic
                                + Duration::from_millis(
                                    RETRY_LIFETIME_MS
                                        .saturating_sub(wall.saturating_sub(record.issued_ms())),
                                )
                        });
                    }
                    let pending = std::mem::take(&mut state.pending);
                    for record in pending {
                        if deadlines
                            .get(&record.event_id)
                            .is_some_and(|deadline| *deadline <= monotonic)
                        {
                            state.expire_record(&record);
                            dirty = true;
                        } else {
                            state.pending.push(record);
                        }
                    }
                    deadlines.retain(|id, _| state.pending.iter().any(|r| &r.event_id == id));
                    let lost = disk_shared.lost.load(Ordering::Acquire);
                    if lost != state.loss.unadmitted_events {
                        state.loss.unadmitted_events = lost;
                        state.loss.range(disk_shared.first.load(Ordering::Relaxed));
                        state.loss.range(disk_shared.last.load(Ordering::Relaxed));
                        dirty = true;
                    }
                    if checkpoint_at.elapsed() >= Duration::from_secs(1) {
                        let snap = control.playback.lock().unwrap().clone();
                        let active_ids = snap
                            .active
                            .iter()
                            .map(|p| p.occurrence_id.clone())
                            .collect::<Vec<_>>();
                        for p in snap.active {
                            if let Some(s) = state.summaries.iter_mut().find(|s| {
                                s.latest
                                    .payload
                                    .playback
                                    .as_ref()
                                    .is_some_and(|q| q.occurrence_id == p.occurrence_id)
                            }) {
                                s.checkpoint = Some(Checkpoint {
                                    source_active: true,
                                    position: p.into(),
                                    observed_at_ms: snap.observed_at_ms,
                                    output_frame: snap.output_frames,
                                });
                                dirty = true;
                            }
                        }
                        if snap.engine_instance == disk_client.instance_id() {
                            for summary in &mut state.summaries {
                                if summary.latest.instance != disk_client.instance_id()
                                    || closed(&summary.latest)
                                    || summary.terminated
                                {
                                    continue;
                                }
                                let Some(event) = summary.latest.payload.playback.as_ref() else {
                                    continue;
                                };
                                if !active_ids.contains(&event.occurrence_id)
                                    && snap.output_frames > event.output_frame
                                {
                                    if let Some(position) = snap
                                        .completed
                                        .iter()
                                        .find(|p| p.occurrence_id == event.occurrence_id)
                                    {
                                        let end = position.segment_start_output_frame
                                            + position.position_frames.saturating_sub(
                                                position.segment_start_position_frames,
                                            );
                                        summary.checkpoint = Some(Checkpoint {
                                            position: position.clone().into(),
                                            source_active: false,
                                            observed_at_ms: snap.observed_at_ms,
                                            output_frame: end,
                                        });
                                    }
                                    summary.terminated = true;
                                    summary.dirty = true;
                                    dirty = true;
                                }
                            }
                        }
                        checkpoint_at = std::time::Instant::now();
                    }
                    if report_at.elapsed() >= Duration::from_secs(10) {
                        for summary in &mut state.summaries {
                            if summary
                                .checkpoint
                                .as_ref()
                                .is_some_and(|p| p.position_frames > summary.reported_position)
                            {
                                summary.dirty = true;
                                dirty = true;
                            }
                        }
                        report_at = std::time::Instant::now();
                    }
                    if finished {
                        for e in &mut state.executions {
                            if e.instance == disk_client.instance_id() {
                                e.clean = true;
                            }
                        }
                        for s in &mut state.summaries {
                            if s.latest.instance == disk_client.instance_id() && !closed(&s.latest)
                            {
                                s.terminated = true;
                                s.dirty = true;
                            }
                        }
                    }
                    if dirty {
                        match state.save(dir.as_ref()) {
                            Ok(()) => {
                                durable = true;
                                last_durable_sequence = state
                                    .executions
                                    .last()
                                    .map_or(0, |e| e.last_durable_sequence);
                                control.feedback.lock().unwrap().error = None;
                            }
                            Err(error) => {
                                durable = false;
                                errors += 1;
                                control.feedback.lock().unwrap().error = Some(error);
                            }
                        }
                    }
                    disk_shared.recovered.store(
                        durable && !state.needs_recovery(disk_client.instance_id()),
                        Ordering::Release,
                    );
                    {
                        let mut diag = control.feedback.lock().unwrap();
                        diag.initialized = loaded;
                        diag.durable = durable && dir.is_some();
                        diag.recovery_pending = !disk_shared.recovered.load(Ordering::Acquire);
                        diag.pending_events = state.pending.len();
                        diag.retained_occurrences = state.summaries.len();
                        diag.oldest_pending_ms = state.pending.first().map(|r| r.issued_ms());
                        diag.last_acknowledged_ms = state.last_ack;
                        diag.last_durable_sequence = last_durable_sequence;
                        diag.unadmitted_events = state.loss.unadmitted_events;
                        diag.expired_events = state.loss.expired_events;
                        diag.capacity_compactions = state.loss.capacity_compactions;
                        diag.evicted_occurrences = state.loss.evicted_occurrences;
                        diag.storage_failures = errors;
                    }
                    if let Some((tx, record)) = next_reply {
                        let delivery = if durable {
                            record.and_then(|record| {
                                if !state.pending.iter().any(|r| r.event_id == record.event_id) {
                                    return None;
                                }
                                deadlines
                                    .get(&record.event_id)
                                    .copied()
                                    .filter(|deadline| *deadline > std::time::Instant::now())
                                    .map(|deadline| Delivery { record, deadline })
                            })
                        } else {
                            None
                        };
                        let _ = tx.send(delivery);
                    }
                    if let Some(tx) = finish_reply {
                        let _ = tx.send(());
                    }
                }
            })
            .expect("native feedback owner thread");
        let network = result.clone();
        tokio::spawn(async move {
            let mut failures = 0u64;
            while !shared.stopping.load(Ordering::Acquire) {
                let (tx, rx) = tokio::sync::oneshot::channel();
                if network.commands.try_send(Command::Next(tx)).is_ok() {
                    if let Ok(Ok(Some(delivery))) =
                        tokio::time::timeout(Duration::from_secs(1), rx).await
                    {
                        let record = delivery.record;
                        if tokio::time::timeout(
                            delivery
                                .deadline
                                .saturating_duration_since(std::time::Instant::now()),
                            client.call_feedback(&record),
                        )
                        .await
                            == Ok(Ok(true))
                        {
                            let _ = network.commands.try_send(Command::Ack(record.event_id));
                            failures = 0;
                        } else {
                            failures = failures.saturating_add(1);
                        }
                    }
                }
                tokio::time::sleep(Duration::from_millis(if failures == 0 {
                    100
                } else {
                    (250 * failures).min(5000)
                }))
                .await;
            }
        });
        result
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn client() -> CallbackClient {
        CallbackClient::new(&crate::config::CallbacksConfig {
            base_url: "http://127.0.0.1:9".into(),
            api_key: "private-test".into(),
            station_id: 1,
            feedback_spool_dir: None,
        })
    }
    fn event(c: &CallbackClient, seq: u64, occ: u64, kind: &str) -> PendingFeedback {
        c.feedback_event(
            seq,
            FeedbackPayload {
                station_id: Some(1),
                title: Some("same title".into()),
                media_id: Some("1".into()),
                playback: Some(PlaybackEvent {
                    version: 2,
                    occurrence_id: format!("{}:{occ}", c.instance_id()),
                    kind: kind.into(),
                    source: "autodj".into(),
                    sample_rate: 44100,
                    output_frame: if kind == "started" { 0 } else { 10 },
                    position_frames: if kind == "started" { 0 } else { 10 },
                    duration_frames: Some(10),
                    cue_in_frames: 0,
                    observed_at_ms: now_ms(),
                }),
                ..FeedbackPayload::default()
            },
        )
    }
    #[test]
    fn expiration_compacts_evidence_instead_of_claiming_delivery() {
        let c = client();
        let mut s = State {
            version: 2,
            ..State::default()
        };
        s.begin(c.instance_id());
        let start = event(&c, 1, 1, "started");
        let end = event(&c, 2, 1, "completed");
        s.add(start.clone());
        s.add(end.clone());
        s.expire(now_ms() + RETRY_LIFETIME_MS + 1);
        assert_eq!(s.pending.len(), 0);
        assert_eq!(s.loss.expired_events, 2);
        assert_eq!(s.loss.first_sequence, 1);
        assert_eq!(s.loss.last_sequence, 2);
        assert_eq!(s.summaries.len(), 1);
        assert_eq!(
            s.summaries[0].start.as_ref().unwrap().event_id,
            start.event_id
        );
        assert_eq!(s.last_ack, None);
        let report = s.next(&c).unwrap();
        assert_ne!(report.event_id, end.event_id);
        let body = report.payload.reporting.as_ref().unwrap();
        assert_eq!(body.original.as_ref().unwrap().event_id, end.event_id);
        assert!(body.original.as_ref().unwrap().payload.evidence.is_some());
        s.ack(&report.event_id);
        assert!(s.summaries.is_empty());
    }
    #[test]
    fn full_pending_queue_preserves_bounded_occurrence_summaries_and_eviction_marker() {
        let c = client();
        let mut s = State {
            version: 2,
            ..State::default()
        };
        s.begin(c.instance_id());
        for n in 1..=600 {
            s.add(event(&c, n * 2 - 1, n, "started"));
            s.add(event(&c, n * 2, n, "completed"));
        }
        assert_eq!(s.pending.len(), 64);
        assert_eq!(s.summaries.len(), 512);
        assert_eq!(s.loss.capacity_compactions, 1136);
        assert_eq!(s.loss.first_sequence, 65);
        assert_eq!(s.loss.last_sequence, 1200);
        assert_eq!(s.loss.evicted_occurrences, 88);
        assert!(serde_json::to_vec(&s).unwrap().len() < MAX_STATE_BYTES);
    }
    #[test]
    fn restart_marks_unknown_tail_and_open_occurrence_without_fabricating_end() {
        let c = client();
        let mut s = State {
            version: 2,
            ..State::default()
        };
        s.begin(c.instance_id());
        let r = event(&c, 1, 1, "started");
        s.add(r.clone());
        s.ack(&r.event_id);
        let old = c.instance_id().to_owned();
        let next = client();
        s.begin(next.instance_id());
        assert!(s.needs_recovery(next.instance_id()));
        assert!(
            s.executions
                .iter()
                .find(|e| e.instance == old)
                .unwrap()
                .unknown_tail
        );
        assert!(s.summaries[0].terminated);
        assert_eq!(
            s.summaries[0]
                .latest
                .payload
                .playback
                .as_ref()
                .unwrap()
                .kind,
            "started"
        );
    }
    #[test]
    fn legacy_import_payload_is_not_changed_under_an_existing_receipt_identity() {
        let c = client();
        let mut r = event(&c, 1, 1, "started");
        r.payload.playback.as_mut().unwrap().version = 1;
        r.payload.station_id = None;
        let before = serde_json::to_vec(&r.payload).unwrap();
        let mut s = State::default();
        s.add(r);
        assert_eq!(serde_json::to_vec(&s.pending[0].payload).unwrap(), before);
    }
    #[test]
    fn producer_is_nonblocking_while_disk_owner_is_not_consuming() {
        let (tx, _rx) = mpsc::sync_channel(MAX_PENDING);
        let (cmd, _) = mpsc::sync_channel(8);
        let shared = Arc::new(Shared::default());
        let reporter = Reporter {
            events: tx,
            commands: cmd,
            shared,
        };
        let c = client();
        for n in 1..=64 {
            assert!(reporter.offer(event(&c, n, n, "started")));
        }
        assert!(!reporter.offer(event(&c, 65, 65, "started")));
        assert_eq!(reporter.shared.lost.load(Ordering::Acquire), 1);
        assert_eq!(reporter.shared.first.load(Ordering::Relaxed), 65);
        assert_eq!(reporter.shared.last.load(Ordering::Relaxed), 65);
    }
    #[test]
    fn atomic_state_round_trip_does_not_remove_retained_evidence() {
        let dir =
            std::env::temp_dir().join(format!("m8-journal-{}-{}", std::process::id(), now_ms()));
        let mut s = State::load(Some(&dir)).unwrap();
        let c = client();
        s.begin(c.instance_id());
        s.add(event(&c, 1, 1, "started"));
        s.save(Some(&dir)).unwrap();
        let recovered = State::load(Some(&dir)).unwrap();
        assert_eq!(recovered.summaries.len(), 1);
        assert_eq!(recovered.pending.len(), 1);
        std::fs::remove_dir_all(dir).unwrap();
    }
    #[test]
    fn stale_checkpoint_is_not_sent_ahead_of_newer_terminal_evidence() {
        let c = client();
        let mut s = State {
            version: 2,
            ..State::default()
        };
        s.begin(c.instance_id());
        s.add(event(&c, 1, 1, "started"));
        s.add(event(&c, 2, 1, "completed"));
        let metadata = crate::prepare::TrackMetadata::default();
        s.summaries[0].checkpoint = Some(Checkpoint {
            source_active: true,
            position: Position {
                occurrence_id: format!("{}:1", c.instance_id()),
                metadata,
                source: "autodj".into(),
                start_output_frame: 0,
                start_observed_at_ms: now_ms(),
                segment_start_output_frame: 0,
                segment_start_position_frames: 0,
                position_frames: 5,
                duration_frames: Some(10),
                cue_in_frames: 0,
            }
            .into(),
            observed_at_ms: now_ms(),
            output_frame: 5,
        });
        s.expire(now_ms() + RETRY_LIFETIME_MS + 1);
        let r = s.next(&c).unwrap();
        assert!(r.payload.reporting.unwrap().checkpoint.is_none());
    }
    #[test]
    fn io_failure_preserves_prior_snapshot_until_atomic_restore() {
        let dir = std::env::temp_dir().join(format!("m8-io-{}-{}", std::process::id(), now_ms()));
        let mut s = State::load(Some(&dir)).unwrap();
        let c = client();
        s.begin(c.instance_id());
        s.add(event(&c, 1, 1, "started"));
        s.save(Some(&dir)).unwrap();
        std::fs::create_dir(dir.join("reporting-v2.tmp")).unwrap();
        s.add(event(&c, 2, 1, "completed"));
        assert!(s.save(Some(&dir)).is_err());
        assert_eq!(State::load(Some(&dir)).unwrap().pending.len(), 1);
        std::fs::remove_dir(dir.join("reporting-v2.tmp")).unwrap();
        s.save(Some(&dir)).unwrap();
        assert_eq!(State::load(Some(&dir)).unwrap().pending.len(), 2);
        std::fs::remove_dir_all(dir).unwrap();
    }
    #[test]
    fn oversized_and_corrupt_persistence_are_not_silently_discarded() {
        let dir = std::env::temp_dir().join(format!("m8-size-{}-{}", std::process::id(), now_ms()));
        std::fs::create_dir(&dir).unwrap();
        let f = std::fs::File::create(dir.join("reporting-v2.json")).unwrap();
        f.set_len(MAX_STATE_BYTES as u64 + 1).unwrap();
        assert!(State::load(Some(&dir)).is_err());
        std::fs::write(dir.join("reporting-v2.json"), b"broken state").unwrap();
        assert!(State::load(Some(&dir)).is_err());
        assert_eq!(
            std::fs::read(dir.join("reporting-v2.json")).unwrap(),
            b"broken state"
        );
        std::fs::remove_dir_all(dir).unwrap();
    }
    #[test]
    fn exclusive_owner_lock_prevents_two_writers() {
        let p = std::env::temp_dir().join(format!("m8-lock-{}-{}", std::process::id(), now_ms()));
        let a = std::fs::OpenOptions::new()
            .create_new(true)
            .write(true)
            .open(&p)
            .unwrap();
        a.try_lock().unwrap();
        let b = std::fs::OpenOptions::new().write(true).open(&p).unwrap();
        assert!(b.try_lock().is_err());
        drop(a);
        b.try_lock().unwrap();
        std::fs::remove_file(p).unwrap();
    }
    #[test]
    fn restarted_expiry_keeps_sequence_ranges_in_the_original_execution() {
        let c = client();
        let mut s = State {
            version: 2,
            ..State::default()
        };
        s.begin(c.instance_id());
        s.add(event(&c, 7, 1, "started"));
        let next = client();
        s.begin(next.instance_id());
        s.expire(now_ms() + RETRY_LIFETIME_MS + 1);
        assert_eq!(s.loss.expired_events, 0);
        let old = s
            .executions
            .iter()
            .find(|e| e.instance == c.instance_id())
            .unwrap();
        assert_eq!(old.loss.expired_events, 1);
        assert_eq!(old.loss.first_sequence, 7);
        assert_eq!(old.loss.instance, c.instance_id());
    }
    #[test]
    fn checkpoint_does_not_duplicate_unneeded_media_metadata() {
        let c = client();
        let mut metadata = crate::prepare::TrackMetadata::default();
        metadata.title = Some("x".repeat(16000));
        let point = Checkpoint {
            source_active: true,
            position: Position {
                occurrence_id: format!("{}:1", c.instance_id()),
                metadata,
                source: "autodj".into(),
                start_output_frame: 0,
                start_observed_at_ms: now_ms(),
                segment_start_output_frame: 0,
                segment_start_position_frames: 0,
                position_frames: 100,
                duration_frames: Some(1000),
                cue_in_frames: 0,
            }
            .into(),
            observed_at_ms: now_ms(),
            output_frame: 100,
        };
        assert!(
            serde_json::to_vec(&point).unwrap().len() < 1024,
            "checkpoint redundantly retained source metadata"
        );
    }
}
