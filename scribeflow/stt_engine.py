import os
import time
import threading


class STTEngine:
    def __init__(self, model_size="base.en", device="cpu", compute_type="int8"):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.model = None
        self._lock = threading.Lock()

    def _load_model(self):
        with self._lock:
            if self.model is None:
                from faster_whisper import WhisperModel
                print(f"[STTEngine] Loading local Faster-Whisper model '{self.model_size}'...")
                start_t = time.time()
                self.model = WhisperModel(
                    self.model_size,
                    device=self.device,
                    compute_type=self.compute_type
                )
                print(f"[STTEngine] Model loaded in {time.time() - start_t:.2f}s")

    def set_model_size(self, model_size: str):
        if self.model_size != model_size:
            self.model_size = model_size
            self.model = None

    def transcribe(self, audio_path: str) -> str:
        if not audio_path or not os.path.exists(audio_path):
            return ""

        try:
            self._load_model()
            with self._lock:
                segments, info = self.model.transcribe(
                    audio_path,
                    beam_size=5,
                    language="en",
                    vad_filter=True
                )
                text_segments = [segment.text.strip() for segment in segments]
                full_text = " ".join(text_segments).strip()
            print(f"[STTEngine] Transcribed {len(full_text)} chars")
            return full_text
        except Exception as e:
            print(f"[STTEngine] Transcription error: {e}")
            return ""
        finally:
            # Clean up temp file
            if os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                except Exception:
                    pass
