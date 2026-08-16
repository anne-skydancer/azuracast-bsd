<template>
    <audio
        v-if="isPlaying"
        ref="$audio"
        :title="current.title ?? undefined"
    />
</template>

<script setup lang="ts">
import { isString } from "es-toolkit/compat";
import Hls from "hls.js";
import { storeToRefs } from "pinia";
import {
    nextTick,
    onMounted,
    onScopeDispose,
    ref,
    useTemplateRef,
    watch,
} from "vue";
import { usePlayerStore } from "~/functions/usePlayerStore.ts";

const playerStore = usePlayerStore();
const { logVolume, isMuted, isPlaying, current, duration, progress } =
    storeToRefs(playerStore);
const { stop: storeStop, setIsPlaying, setPlayPosition } = playerStore;

const $audio = useTemplateRef("$audio");

const hls = ref<Hls | null>(null);
const bc = ref<BroadcastChannel | null>(null);

watch(logVolume, (newVol) => {
    if ($audio.value !== null) {
        $audio.value.volume = newVol;
    }
});

watch(isMuted, (newMuted) => {
    if ($audio.value !== null) {
        $audio.value.muted = newMuted;
    }
});

/*
 * Pre-generated now-playing payloads (the static JSON and Centrifugo SSE
 * pushes the public player consumes) bake stream URLs in with the system
 * base URL's scheme at generation time. When the page itself is served over
 * HTTPS but the payload says http://, browsers hard-block hls.js's
 * manifest/segment XHRs as active mixed content, so HLS dies silently on
 * the public page -- while plain <audio> mounts keep playing, because
 * browsers auto-upgrade media-element URLs. (The admin profile panel never
 * hits this: its URLs resolve during the HTTPS API request itself.) Mirror
 * the browser's own auto-upgrade here, but only for the host that served
 * this page -- its reverse proxy demonstrably speaks HTTPS, whereas foreign
 * hosts (e.g. remote relays) get no such guarantee and are left untouched.
 */
const upgradeInsecureStreamUrl = (url: string): string => {
    if (window.location.protocol !== "https:") {
        return url;
    }

    try {
        const parsed = new URL(url, window.location.href);
        if (
            parsed.protocol === "http:" &&
            parsed.hostname === window.location.hostname
        ) {
            parsed.protocol = "https:";
            return parsed.toString();
        }
    } catch {
        // Not parseable as a URL: hand it to the media stack unchanged.
    }

    return url;
};

const stop = () => {
    if ($audio.value !== null) {
        $audio.value.pause();
        $audio.value.src = "";
    }

    if (hls.value !== null) {
        hls.value.destroy();
        hls.value = null;
    }

    setIsPlaying(false);
};

const play = () => {
    if (isPlaying.value) {
        stop();
        void nextTick(() => {
            play();
        });
        return;
    }

    isPlaying.value = true;

    void nextTick(() => {
        if (!$audio.value) {
            return;
        }

        // Handle audio errors.
        $audio.value.onerror = (e: string | Event) => {
            if (isString(e)) {
                return;
            }

            const eventTarget = e.target as HTMLAudioElement;

            if (
                eventTarget.error?.code === MediaError.MEDIA_ERR_NETWORK &&
                $audio.value?.src
            ) {
                console.log(
                    "Network interrupted stream. Automatically reconnecting shortly...",
                );
                setTimeout(() => {
                    play();
                }, 5000);
            }
        };

        $audio.value.onended = () => {
            stop();
        };

        $audio.value.ontimeupdate = () => {
            const audioDuration = $audio.value?.duration ?? 0;

            setPlayPosition(
                audioDuration !== Infinity && !Number.isNaN(audioDuration)
                    ? audioDuration
                    : 0,
                $audio.value?.currentTime ?? 0,
            );
        };

        $audio.value.volume = logVolume.value;
        $audio.value.muted = isMuted.value;

        if (current.value.url !== null) {
            const streamUrl = upgradeInsecureStreamUrl(current.value.url);

            if (current.value.isHls) {
                // HLS playback support
                if (Hls.isSupported()) {
                    hls.value = new Hls();
                    hls.value.loadSource(streamUrl);
                    hls.value.attachMedia($audio.value);
                } else if (
                    $audio.value.canPlayType("application/vnd.apple.mpegurl")
                ) {
                    $audio.value.src = streamUrl;
                } else {
                    console.log("Your browser does not support HLS.");
                }
            } else {
                // Standard streams
                $audio.value.src = streamUrl;

                // Firefox caches the downloaded stream, this causes playback issues.
                // Giving the browser a new url on each start bypasses the old cache/buffer
                if (navigator.userAgent.includes("Firefox")) {
                    $audio.value.src += `?refresh=${Date.now()}`;
                }
            }
        }

        $audio.value.load();
        $audio.value.play();

        if (bc.value) {
            bc.value.postMessage("played");
        }
    });
};

watch(progress, (newProgress) => {
    if (newProgress.isSeek && $audio.value !== null) {
        $audio.value.currentTime =
            (newProgress.position / 100) * duration.value;
    }
});

watch(current, (newCurrent) => {
    if (newCurrent.url === null) {
        stop();
    } else {
        play();
    }
});

onMounted(() => {
    // Allow pausing from the mobile metadata update.
    if ("mediaSession" in navigator) {
        navigator.mediaSession.setActionHandler("pause", () => {
            storeStop();
        });
    }

    if ("BroadcastChannel" in window) {
        bc.value = new BroadcastChannel("audio_player");
        bc.value.addEventListener(
            "message",
            () => {
                storeStop();
            },
            { passive: true },
        );
    }
});

onScopeDispose(() => {
    if (bc.value) {
        bc.value.close();
    }
});
</script>
