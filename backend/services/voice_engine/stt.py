"""
STT Engine — Vosk wrapper for offline speech-to-text (server-side/CLI mode).
"""
import json
import os


class STTEngine:
    """Speech-to-Text engine using Vosk for offline operation."""

    def __init__(self, model_path=None):
        self._model = None
        self._model_path = model_path

    def _get_model(self):
        """Lazy-initialize Vosk model."""
        if self._model is None and self._model_path:
            try:
                from vosk import Model
                if os.path.exists(self._model_path):
                    self._model = Model(self._model_path)
            except ImportError:
                pass
            except Exception:
                pass
        return self._model

    def recognize_from_file(self, audio_path, sample_rate=16000):
        """
        Recognize speech from an audio file.

        Args:
            audio_path: Path to WAV audio file
            sample_rate: Audio sample rate

        Returns:
            dict: {'text': str, 'confidence': float}
        """
        model = self._get_model()
        if not model:
            # Make it explicit that STT is unavailable so the caller can surface a clear error.
            return {'text': '', 'confidence': 0.0, 'error': 'STT model not available'}

        try:
            from vosk import KaldiRecognizer
            import wave

            rec = KaldiRecognizer(model, sample_rate)
            rec.SetWords(True)

            with wave.open(audio_path, 'rb') as wf:
                while True:
                    data = wf.readframes(4000)
                    if len(data) == 0:
                        break
                    rec.AcceptWaveform(data)

            result = json.loads(rec.FinalResult())
            text = result.get('text', '')

            # Calculate average confidence from word-level results
            confidence = 1.0
            if 'result' in result:
                word_confs = [w.get('conf', 1.0) for w in result['result']]
                if word_confs:
                    confidence = sum(word_confs) / len(word_confs)

            return {'text': text, 'confidence': round(confidence, 3)}

        except Exception as e:
            return {'text': '', 'confidence': 0.0, 'error': str(e)}

    def is_available(self):
        """Check if Vosk model is loaded and available."""
        return self._get_model() is not None
