"""CPU-first offline speech intelligence."""

import io
import threading
import wave
from pathlib import Path


class SpeechEngine:
    def __init__(self, piper_model, whisper_model="base.en", cpu_threads=4):
        self.piper_model = Path(piper_model)
        self.whisper_model = whisper_model

        if type(cpu_threads) is not int or not 1 <= cpu_threads <= 6:
            raise ValueError("Invalid speech thread count")

        self.cpu_threads = cpu_threads
        self._whisper = None
        self._piper = None
        self._stt_lock = threading.Lock()
        self._tts_lock = threading.Lock()

    def _load_whisper(self):
        if self._whisper is None:
            from faster_whisper import WhisperModel

            self._whisper = WhisperModel(
                self.whisper_model,
                device="cpu",
                compute_type="int8",
                cpu_threads=self.cpu_threads,
                num_workers=1,
                local_files_only=True,
            )

        return self._whisper

    def _load_piper(self):
        if self._piper is None:
            from piper import PiperVoice

            if not self.piper_model.is_file():
                raise FileNotFoundError("Piper model missing")

            config = Path(str(self.piper_model) + ".json")

            if not config.is_file():
                raise FileNotFoundError("Piper configuration missing")

            self._piper = PiperVoice.load(str(self.piper_model))

        return self._piper

    def transcribe(self, audio_path):
        path = Path(audio_path)

        if not path.is_file():
            raise FileNotFoundError("Audio file missing")

        if path.stat().st_size > 15 * 1024 * 1024:
            raise ValueError("Audio exceeds 15 MB")

        with self._stt_lock:
            model = self._load_whisper()

            segments, info = model.transcribe(
                str(path),
                beam_size=1,
                vad_filter=True,
                language="en",
            )

            text = " ".join(
                segment.text.strip() for segment in segments
            ).strip()

        return {
            "text": text,
            "language": info.language,
        }

    def synthesize(self, text):
        if not isinstance(text, str):
            raise ValueError("Invalid speech text")

        text = text.strip()

        if not text or len(text) > 2000:
            raise ValueError("Invalid speech length")

        output = io.BytesIO()

        with self._tts_lock:
            voice = self._load_piper()

            with wave.open(output, "wb") as wav:
                voice.synthesize_wav(text, wav)

        return output.getvalue()

    def speak(self, text):
        import winsound

        audio = self.synthesize(text)
        winsound.PlaySound(audio, winsound.SND_MEMORY)
