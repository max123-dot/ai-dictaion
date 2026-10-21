import os
import wave
import tempfile
import numpy as np
import sounddevice as sd
from PyQt6.QtCore import QObject, pyqtSignal

class AudioRecorder(QObject):
    # Emits RMS volume level normalized from 0.0 to 1.0
    level_signal = pyqtSignal(float)

    def __init__(self, sample_rate=16000, channels=1, device=None):
        super().__init__()
        self.sample_rate = sample_rate
        self.channels = channels
        self.device = device  # sounddevice device id or name; None = system default
        self.is_recording = False
        self.frames = []
        self._stream = None
        # Stats about the most recent finished recording (for diagnostics)
        self.last_stats = {"duration_sec": 0.0, "peak": 0, "rms": 0.0}

    @staticmethod
    def list_input_devices() -> list:
        """Return [(id, label)] for all devices with input channels."""
        try:
            out = []
            for i, d in enumerate(sd.query_devices()):
                if d.get("max_input_channels", 0) > 0:
                    out.append((i, f"{d['name']} ({d['max_input_channels']}ch)"))
            return out
        except Exception as e:
            print(f"[AudioRecorder] Could not list devices: {e}")
            return []

    @staticmethod
    def resolve_device(saved_name) -> int | str | None:
        """Turn a persisted device name back into a sounddevice id.

        Returns None for system default.
        """
        if not saved_name:
            return None
        try:
            import sounddevice as sd
            devices = sd.query_devices()
            for i, d in enumerate(devices):
                if d.get("max_input_channels", 0) > 0 and d["name"] == saved_name:
                    return i
        except Exception:
            pass
        return None

    @staticmethod
    def current_device_name(device) -> str | None:
        try:
            import sounddevice as sd
            if device is None:
                return None
            info = sd.query_devices(device)
            return info["name"]
        except Exception:
            return None

    def start_recording(self):
        if self.is_recording:
            return
        self.is_recording = True
        self.frames = []
        self.last_stats = {"duration_sec": 0.0, "peak": 0, "rms": 0.0}

        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='int16',
                device=self.device,
                callback=self._audio_callback
            )
            self._stream.start()
        except Exception as e:
            print(f"[AudioRecorder] Error starting audio stream: {e}")
            self.is_recording = False

    def _audio_callback(self, indata, frames, time_info, status):
        if not self.is_recording:
            return
        self.frames.append(indata.copy())
        
        # Calculate RMS amplitude for real-time visualizer waveform
        samples = indata.flatten().astype(np.float32)
        if len(samples) > 0:
            rms = np.sqrt(np.mean(samples**2))
            # Normalize int16 max value 32768
            normalized = min(1.0, max(0.0, rms / 4000.0))
            self.level_signal.emit(normalized)

    def stop_recording(self) -> str | None:
        if not self.is_recording:
            return None
        self.is_recording = False
        
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None

        if not self.frames:
            return None

        # Save to temporary WAV file
        audio_data = np.concatenate(self.frames, axis=0)
        samples_f = audio_data.flatten().astype(np.float32)
        duration = len(samples_f) / float(self.sample_rate)
        peak = int(np.abs(samples_f).max()) if len(samples_f) else 0
        rms = float(np.sqrt(np.mean(samples_f ** 2))) if len(samples_f) else 0.0
        self.last_stats = {"duration_sec": duration, "peak": peak, "rms": rms}
        print(f"[AudioRecorder] Captured {duration:.1f}s, peak={peak}, rms={rms:.0f}")
        temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        wav_path = temp_file.name
        temp_file.close()

        with wave.open(wav_path, 'wb') as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2) # 16-bit PCM = 2 bytes
            wf.setframerate(self.sample_rate)
            wf.writeframes(audio_data.tobytes())

        return wav_path
