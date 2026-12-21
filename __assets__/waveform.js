/**
 * 
 * @param {HTMLElement} element 
 * @param {string} name 
 * @param {any} detail 
 * @returns 
 */
const __emit = (element, name, detail) => {
    element.dispatchEvent(new CustomEvent(name, { detail }));
}

/**
 * @param {HTMLElement} element
 */
const __emit_time = (element, ws) => {
    const current = ws.getCurrentTime() || 0;
    const duration = ws.getDuration() || 0;
    __emit(element, "time_change", { current, duration });
}

globalThis.__waveforms = globalThis.__waveforms || {};

(() => {
    const host_id = "{HOST_ID}"
    const mount_id = "{MOUNT_ID}"
    const audio_url = "{AUDIO_URL}"
    const height = parseFloat('{HEIGHT}')
    const video_class = "{VIDEO_CLASS}"

    const position = {
        start: parseFloat('{START_SEC}'),
        end: parseFloat('{END_SEC}'),
    }

    /**
     * @type {HTMLVideoElement}
     */
    const video_prev = document.querySelector(video_class)

    const hostel = document.getElementById(host_id);
    const mountel = document.getElementById(mount_id);
    if (!hostel || !mountel || !window.WaveSurfer || !window.WaveSurfer.Regions) return;

    if (hostel._ws) {
        hostel._ws.destroy();
        hostel._ws = null;
        if (__waveforms[host_id]) {
            delete __waveforms[host_id]
        }
    }

    const regions = window.WaveSurfer.Regions.create();
    const ws = window.WaveSurfer.create({
        container: mountel,
        url: audio_url,
        height: height,
        waveColor: '#cbd0d6',
        progressColor: '#38bdf8',
        plugins: [regions],
    });

    hostel._ws = ws;

    regions.on('region-updated', (r) => {
        const detail = { start: r.start, end: r.end, final: false }
        hostel._region = detail;
        __emit(hostel, "trim_change", detail);
    });
    regions.on('region-update-end', (r) => {
        const detail = { start: r.start, end: r.end, final: true }
        hostel._region = detail;
        __emit(hostel, "trim_change", detail);
    });

    ws.on('play', () => {
        video_prev.currentTime = ((position.start || 0) + (ws.getCurrentTime() || 0));
        video_prev.play();
        __emit(hostel, "play_change", { playing: true });
    });
    ws.on('pause', () => {
        video_prev.pause();
        __emit(hostel, "play_change", { playing: false });
    });
    ws.on('finish', () => {
        video_prev.pause();
        __emit(hostel, "play_change", { playing: false });
    });

    ws.on('decode', (duration) => {
        const r = regions.addRegion({
            start: 0,
            end: duration,
            color: 'rgba(56, 189, 248, 0.22)',
            drag: true,
            resize: true,
        });
        const detail = { start: r.start, end: r.end, final: true }
        hostel._region = detail
        __emit(hostel, "trim_change", detail);
        __emit_time(hostel, ws);
        __emit(hostel, "ws_ready", { duration });
    });

    ws.on('timeupdate', (_) => {
        __emit_time(hostel, ws);
    });

    ws.on("error", (err) => console.error("WaveSurfer error:", err));

    const __pause_all = () => {
        for (const k in __waveforms || {}) {
            if (__waveforms[k]) __waveforms[k].pause();
        }
    }

    __waveforms[host_id] = {
        host: hostel,
        play: (pos) => {
            __pause_all();
            if (pos) ws.setTime(pos);
            ws.play();
        },
        play_trim: () => {
            __pause_all();
            ws.setTime(hostel._region.start);
            ws.play();
        },
        pause: () => {
            ws.pause();
        },
        speed: (rate, preservePitch = true) => {
            ws.setPlaybackRate(rate, preservePitch);
        },

    }
})();