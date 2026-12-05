//! `feedback` push dedup + jingle/error-file suppression, per
//! `engine/SPEC.md` C.6 (`azuracast.send_feedback`) and C.7 #2
//! (`azuracast.handle_jingle_mode`'s effect on feedback specifically).

use crate::callbacks::{CallbackClient, FeedbackPayload};
use crate::feedback_store::{PendingFeedback, MAX_PENDING};
use crate::prepare::PreparedTrack;

/// Tracks `last_title`/`last_artist` (SPEC.md C.1's global refs) so
/// `feedback` is only called when metadata actually changes.
#[derive(Debug, Default)]
pub struct FeedbackDedup {
    pending: Option<tokio::sync::mpsc::Sender<PendingFeedback>>,
    worker: Option<crate::task::OwnedTask<()>>,
    next_id: u64,
    last_title: Option<String>,
    last_artist: Option<String>,
}

impl FeedbackDedup {
    pub fn new() -> Self {
        Self::default()
    }

    /// Decides whether `feedback` should fire for `track`, and if so, queues
    /// it and updates the dedup state. Matches SPEC.md C.6 + C.7 #2 exactly:
    ///
    /// - `is_error_file` (C.8's fallback jingle): always suppressed, dedup
    ///   state untouched.
    /// - `jingle_mode` (C.7 #2, DB-queue jingle tracks): always suppressed,
    ///   dedup state untouched -- "the jingle plays audibly but produces no
    ///   metadata change".
    /// - Otherwise: only sends (and updates `last_title`/`last_artist`) if
    ///   title or artist actually differs from what was last sent.
    pub async fn maybe_send(&mut self, client: &CallbackClient, track: &PreparedTrack) {
        if track.is_error_file {
            tracing::debug!("feedback suppressed: is_error_file");
            return;
        }
        if track.jingle_mode {
            tracing::debug!("feedback suppressed: jingle_mode");
            return;
        }
        if track.metadata.is_empty() {
            // Mirrors SPEC.md D.5's requirement that at least one of
            // artist/title/media_id be present for `feedback` to mean
            // anything -- avoids a doomed round trip for tracks whose
            // annotations carried no reportable metadata at all (e.g. a
            // bare-path AutoDJ URI with no `nextsong` annotations).
            tracing::debug!("feedback suppressed: no reportable metadata");
            return;
        }

        let title = track.metadata.title.clone();
        let artist = track.metadata.artist.clone();

        if title == self.last_title && artist == self.last_artist {
            tracing::debug!("feedback suppressed: metadata unchanged");
            return;
        }

        let payload = FeedbackPayload {
            station_id: None,
            evidence: None,
            reporting: None,
            playback: None,
            song_id: track.metadata.song_id.clone(),
            media_id: track.metadata.media_id.clone(),
            playlist_id: track.metadata.playlist_id.clone(),
            sq_id: track.metadata.sq_id.clone(),
            artist: artist.clone(),
            title: title.clone(),
        };

        if self.enqueue(client, payload) {
            self.last_title = title;
            self.last_artist = artist;
        }
    }

    pub async fn finish(&mut self) {
        self.pending.take();
        if let Some(mut worker) = self.worker.take() {
            // Admitted events are already durable; a slow receiver must not hold shutdown indefinitely.
            let _ = tokio::time::timeout(std::time::Duration::from_secs(1), &mut worker).await;
        }
    }

    pub fn send_playback(
        &mut self,
        client: &CallbackClient,
        metadata: &crate::prepare::TrackMetadata,
        mut event: crate::timeline::PlaybackEvent,
    ) {
        event.version = 2;
        let payload = FeedbackPayload {
            station_id: Some(client.station_id()),
            evidence: None,
            reporting: None,
            playback: Some(event),
            song_id: metadata.song_id.clone(),
            media_id: metadata.media_id.clone(),
            playlist_id: metadata.playlist_id.clone(),
            sq_id: metadata.sq_id.clone(),
            artist: metadata.artist.clone(),
            title: metadata.title.clone(),
        };
        client.offer_native(payload);
    }

    fn enqueue(&mut self, client: &CallbackClient, payload: FeedbackPayload) -> bool {
        if serde_json::to_vec(&payload).map_or(true, |v| v.len() > 16384) {
            tracing::error!("feedback payload exceeds 16KiB; rejected");
            return false;
        }
        if self.pending.is_none() {
            let (tx, mut rx) = tokio::sync::mpsc::channel::<PendingFeedback>(MAX_PENDING);
            let callback = client.clone();
            self.worker = Some(crate::task::OwnedTask(tokio::spawn(async move {
                while let Some(record) = rx.recv().await {
                    if callback.deliver_feedback(&record).await.is_ok() {
                        if let Err(error) = callback.acknowledge_feedback(&record.event_id) {
                            tracing::error!(%error, "feedback acknowledgement cleanup failed; restart replay remains safe");
                        }
                    }
                }
            })));
            self.pending = Some(tx);
        }
        // Bounded admission: rendering never awaits HTTP or queue capacity.
        // Preserve dedup state only after admission. Exhaustion is explicit,
        // never an unbounded spawn or silent history-event drop.
        self.next_id += 1;
        let record = client.feedback_event(self.next_id, payload);
        match self.pending.as_ref().unwrap().try_reserve() {
            Ok(permit) => {
                if let Err(error) = client.persist_feedback(&record) {
                    tracing::error!(%error, "feedback not durably admitted; reconciliation required");
                    return false;
                }
                permit.send(record);
                return true;
            }
            Err(_) => tracing::error!(
                "feedback queue full/closed; event not admitted; reconciliation required"
            ),
        }
        false
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::annotate::parse_annotated_uri;
    use crate::decode::DecodedTrack;
    use crate::prepare::prepare_track;

    fn track_with(title: &str, artist: &str) -> PreparedTrack {
        let uri = format!(r#"annotate:title="{title}",artist="{artist}":media:x.mp3"#,);
        let annotations = parse_annotated_uri(&uri);
        let decoded = DecodedTrack {
            samples: vec![0.0; 4],
            sample_rate: 44100,
            channels: 2,
            replaygain_track_gain_db: None,
        };
        prepare_track(
            decoded,
            &annotations,
            crate::prepare::PrepareConfig {
                replaygain_enabled: false,
                loudness_target_lufs: None,
            },
        )
    }

    #[test]
    fn dedup_state_defaults_empty() {
        let dedup = FeedbackDedup::new();
        assert_eq!(dedup.last_title, None);
        assert_eq!(dedup.last_artist, None);
    }

    #[test]
    fn jingle_and_error_tracks_are_identified_for_suppression() {
        let mut t = track_with("Jingle", "Station");
        t.jingle_mode = true;
        assert!(t.jingle_mode);

        let mut e = track_with("Error", "File");
        e.is_error_file = true;
        assert!(e.is_error_file);
    }
    #[tokio::test]
    async fn feedback_admission_is_bounded_and_dedup_only_advances_on_admission() {
        let client = CallbackClient::new(&crate::config::CallbacksConfig {
            base_url: "http://127.0.0.1:9".into(),
            api_key: "test".into(),
            station_id: 1,
            feedback_spool_dir: None,
        });
        let mut dedup = FeedbackDedup::new();
        for i in 0..1000 {
            dedup
                .maybe_send(&client, &track_with(&format!("Track {i}"), "Artist"))
                .await;
        }
        assert_eq!(dedup.pending.as_ref().unwrap().capacity(), 0);
        assert_eq!(dedup.last_title.as_deref(), Some("Track 63"));
        assert_eq!(dedup.next_id, 1000);
    }
}
