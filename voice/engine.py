"""CPU-first offline speech intelligence."""

import io
import threading
import wave
from pathlib import Path


class SpeechEngine:
    def __init__(self, piper_model=None, whisper_model="base.en", cpu_threads=4):
        self.whisper_model = whisper_model

        if type(cpu_threads) is not int or not 1 <= cpu_threads <= 6:
            raise ValueError("Invalid speech thread count")

        self.cpu_threads = cpu_threads
        self._whisper = None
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

            from voice.quality import assess_segments

            result = assess_segments(segments)

        result["language"] = info.language

        return result

    def synthesize(self, text):
        import tempfile
        import pythoncom
        import win32com.client

        if not isinstance(text, str):
            raise ValueError("Invalid speech text")

        text = text.strip()

        if not text or len(text) > 2000:
            raise ValueError("Invalid speech length")

        with self._tts_lock:
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "speech.wav"

                pythoncom.CoInitialize()

                speaker = None
                stream = None

                try:
                    speaker = win32com.client.Dispatch(
                        "SAPI.SpVoice"
                    )

                    voices = speaker.GetVoices()
                    selected = None

                    for index in range(voices.Count):
                        voice = voices.Item(index)
                        name = voice.GetDescription()

                        if "Microsoft David" in name:
                            selected = voice
                            break

                        if selected is None and "English" in name:
                            selected = voice

                    if selected is None:
                        raise RuntimeError(
                            "English Windows speech voice unavailable"
                        )

                    speaker.Voice = selected
                    speaker.Rate = 0
                    speaker.Volume = 100

                    stream = win32com.client.Dispatch(
                        "SAPI.SpFileStream"
                    )

                    stream.Format.Type = 22
                    stream.Open(str(path), 3, False)

                    speaker.AudioOutputStream = stream

                    # SVSFIsNotXML: treat input as plain text.
                    speaker.Speak(text, 16)

                    stream.Close()
                    stream = None

                    speaker = None
                    selected = None
                    voices = None
                    voice = None

                finally:
                    if stream is not None:
                        try:
                            stream.Close()
                        except Exception:
                            pass

                    stream = None
                    speaker = None
                    pythoncom.CoUninitialize()

                data = path.read_bytes()

                with wave.open(io.BytesIO(data), "rb") as audio:
                    if (
                        audio.getsampwidth() != 2
                        or audio.getnchannels() != 1
                        or audio.getnframes() == 0
                    ):
                        raise RuntimeError(
                            "Invalid native speech output"
                        )

                return data

    def speak(self, text):
        import winsound

        audio = self.synthesize(text)
        winsound.PlaySound(audio, winsound.SND_MEMORY)
