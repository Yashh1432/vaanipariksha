/**
 * VaaniPariksha -- Audio Recorder Utility
 * Records raw microphone input and converts it to a 16kHz mono WAV Blob.
 */

class AudioRecorder {
    constructor() {
        this.stream = null;
        this.audioContext = null;
        this.processor = null;
        this.source = null;
        this.recording = false;
        this.recordedData = [];
        this.onStart = null;
        this.onStop = null;
        this.onError = null;
    }

    async start() {
        if (this.recording) return;

        try {
            this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            
            // AudioContext must be created after user gesture or within stream success
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
                sampleRate: 16000 // Vosk requires 16kHz
            });

            this.source = this.audioContext.createMediaStreamSource(this.stream);
            
            // createScriptProcessor is deprecated but widely supported and easier for raw PCM extraction
            // Web Audio API's AudioWorklet is modern but requires a separate file
            this.processor = this.audioContext.createScriptProcessor(4096, 1, 1); // 1 input channel (Mono), 1 output

            this.processor.onaudioprocess = (e) => {
                if (!this.recording) return;
                const channelData = e.inputBuffer.getChannelData(0);
                // Copy data to avoid reference mutation issues
                this.recordedData.push(new Float32Array(channelData));
            };

            this.source.connect(this.processor);
            this.processor.connect(this.audioContext.destination);

            this.recording = true;
            this.recordedData = [];

            if (this.onStart) this.onStart();

        } catch (err) {
            console.error('Microphone access denied or not available:', err);
            if (this.onError) this.onError(err);
        }
    }

    stop() {
        if (!this.recording) return Promise.resolve(null);
        
        return new Promise((resolve) => {
            this.recording = false;
            
            if (this.processor) {
                this.processor.disconnect();
                this.processor.onaudioprocess = null;
            }
            if (this.source) {
                this.source.disconnect();
            }
            if (this.stream) {
                this.stream.getTracks().forEach(track => track.stop());
            }

            if (this.onStop) this.onStop();

            // Convert recorded Float32Arrays to 16-bit PCM WAV
            const wavBlob = this._exportWav();
            this.recordedData = []; // Clear memory
            resolve(wavBlob);
        });
    }

    _exportWav() {
        const bufferL = this._mergeBuffers(this.recordedData);
        // Downsample if audioContext didn't give us exactly 16000
        const downsampledBuffer = this._downsampleBuffer(bufferL, this.audioContext.sampleRate, 16000);
        const dataview = this._encodeWav(downsampledBuffer, 16000);
        return new Blob([dataview], { type: 'audio/wav' });
    }

    _mergeBuffers(channelBuffer) {
        let result = new Float32Array(this._getBufferLength(channelBuffer));
        let offset = 0;
        for (let i = 0; i < channelBuffer.length; i++) {
            result.set(channelBuffer[i], offset);
            offset += channelBuffer[i].length;
        }
        return result;
    }

    _getBufferLength(buffers) {
        let length = 0;
        for (let i = 0; i < buffers.length; i++) {
            length += buffers[i].length;
        }
        return length;
    }

    _downsampleBuffer(buffer, sampleRate, outSampleRate) {
        if (outSampleRate === sampleRate) return buffer;
        const sampleRateRatio = sampleRate / outSampleRate;
        const newLength = Math.round(buffer.length / sampleRateRatio);
        const result = new Float32Array(newLength);
        let offsetResult = 0;
        let offsetBuffer = 0;
        while (offsetResult < result.length) {
            const nextOffsetBuffer = Math.round((offsetResult + 1) * sampleRateRatio);
            let accum = 0;
            let count = 0;
            for (let i = offsetBuffer; i < nextOffsetBuffer && i < buffer.length; i++) {
                accum += buffer[i];
                count++;
            }
            result[offsetResult] = accum / count;
            offsetResult++;
            offsetBuffer = nextOffsetBuffer;
        }
        return result;
    }

    _encodeWav(samples, sampleRate) {
        const buffer = new ArrayBuffer(44 + samples.length * 2);
        const view = new DataView(buffer);

        /* RIFF identifier */
        this._writeString(view, 0, 'RIFF');
        /* RIFF chunk length */
        view.setUint32(4, 36 + samples.length * 2, true);
        /* RIFF type */
        this._writeString(view, 8, 'WAVE');
        /* format chunk identifier */
        this._writeString(view, 12, 'fmt ');
        /* format chunk length */
        view.setUint32(16, 16, true);
        /* sample format (raw) */
        view.setUint16(20, 1, true);
        /* channel count */
        view.setUint16(22, 1, true); // Mono
        /* sample rate */
        view.setUint32(24, sampleRate, true);
        /* byte rate (sample rate * block align) */
        view.setUint32(28, sampleRate * 2, true);
        /* block align (channel count * bytes per sample) */
        view.setUint16(32, 2, true);
        /* bits per sample */
        view.setUint16(34, 16, true);
        /* data chunk identifier */
        this._writeString(view, 36, 'data');
        /* data chunk length */
        view.setUint32(40, samples.length * 2, true);

        // float to 16-bit PCM
        let offset = 44;
        for (let i = 0; i < samples.length; i++, offset += 2) {
            let s = Math.max(-1, Math.min(1, samples[i]));
            view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
        }

        return view;
    }

    _writeString(view, offset, string) {
        for (let i = 0; i < string.length; i++) {
            view.setUint8(offset + i, string.charCodeAt(i));
        }
    }
}

// Export for use in other scripts if needed, though they usually run in the global scope
window.AudioRecorder = AudioRecorder;
