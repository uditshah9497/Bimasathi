// AudioWorkletProcessor: captures mic audio, downsamples to 16kHz PCM16 mono,
// computes RMS energy for the Voice Orb, and detects user_speech_end via energy VAD.

class PcmCaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.targetRate = 16000;
    this.chunkSamples = 640; // 40ms @ 16kHz for low latency
    this.buffer = new Int16Array(this.chunkSamples);
    this.offset = 0;

    // Energy VAD state
    this.speechActive = false;
    this.silenceMs = 0;
    this.speechThreshold = 0.016;
    this.hangoverMs = 1150;
    this.rmsAccumulator = 0;
    this.rmsCount = 0;
  }

  process(inputs) {
    const input = inputs[0];
    if (!input || !input[0] || input[0].length === 0) {
      return true;
    }

    const channel = input[0];
    const ratio = sampleRate / this.targetRate;

    // Compute frame RMS
    let sumSq = 0;
    for (let i = 0; i < channel.length; i++) {
      const s = channel[i];
      sumSq += s * s;
    }
    const rms = Math.sqrt(sumSq / channel.length);
    const frameMs = (channel.length / sampleRate) * 1000;

    if (rms >= this.speechThreshold) {
      if (!this.speechActive) {
        this.speechActive = true;
        this.port.postMessage({ type: "user_speech_start" });
      }
      this.silenceMs = 0;
    } else if (this.speechActive) {
      this.silenceMs += frameMs;
      if (this.silenceMs >= this.hangoverMs) {
        this.speechActive = false;
        this.silenceMs = 0;
        this.port.postMessage({ type: "user_speech_end" });
      }
    }

    this.rmsAccumulator += rms;
    this.rmsCount += 1;
    if (this.rmsCount >= 5) {
      this.port.postMessage({
        type: "rms",
        rms: this.rmsAccumulator / this.rmsCount,
      });
      this.rmsAccumulator = 0;
      this.rmsCount = 0;
    }

    // Downsample to 16kHz Int16 PCM
    if (Math.abs(ratio - 1) < 0.01) {
      for (let i = 0; i < channel.length; i++) {
        this._pushSample(channel[i]);
      }
    } else {
      const outLen = Math.floor(channel.length / ratio);
      for (let i = 0; i < outLen; i++) {
        const srcIdx = Math.min(channel.length - 1, Math.floor(i * ratio));
        this._pushSample(channel[srcIdx]);
      }
    }

    return true;
  }

  _pushSample(floatSample) {
    const clamped = Math.max(-1, Math.min(1, floatSample));
    this.buffer[this.offset++] =
      clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff;

    if (this.offset >= this.chunkSamples) {
      const copy = new Int16Array(this.buffer);
      this.port.postMessage(
        { type: "pcm", buffer: copy.buffer },
        [copy.buffer]
      );
      this.offset = 0;
    }
  }
}

registerProcessor("pcm-capture-processor", PcmCaptureProcessor);
