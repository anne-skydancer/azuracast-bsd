//! M7: integer output-frame timeline. Publication describes committed PCM, not preparation.
use crate::prepare::TrackMetadata;
use serde::{Deserialize, Serialize};

pub fn frame_duration(frames: u64, rate: u32) -> std::time::Duration {
    assert!(rate > 0);
    std::time::Duration::new(
        frames / rate as u64,
        ((frames % rate as u64) as u128 * 1_000_000_000 / rate as u128) as u32,
    )
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PlaybackEvent {
    pub version: u8,
    pub occurrence_id: String,
    pub kind: String,
    pub source: String,
    pub sample_rate: u32,
    pub output_frame: u64,
    pub position_frames: u64,
    pub duration_frames: Option<u64>,
    pub cue_in_frames: u64,
    pub observed_at_ms: u64,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Position {
    pub occurrence_id: String,
    pub metadata: TrackMetadata,
    pub source: String,
    pub start_output_frame: u64,
    pub start_observed_at_ms: u64,
    pub segment_start_output_frame: u64,
    pub segment_start_position_frames: u64,
    pub position_frames: u64,
    pub duration_frames: Option<u64>,
    pub cue_in_frames: u64,
}
#[derive(Debug, Clone, Serialize)]
pub struct Snapshot {
    pub version: u8,
    pub engine_instance: String,
    pub sample_rate: u32,
    pub channels: u16,
    pub output_frames: u64,
    pub observed_at_ms: u64,
    pub active: Vec<Position>,
    pub completed: Vec<Position>,
}
impl Default for Snapshot {
    fn default() -> Self {
        Self {
            version: 1,
            engine_instance: String::new(),
            sample_rate: 44100,
            channels: 2,
            output_frames: 0,
            observed_at_ms: 0,
            active: vec![],
            completed: vec![],
        }
    }
}
#[derive(Debug, Clone)]
pub struct Region {
    pub position: Position,
    pub begins: u64,
    pub ends: u64,
    pub from_position: u64,
}
impl Snapshot {
    /// A frame assigned to a source counts even when that source's PCM is silent.
    /// Fade gain-zero frames are excluded by the region's support boundary.
    pub fn commit(
        &mut self,
        frames: u64,
        regions: &[Region],
    ) -> Vec<(TrackMetadata, PlaybackEvent)> {
        let begin = self.output_frames;
        let end = begin.checked_add(frames).expect("output frame overflow");
        let now = crate::feedback_store::now_ms();
        let mut active = vec![];
        let mut events = vec![];
        let event = |p: &Position, kind: &str, frame: u64| {
            (
                p.metadata.clone(),
                PlaybackEvent {
                    version: 1,
                    occurrence_id: p.occurrence_id.clone(),
                    kind: kind.into(),
                    source: p.source.clone(),
                    sample_rate: self.sample_rate,
                    output_frame: frame,
                    position_frames: p.position_frames,
                    duration_frames: p.duration_frames,
                    cue_in_frames: p.cue_in_frames,
                    observed_at_ms: now,
                },
            )
        };
        let mut ended_ids = vec![];
        for region in regions {
            if end <= region.begins || begin >= region.ends {
                continue;
            }
            let mut p = region.position.clone();
            let prior = self
                .active
                .iter()
                .find(|old| old.occurrence_id == p.occurrence_id);
            let completed = self
                .completed
                .iter()
                .find(|old| old.occurrence_id == p.occurrence_id);
            if let Some(old) = prior.or(completed) {
                p.start_output_frame = old.start_output_frame;
                p.start_observed_at_ms = old.start_observed_at_ms;
            } else {
                p.start_output_frame = begin.max(region.begins);
                p.start_observed_at_ms = now;
            }
            p.position_frames = region.from_position + begin.max(region.begins) - region.begins;
            if prior.is_none() {
                events.push(event(
                    &p,
                    if completed.is_some() {
                        "resumed"
                    } else {
                        "started"
                    },
                    begin.max(region.begins),
                ));
            }
            p.position_frames = region.from_position + end.min(region.ends) - region.begins;
            if end >= region.ends {
                let kind = if p.duration_frames.is_some_and(|n| p.position_frames >= n) {
                    "completed"
                } else {
                    "interrupted"
                };
                events.push(event(&p, kind, region.ends));
                ended_ids.push(p.occurrence_id.clone());
                self.completed
                    .retain(|old| old.occurrence_id != p.occurrence_id);
                self.completed.push(p);
            } else {
                active.push(p);
            }
        }
        for old in &self.active {
            if !active.iter().any(|p| p.occurrence_id == old.occurrence_id)
                && !ended_ids.contains(&old.occurrence_id)
            {
                events.push(event(old, "interrupted", begin));
                self.completed.push(old.clone());
            }
        }
        self.completed
            .drain(..self.completed.len().saturating_sub(16));
        self.output_frames = end;
        self.observed_at_ms = now;
        self.active = active;
        events
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn simulated_seven_days_and_fractional_chunks_have_no_accumulated_rounding() {
        let frames = 604800u64 * 44100;
        assert_eq!(frame_duration(frames, 44100).as_secs(), 604800);
        for n in [1, 17, 4410, frames, u64::MAX / 2] {
            let d = frame_duration(n, 44100);
            assert_eq!(d.as_nanos(), n as u128 * 1_000_000_000 / 44100);
        }
    }
}

#[cfg(test)]
mod occurrence_tests {
    use super::*;
    fn region(id: &str, begins: u64, ends: u64, from: u64, total: u64) -> Region {
        Region {
            position: Position {
                occurrence_id: id.into(),
                metadata: TrackMetadata::default(),
                source: "autodj".into(),
                start_output_frame: begins,
                start_observed_at_ms: 0,
                segment_start_output_frame: begins,
                segment_start_position_frames: from,
                position_frames: from,
                duration_frames: Some(total),
                cue_in_frames: 17,
            },
            begins,
            ends,
            from_position: from,
        }
    }
    #[test]
    fn preparation_does_not_create_an_occurrence_and_overlap_positions_are_independent() {
        let mut s = Snapshot::default();
        let regions = vec![region("old", 0, 10, 0, 10), region("next", 6, 16, 0, 10)];
        let a = s.commit(6, &regions);
        assert_eq!(a.len(), 1);
        assert_eq!(a[0].1.kind, "started");
        assert_eq!(s.active.len(), 1);
        let a = s.commit(2, &regions);
        assert_eq!(a[0].1.occurrence_id, "next");
        assert_eq!(a[0].1.output_frame, 6);
        assert_eq!(
            s.active
                .iter()
                .map(|p| p.position_frames)
                .collect::<Vec<_>>(),
            vec![8, 2]
        );
        let a = s.commit(2, &regions);
        assert_eq!(a.len(), 1);
        assert_eq!(a[0].1.kind, "completed");
        assert_eq!(a[0].1.output_frame, 10);
        assert_eq!(s.active[0].occurrence_id, "next");
        assert_eq!(s.active[0].position_frames, 4);
    }
    #[test]
    fn transition_head_and_body_are_one_uninterrupted_occurrence() {
        let mut s = Snapshot::default();
        let a = s.commit(3, &[region("one", 0, 10, 0, 10)]);
        assert_eq!(a.len(), 1);
        let a = s.commit(7, &[region("one", 3, 10, 3, 10)]);
        assert_eq!(a.len(), 1);
        assert_eq!(a[0].1.kind, "completed");
        assert_eq!(s.completed[0].start_output_frame, 0);
        assert_eq!(s.completed[0].position_frames, 10);
    }
    #[test]
    fn skipped_prepared_track_never_gets_a_start_event() {
        let mut s = Snapshot::default();
        let a = s.commit(
            3,
            &[
                region("old", 0, 10, 0, 10),
                region("prepared", 8, 18, 0, 10),
            ],
        );
        assert!(a.iter().all(|(_, e)| e.occurrence_id != "prepared"));
        let a = s.commit(1, &[]);
        assert_eq!(a.len(), 1);
        assert_eq!(a[0].1.kind, "interrupted");
        assert_eq!(a[0].1.position_frames, 3);
    }
}
