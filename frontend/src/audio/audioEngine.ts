import type { NoisePreset } from "../types/events";

export interface VoiceAudioEngineOptions {
  onPcmChunk: (buf: ArrayBuffer) => void;
  onUserSpeechStart?: () => void;
  onUserSpeechEnd?: (tsMs: number) => void;
  onMicLevel?: (level: number) => void;
  onAgentLevel?: (level: number) => void;
  onFirstAudioPlayback?: (tsMs: number) => void;
  onAudioWarning?: (msg: string) => void;
}

/**
 * Handles 16 kHz PCM16 mic capture (mixed with procedural Noise Lab + optional phone-line filter)
 * and gapless 24 kHz PCM16 playback with instant barge-in flush.
 */
export class VoiceAudioEngine {
  private opts: VoiceAudioEngineOptions;
  private micCtx: AudioContext | null = null;
  private playCtx: AudioContext | null = null;
  private micStream: MediaStream | null = null;
  private workletNode: AudioWorkletNode | null = null;
  private scriptFallbackNode: ScriptProcessorNode | null = null;
  private silentSink: GainNode | null = null;

  // Noise mixing graph inside micCtx (so mixed noise is sent to Gemini!)
  private noiseSource: AudioBufferSourceNode | null = null;
  private noiseGain: GainNode | null = null;
  private noiseFilter: BiquadFilterNode | null = null;
  private mixBus: GainNode | null = null;
  private phoneBandpass: BiquadFilterNode | null = null;
  private phoneCompressor: DynamicsCompressorNode | null = null;

  private noiseVolume = 0; // 0..100
  private noisePreset: NoisePreset = "street";
  private phoneLineSim = false;

  // Gapless 24 kHz playback tracking
  private activeSources: Set<AudioBufferSourceNode> = new Set();
  private nextStartTime = 0;
  private expectingFirstAudio = false;
  private playbackMuted = false;

  constructor(opts: VoiceAudioEngineOptions) {
    this.opts = opts;
  }

  markExpectingFirstAudio(): void {
    this.expectingFirstAudio = true;
  }

  setPlaybackMuted(muted: boolean): void {
    this.playbackMuted = muted;
    if (muted) {
      this.flushPlayback();
    }
  }

  setNoiseConfig(preset: NoisePreset, volumePct: number, phoneLineSim: boolean): void {
    this.noisePreset = preset;
    this.noiseVolume = Math.max(0, Math.min(100, volumePct));
    this.phoneLineSim = phoneLineSim;
    this._applyNoiseSettings();
  }

  private _applyNoiseSettings(): void {
    if (!this.micCtx) return;
    if (this.noiseGain) {
      const target = (this.noiseVolume / 100) * 0.45;
      this.noiseGain.gain.setTargetAtTime(target, this.micCtx.currentTime, 0.03);
    }
    if (this.noiseFilter) {
      const freqMap: Record<NoisePreset, { type: BiquadFilterType; freq: number }> = {
        street: { type: "lowpass", freq: 1800 },
        factory: { type: "bandpass", freq: 650 },
        crowd: { type: "bandpass", freq: 1400 },
        rain: { type: "highpass", freq: 2400 },
      };
      const cfg = freqMap[this.noisePreset];
      this.noiseFilter.type = cfg.type;
      this.noiseFilter.frequency.setTargetAtTime(cfg.freq, this.micCtx.currentTime, 0.03);
    }
    const captureNode = this.workletNode || this.scriptFallbackNode;
    if (this.phoneBandpass && this.phoneCompressor && this.mixBus && captureNode) {
      try {
        this.mixBus.disconnect();
        this.phoneBandpass.disconnect();
        this.phoneCompressor.disconnect();
      } catch {
        // Ignore disconnect errors during graph rebuild
      }
      if (this.phoneLineSim) {
        this.mixBus.connect(this.phoneBandpass);
        this.phoneBandpass.connect(this.phoneCompressor);
        this.phoneCompressor.connect(captureNode);
      } else {
        this.mixBus.connect(captureNode);
      }
    }
  }

  private _createNoiseBuffer(ctx: AudioContext): AudioBuffer {
    const len = ctx.sampleRate * 3;
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const data = buf.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0;
    for (let i = 0; i < len; i++) {
      const white = Math.random() * 2 - 1;
      b0 = 0.99765 * b0 + white * 0.099046;
      b1 = 0.96300 * b1 + white * 0.2965164;
      b2 = 0.57000 * b2 + white * 1.0526913;
      const pink = (b0 + b1 + b2 + white * 0.1848) * 0.18;
      const pulse = 0.8 + 0.2 * Math.sin((i / ctx.sampleRate) * 2 * Math.PI * 1.7);
      data[i] = Math.max(-1, Math.min(1, pink * pulse));
    }
    return buf;
  }

  async startPlaybackOnly(): Promise<void> {
    if (!this.playCtx) {
      try {
        this.playCtx = new AudioContext({ sampleRate: 24000 });
      } catch {
        this.playCtx = new AudioContext();
      }
    }
    if (this.playCtx.state === "suspended") {
      await this.playCtx.resume();
    }
  }

  async startMicCapture(): Promise<void> {
    // Initialize & resume playback AudioContext while user gesture is fresh
    await this.startPlaybackOnly();

    if (!navigator.mediaDevices?.getUserMedia) {
      throw new Error("Microphone API unavailable in this browser. Use Typed Debug Input.");
    }
    try {
      this.micStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: false,
          autoGainControl: true,
        },
      });
    } catch (err) {
      const msg =
        err instanceof Error && err.name === "NotAllowedError"
          ? "Microphone permission denied. Switch to Typed Debug Input or allow mic permission."
          : `Microphone error: ${err instanceof Error ? err.message : String(err)}`;
      this.opts.onAudioWarning?.(msg);
      throw new Error(msg);
    }

    try {
      this.micCtx = new AudioContext({ sampleRate: 16000 });
    } catch {
      this.micCtx = new AudioContext();
    }
    if (this.micCtx.state === "suspended") {
      await this.micCtx.resume();
    }

    const micSource = this.micCtx.createMediaStreamSource(this.micStream);
    this.mixBus = this.micCtx.createGain();
    this.mixBus.gain.value = 1.0;

    // Silent sink required so Chrome keeps executing AudioWorkletNode.process()
    this.silentSink = this.micCtx.createGain();
    this.silentSink.gain.value = 0;
    this.silentSink.connect(this.micCtx.destination);

    // Procedural Noise Lab source mixed into mixBus BEFORE sending to Gemini
    const nBuf = this._createNoiseBuffer(this.micCtx);
    this.noiseSource = this.micCtx.createBufferSource();
    this.noiseSource.buffer = nBuf;
    this.noiseSource.loop = true;

    this.noiseFilter = this.micCtx.createBiquadFilter();
    this.noiseGain = this.micCtx.createGain();
    this.noiseGain.gain.value = 0;

    this.phoneBandpass = this.micCtx.createBiquadFilter();
    this.phoneBandpass.type = "bandpass";
    this.phoneBandpass.frequency.value = 1100;
    this.phoneBandpass.Q.value = 0.85;

    this.phoneCompressor = this.micCtx.createDynamicsCompressor();
    this.phoneCompressor.threshold.value = -24;
    this.phoneCompressor.ratio.value = 6;

    try {
      await this.micCtx.audioWorklet.addModule("/pcm-capture-processor.js");
      this.workletNode = new AudioWorkletNode(this.micCtx, "pcm-capture-processor");
      this.workletNode.port.onmessage = (e: MessageEvent) => {
        const msg = e.data;
        if (msg instanceof ArrayBuffer) {
          this.opts.onPcmChunk(msg);
          return;
        }
        if (!msg || typeof msg !== "object") return;
        if (msg.type === "pcm" && msg.buffer instanceof ArrayBuffer) {
          this.opts.onPcmChunk(msg.buffer);
        } else if (msg.type === "rms") {
          this.opts.onMicLevel?.(Math.min(1, Number(msg.rms || 0) * 8));
        } else if (msg.type === "user_speech_start") {
          this.opts.onUserSpeechStart?.();
        } else if (msg.type === "user_speech_end") {
          this.opts.onUserSpeechEnd?.(Date.now());
        }
      };
      this.workletNode.connect(this.silentSink);
    } catch {
      // Fallback if AudioWorklet is blocked by CSP or virtual audio context
      const sp = this.micCtx.createScriptProcessor(2048, 1, 1);
      const ratio = this.micCtx.sampleRate / 16000;
      sp.onaudioprocess = (ev) => {
        const ch = ev.inputBuffer.getChannelData(0);
        let sumSq = 0;
        for (let i = 0; i < ch.length; i++) sumSq += ch[i] * ch[i];
        this.opts.onMicLevel?.(Math.min(1, Math.sqrt(sumSq / ch.length) * 8));
        const outLen = Math.floor(ch.length / ratio);
        const i16 = new Int16Array(outLen);
        for (let i = 0; i < outLen; i++) {
          const s = Math.max(-1, Math.min(1, ch[Math.min(ch.length - 1, Math.floor(i * ratio))]));
          i16[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
        }
        this.opts.onPcmChunk(i16.buffer);
      };
      sp.connect(this.silentSink);
      this.scriptFallbackNode = sp;
    }

    micSource.connect(this.mixBus);
    this.noiseSource.connect(this.noiseFilter);
    this.noiseFilter.connect(this.noiseGain);
    this.noiseGain.connect(this.mixBus);
    this.noiseSource.start();

    this._applyNoiseSettings();
  }

  enqueuePcm24k(raw: ArrayBuffer): void {
    if (this.playbackMuted) {
      this.expectingFirstAudio = false;
      return;
    }
    if (!this.playCtx) {
      try {
        this.playCtx = new AudioContext({ sampleRate: 24000 });
      } catch {
        this.playCtx = new AudioContext();
      }
    }
    const ctx = this.playCtx;
    if (ctx.state === "suspended") {
      void ctx.resume();
    }

    const i16 = new Int16Array(raw);
    if (i16.length === 0) return;

    const f32 = new Float32Array(i16.length);
    let sumSq = 0;
    for (let i = 0; i < i16.length; i++) {
      const v = i16[i] / 32768;
      f32[i] = v;
      sumSq += v * v;
    }
    const rms = Math.sqrt(sumSq / i16.length);
    this.opts.onAgentLevel?.(Math.min(1, rms * 6));

    // Create 24kHz source buffer; WebAudio resamples automatically if ctx.sampleRate differs
    const audioBuf = ctx.createBuffer(1, f32.length, 24000);
    audioBuf.copyToChannel(f32, 0);

    const src = ctx.createBufferSource();
    src.buffer = audioBuf;
    src.connect(ctx.destination);

    const now = ctx.currentTime;
    if (this.nextStartTime < now + 0.01) {
      this.nextStartTime = now + 0.02;
    }
    if (this.expectingFirstAudio) {
      this.expectingFirstAudio = false;
      this.opts.onFirstAudioPlayback?.(Date.now());
    }

    this.activeSources.add(src);
    src.onended = () => {
      this.activeSources.delete(src);
      if (this.activeSources.size === 0) {
        this.opts.onAgentLevel?.(0);
      }
    };
    src.start(this.nextStartTime);
    this.nextStartTime += audioBuf.duration;
  }

  flushPlayback(): void {
    for (const src of this.activeSources) {
      try {
        src.stop();
        src.disconnect();
      } catch {
        // Ignore already-stopped nodes
      }
    }
    this.activeSources.clear();
    if (this.playCtx) {
      this.nextStartTime = this.playCtx.currentTime;
    } else {
      this.nextStartTime = 0;
    }
    this.opts.onAgentLevel?.(0);
  }

  async stop(): Promise<void> {
    this.flushPlayback();
    if (this.noiseSource) {
      try {
        this.noiseSource.stop();
      } catch {
        // ignore
      }
      this.noiseSource = null;
    }
    if (this.micStream) {
      this.micStream.getTracks().forEach((t) => t.stop());
      this.micStream = null;
    }
    if (this.micCtx) {
      await this.micCtx.close();
      this.micCtx = null;
    }
    if (this.playCtx) {
      await this.playCtx.close();
      this.playCtx = null;
    }
    this.workletNode = null;
    this.scriptFallbackNode = null;
    this.silentSink = null;
    this.mixBus = null;
  }
}
