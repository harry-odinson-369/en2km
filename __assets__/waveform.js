const REGION_FOCUS_COLOR = "rgba(250, 204, 21, 0.32)";   // Bright amber/gold fill
const REGION_INACTIVE_COLOR = "rgba(56, 189, 248, 0.32)"; // Dimmed slate-blue fill

/**
 * @typedef {Object} RegionSegment
 * @property {string} id
 * @property {number} start
 * @property {number} end
 * @property {number} speed
 */

/**
 * @typedef {Object} TranscribeData
 * @property {number} start_sec
 * @property {number} end_sec
 * @property {number} speed
 * @property {bool} focus_regions_mode
 * @property {RegionSegment[]} regions
 */

/**
 * @typedef {Object} WaveformOptions
 * @property {string} [host_id]
 * @property {string} [mount_id]
 * @property {string} [audio_url]
 * @property {number} [height]
 * @property {string} [video_class]
 * @property {TranscribeData | undefined} [data]
 */

/**
 * @typedef {Object} WaveformHelperOptions
 * @property {Waveform} [wf]
 */

class WaveformHelper {
    /**
     * 
     * @param {WaveformHelperOptions} [options] 
     */
    constructor({ wf } = {}) {
        this.wf = wf;
    }

    _update_region_label = (r) => {
        if (!r) return;
        const speed = this.wf.regions_speed[r.id] ?? 1.0;
        const rawDur = Math.max(0, (r.end || 0) - (r.start || 0));
        const finalDur = rawDur / speed;

        const badge = document.createElement("div");
        badge.textContent = `${finalDur.toFixed(2)}s • ${speed.toFixed(2)}x`;
        Object.assign(badge.style, {
            position: "absolute",
            top: "2px",
            left: "4px",
            padding: "1px 5px",
            borderRadius: "4px",
            background: "rgba(15, 23, 42, 0.85)",
            color: "#e2e8f0",
            fontSize: "10px",
            fontFamily: "monospace",
            lineHeight: "1.3",
            whiteSpace: "nowrap",
            pointerEvents: "none", // Lets you drag/click the region underneath smoothly
            userSelect: "none",
        });

        r.setOptions({ content: badge });
    }


    _get_merged_interval = () => {
        const intervals = this.wf.reg
            .getRegions()
            .filter((r) => typeof r.end === 'number' && r.end > r.start)
            .map((r) => ({ start: r.start, end: r.end }))
            .sort((a, b) => a.start - b.start);
        if (intervals.length === 0) return [];
        const merged = [intervals[0]];
        for (let i = 1; i < intervals.length; i++) {
            const prev = merged[merged.length - 1];
            const curr = intervals[i];
            if (curr.start <= prev.end) {
                prev.end = Math.max(prev.end, curr.end);
            } else {
                merged.push(curr);
            }
        }
        return merged;
    }

    /**
     * @returns {RegionSegment}
     */
    _get_region_format = (r) => {
        const reg = { id: r.id, start: r.start, end: r.end }
        const sp = this.wf.regions_speed[reg.id]
        if (typeof sp === "number") reg["speed"] = sp;
        return reg;
    }

    _get_sorted_regions_with_speed = () => {
        return this.wf.reg
            .getRegions()
            .filter((r) => typeof r.end === 'number' && r.end > r.start)
            .map((r) => ({
                id: r.id,
                start: r.start,
                end: r.end,
                speed: this.wf.regions_speed[r.id] ?? 1.0,
            }))
            .sort((a, b) => a.start - b.start);
    }

    _get_total_regions_time = () => {
        return this._get_sorted_regions_with_speed().reduce(
            (sum, item) => sum + (item.end - item.start) / item.speed,
            0
        );
    };

    _get_current_regions_time = () => {
        const items = this._get_sorted_regions_with_speed();
        const currentTime = this.wf.ws.getCurrentTime();
        let elapsed = 0;
        for (const item of items) {
            if (currentTime >= item.end) {
                elapsed += (item.end - item.start) / item.speed;
            } else if (currentTime > item.start) {
                elapsed += (currentTime - item.start) / item.speed;
                break;
            } else {
                break;
            }
        }
        return elapsed;
    }

    _emit_time = () => {
        const __send_time = () => {
            const rate = this.wf.ws.getPlaybackRate() || 1;
            let current = (this.wf.ws.getCurrentTime() || 0) / rate;
            let duration = (this.wf.ws.getDuration() || 0) / rate;

            if (this.wf.current_region) {
                const rawCurrent = this.wf.ws.getCurrentTime() || 0;
                const { id, start, end } = this.wf.current_region;

                // Clamp elapsed time within [0, end - start]
                const elapsed = Math.max(0, Math.min(rawCurrent - start, end - start));
                const sp = this.wf.regions_speed[id] || rate;

                current = elapsed / sp;
                duration = Math.max(0, end - start) / sp;
            }

            this.wf.emit("time_change", { current, duration });
        };

        if (this.wf.focus_regions_mode) {
            if (!this.wf.reg.getRegions().length) {
                __send_time();
                return;
            }
            const duration = this._get_total_regions_time(true);
            const current = this._get_current_regions_time(true);
            this.wf.emit("time_change", { current, duration });
            return;
        }
        __send_time();
    }

    _emit_speed = () => {
        const speed = this.wf.current_region
            ? (this.wf.regions_speed[this.wf.current_region.id] ?? 1.0)
            : this.wf.ws.getPlaybackRate();
        this.wf.emit("speed_change", { speed, is_global: this.wf.current_region === undefined });
    }

    _emit_regions = () => {
        const regions = this.wf.reg.getRegions().map(e => ({ id: e.id, start: e.start, end: e.end }))
        regions.forEach(e => {
            const sp = this.wf.regions_speed[e.id];
            if (typeof sp === "number") e["speed"] = sp;
        });
        this.wf.emit("regions_change", { regions });
    }

    _set_focus_region = (r) => {
        this.wf.reg.getRegions().forEach((x) => {
            const is_focused = r && r.id === x.id;
            x.setOptions({
                color: is_focused ? REGION_FOCUS_COLOR : REGION_INACTIVE_COLOR,
            });
        });
        this.wf.current_region = r ? this._get_region_format(r) : undefined;
        if (this.wf.current_region) {
            const sp = this.wf.regions_speed[this.wf.current_region.id] ?? 1.0;
            this.wf.ws.setPlaybackRate(sp);
            this.wf.ws.setTime(this.wf.current_region.start);
        }
        this._emit_speed();
        this._emit_time();
        this.wf.emit("on_focus_region_change", { region: this.wf.current_region })
    }

    _show_region_menu = (x, y, r) => {
        if (!this.wf.focus_regions_mode) this._set_focus_region(r);
        document.getElementById("ws-region-ctx-menu")?.remove();
        const menu = document.createElement("div");
        menu.id = "ws-region-ctx-menu";
        Object.assign(menu.style, {
            position: "fixed",
            left: `${x}px`,
            top: `${y}px`,
            zIndex: "9999",
            background: "#1e293b",
            color: "#f8fafc",
            border: "1px solid #334155",
            borderRadius: "6px",
            padding: "4px",
            boxShadow: "0 4px 12px rgba(0, 0, 0, 0.35)",
            fontSize: "13px",
            cursor: "pointer",
        });
        const delete_btn = document.createElement("div");
        delete_btn.textContent = "Delete";
        Object.assign(delete_btn.style, {
            padding: "6px 12px",
            borderRadius: "4px",
            color: "#f87171",
        });
        delete_btn.onmouseenter = () => (delete_btn.style.background = "#334155");
        delete_btn.onmouseleave = () => (delete_btn.style.background = "transparent");
        delete_btn.onclick = (ev) => {
            ev.stopPropagation();
            r.remove();
            menu.remove();
            this._set_focus_region(undefined);
            if (this.wf.reg.getRegions().length == 0) {
                this.wf.toggle_focus_regions_mode(false);
            }
        };
        menu.appendChild(delete_btn);
        document.body.appendChild(menu);
        const closeMenu = () => {
            menu.remove();
            document.removeEventListener("click", closeMenu);
        };
        setTimeout(() => document.addEventListener("click", closeMenu), 0);
    }
}

class WaveformRegionsListener {
    /**
     * 
     * @param {WaveformHelperOptions} [options] 
     */
    constructor({ wf } = {}) {
        this.wf = wf;

        this.wf.reg.on("region-created", (r) => {
            if (!r.element) return;
            r.element.addEventListener("contextmenu", (e) => {
                e.preventDefault();
                e.stopPropagation();
                this.wf.helper._set_focus_region(r);
                this.wf.helper._show_region_menu(e.clientX, e.clientY, r);
            });
            if (typeof this.wf.regions_speed[r.id] !== "number") {
                this.wf.regions_speed[r.id] = 1.0;
            }
            this.wf.helper._update_region_label(r);
            this.wf.helper._emit_regions();
            if (this.wf.focus_regions_mode) this.wf.helper._emit_time();
        });

        this.wf.reg.on('region-updated', (r) => {
            this.wf.helper._update_region_label(r);
            this.wf.helper._emit_regions();
            if (this.wf.current_region && this.wf.current_region.id === r.id) {
                this.wf.current_region = this.wf.helper._get_region_format(r);
                this.wf.helper._emit_time();
            } else if (this.wf.focus_regions_mode) {
                this.wf.helper._emit_time();
            }
        });

        this.wf.reg.on('region-update-end', (r) => {
            this.wf.helper._update_region_label(r);
            this.wf.helper._emit_regions();
            if (this.wf.current_region && this.wf.current_region.id === r.id) {
                this.wf.current_region = this.wf.helper._get_region_format(r);
                this.wf.helper._emit_time();
            } else if (this.wf.focus_regions_mode) {
                this.wf.helper._emit_time();
            }
        });

        this.wf.reg.on("region-clicked", (r, e) => {
            e.stopPropagation();
            if (!this.wf.focus_regions_mode) this.wf.helper._set_focus_region(r);
        });

        this.wf.reg.on("region-removed", (r) => {
            this.wf.helper._set_focus_region(undefined);
            this.wf.helper._emit_regions();
            if (this.wf.focus_regions_mode) this.wf.helper._emit_time();
        });
    }
}

class WaveformWaveSurferListener {
    /**
     * 
     * @param {WaveformHelperOptions} [wf] 
     */
    constructor({ wf } = {}) {
        this.wf = wf;

        this.wf.ws.on('interaction', () => {
            this.wf.helper._set_focus_region(undefined)
        });

        this.wf.ws.on('play', () => {
            if (this.wf.video) {
                if (!this.wf.focus_regions_mode) {
                    this.wf.video.currentTime = (this.wf.data?.start_sec || 0) + this.wf.ws.getCurrentTime();
                } else {
                    this.wf.video.currentTime = (this.wf.data?.start_sec || 0);
                }
                this.wf.video.play();
            }
            this.wf.emit("play_change", { playing: true });
        });

        this.wf.ws.on('pause', () => {
            if (this.wf.video) this.wf.video.pause();
            this.wf.emit("play_change", { playing: false });
        });

        this.wf.ws.on('finish', () => {
            if (this.wf.video) this.wf.video.pause();
            this.wf.emit("play_change", { playing: false });
        });

        this.wf.ws.getMediaElement()?.addEventListener('ratechange', () => {
            this.wf.helper._emit_speed();
            this.wf.helper._emit_time();
        });

        this.wf.ws.on('decode', (dur) => {
            if (typeof this.wf.data?.speed === "number") {
                this.wf.ws.setPlaybackRate(this.wf.data.speed);
            }
            if (Array.isArray(this.wf.data?.regions) && this.wf.data?.regions.length) {
                for (const r of this.wf.data.regions) {
                    if (r.start >= 0.0 && r.end > 0) {
                        if (typeof r.speed === "number") {
                            this.wf.regions_speed[r.id] = r.speed;
                        }
                        this.wf.reg.addRegion({
                            start: r.start,
                            end: r.end,
                            id: r.id,
                            color: REGION_INACTIVE_COLOR,
                            drag: true,
                            resize: true,
                        });
                    }
                }
            }
            this.wf.helper._emit_time();
            this.wf.emit("ws_ready", { duration: dur });
            if (typeof this.wf.focus_regions_mode == "boolean" && this.wf.focus_regions_mode) {
                this.wf.toggle_focus_regions_mode(true);
            }
        });

        this.wf.ws.on("error", (err) => console.error("WaveSurfer error:", err));

        this.wf.ws.on('timeupdate', (pos) => {
            if (this.wf.focus_regions_mode) {
                if (!this.wf.is_jumping_region && this.wf.sorted_intervals.length > 0) {
                    const currentInterval = this.wf.sorted_intervals[this.wf.current_playing_region_index];
                    if (currentInterval && pos >= currentInterval.end - 0.01) {
                        this.wf.current_playing_region_index++;
                        if (this.wf.current_playing_region_index < this.wf.sorted_intervals.length) {
                            const nextRegion = this.wf.sorted_intervals[this.wf.current_playing_region_index];
                            this.wf.is_jumping_region = true;
                            this.wf.ws.setPlaybackRate(nextRegion.speed);
                            this.wf.ws.setTime(nextRegion.start);
                            requestAnimationFrame(() => {
                                this.wf.is_jumping_region = false;
                            });
                        } else {
                            this.wf.ws.pause();
                        }
                    }
                }
            } else {
                if (this.wf.current_region && pos >= this.wf.current_region.end) {
                    this.wf.ws.pause();
                }
            }
            this.wf.helper._emit_time();
        });
    }
}

class Waveform {
    /**
     * @param {WaveformOptions} [options]
     */
    constructor({
        host_id = "",
        mount_id = "",
        audio_url = "",
        height = 84,
        video_class = ".video-prev",
        data,
    } = {}) {
        this.host_id = host_id;
        this.mount_id = mount_id;
        this.audio_url = audio_url;
        this.height = height;
        this.video_class = video_class;
        this.data = data;
        this.focus_regions_mode = typeof this.data?.focus_regions_mode === "boolean" && this.data.focus_regions_mode === true;

        this.reg = window.WaveSurfer.Regions.create();
        this.ws = window.WaveSurfer.create({
            container: this.containerEl,
            url: this.audio_url,
            height: this.height,
            waveColor: '#475569',
            progressColor: '#ffffff',
            cursorColor: '#3b82f6',
            cursorWidth: 2,
            barWidth: 2,
            barGap: 1.5,
            barRadius: 2,
            normalize: true,
            dragToSeek: true,
            plugins: [this.reg],
        });
        this.helper = new WaveformHelper({ wf: this });
        this.reg_listener = new WaveformRegionsListener({ wf: this });
        this.ws_listener = new WaveformWaveSurferListener({ wf: this });
    }

    sorted_intervals = []

    /**
     * @type {number}
     */
    current_playing_region_index = 0

    /**
     * @type {bool}
     */
    is_jumping_region = false

    /**
     * @type {Record<string, number>}
     */
    regions_speed = {}

    /**
     * @type {RegionSegment | undefined | null}
     */
    current_region

    /**
     * @type {bool}
     */
    focus_regions_mode

    /**
     * @type {HTMLVideoElement | undefined}
     */
    get video() {
        return document.querySelector(this.video_class);
    }

    /**
     * @type {HTMLDivElement}
     */
    get parentEl() {
        return document.getElementById(this.host_id);
    }

    /**
     * @type {HTMLDivElement}
     */
    get containerEl() {
        return document.getElementById(this.mount_id);
    }

    /**
     * @type {WaveformHelper}
     */
    helper

    emit = (name, detail) => {
        this.parentEl.dispatchEvent(new CustomEvent(name, { detail }))
    }

    play = (pos) => {
        this.pause_all();
        const __play = () => {
            if (typeof pos === 'number') {
                this.ws.setTime(pos);
            } else if (this.current_region) {
                this.ws.setTime(this.current_region.start);
            }
            this.ws.play();
        };

        if (this.focus_regions_mode) {
            this.helper._set_focus_region(undefined);
            this.sorted_intervals = this.helper._get_sorted_regions_with_speed();
            if (this.sorted_intervals.length === 0) {
                this.ws.setTime(0.0);
                __play();
                return;
            }
            this.current_playing_region_index = 0;
            this.is_jumping_region = true;
            this.ws.setPlaybackRate(this.sorted_intervals[0].speed);
            this.ws.setTime(this.sorted_intervals[0].start);
            this.ws.play();
            requestAnimationFrame(() => {
                this.is_jumping_region = false;
            });
            return;
        }
        __play();
    }

    pause_all = () => {
        for (const k in __waveforms || {}) {
            if (__waveforms[k]) __waveforms[k].pause();
        }
    }

    pause = () => {
        this.ws.pause();
    }

    reset_time = () => {
        if (this.focus_regions_mode) {
            this.sorted_intervals = this.helper._get_merged_interval();
            this.current_playing_region_index = 0;
            const min = this.sorted_intervals.length ? this.sorted_intervals[0].start : 0.0;
            this.ws.setTime(min);
            this.ws.pause();
            this.helper._emit_time();
            return;
        }
        this.ws.setTime(0.0);
        this.ws.pause();
        this.helper._set_focus_region(undefined);
    }

    speed = (rate, preservePitch = true) => {
        if (this.current_region) {
            this.regions_speed[this.current_region.id] = rate;
            this.current_region.speed = rate;
            const reg = this.reg.getRegions().find((r) => r.id === this.current_region.id);
            if (reg) {
                this.helper._update_region_label(reg);
            }
            this.helper._emit_regions();
            this.helper._emit_speed();
            this.helper._emit_time();
        }
        this.ws.setPlaybackRate(rate, preservePitch);
    }

    add_region = () => {
        const duration = this.ws.getDuration();
        const regs = this.reg.getRegions().map(e => e.end);
        let start = 0;
        if (regs.length) {
            start = Math.max(...regs);
        }
        if (start >= duration - 0.05) {
            start = Math.min(this.ws.getCurrentTime() || 0, Math.max(0, duration - 0.5));
        }
        const chunk = Math.min(2.0, duration * 0.25);
        const end = Math.min(duration, start + chunk);
        this.reg.addRegion({
            start,
            end,
            color: REGION_INACTIVE_COLOR,
            drag: true,
            resize: true,
        });
    }

    toggle_focus_regions_mode = (focus) => {
        if (typeof focus !== "undefined") {
            this.focus_regions_mode = focus;
        } else {
            this.focus_regions_mode = (this.focus_regions_mode === false);
        }
        this.helper._set_focus_region(undefined);
        this.emit("on_focus_regions_mode_change", { mode: this.focus_regions_mode });
        this.helper._emit_time();
        this.reset_time();
    }
}

/**
 * @type {Record<string, Waveform>}
 */
globalThis.__waveforms = globalThis.__waveforms || {};

(() => {
    const host_id = "{HOST_ID}";
    if (__waveforms[host_id]) {
        __waveforms[host_id].ws.destroy();
        delete __waveforms[host_id]
    }
    const waveform = new Waveform({
        host_id: host_id,
        mount_id: "{MOUNT_ID}",
        audio_url: "{AUDIO_URL}",
        height: parseFloat('{HEIGHT}'),
        video_class: "{VIDEO_CLASS}",
        data: {
            start_sec: parseFloat('{START_SEC}'),
            end: parseFloat('{END_SEC}'),
            regions: "{REGIONS}",
            focus_regions_mode: "{FOCUS_REGIONS}",
            speed: "{SPEED}"
        }
    });
    __waveforms[waveform.host_id] = waveform;
})();