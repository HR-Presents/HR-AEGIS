import os
import sys
import threading
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA_ROOT = (
    Path(os.environ["LOCALAPPDATA"])
    / "HR-Presents"
    / "AEGIS-Data"
)
DATA_ROOT.mkdir(parents=True, exist_ok=True)
# Import WebView before changing the working directory.
import webview

os.chdir(DATA_ROOT)

from runtime.hardware import detect_hardware, select_profile
from runtime.inference import LocalInference
from runtime.service import InferenceService
from core.assistant import AssistantSession
from voice.engine import SpeechEngine


class DesktopBridge:
    def __init__(self, session, speech):
        self._session = session
        self._speech = speech
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._phase = 'Ready'
        self._level = 0.0
        self._bands = [0.0] * 6
        self._pending = ''
        self._voice_enabled = threading.Event()
        self._task_lock = threading.Lock()
        self._wake_detector = None
        self._task_token = None
        self._interrupted = threading.Event()

    def _interrupt(self):
        if not self._voice_enabled.is_set():
            return

        if self._stop.is_set():
            return

        self._interrupted.set()

        with self._task_lock:
            if self._task_token is not None:
                self._task_token.cancel()

    def _interruption_monitor(self):
        from contextlib import nullcontext
        from voice.interruption import InterruptionMonitor
        from voice.wakeword import WakeDetector

        if not self._voice_enabled.is_set():
            return nullcontext()

        if self._stop.is_set():
            return nullcontext()

        if self._wake_detector is None:
            self._wake_detector = WakeDetector()

        return InterruptionMonitor(
            self._wake_detector,
            self._interrupt,
        )

    def activity(self):
        return {'phase': self._phase, 'level': self._level, 'bands': self._bands if self._phase in ('Listening', 'Speaking') else [0.0] * 6}

    def _spectrum(self, samples, rate):
        import numpy as np
        x = np.asarray(samples, dtype=np.float32).reshape(-1)
        if len(x) < 16:
            return
        x = (x - x.mean()) / 32768.0
        mag = np.abs(np.fft.rfft(x * np.hanning(len(x)))) * 4 / len(x)
        hz = np.fft.rfftfreq(len(x), 1 / rate)
        self._bands = [min(1.0, float(np.linalg.norm(mag[(hz >= lo) & (hz < hi)])) * 5) for lo, hi in zip((80, 250, 500, 1000, 2000, 4000), (250, 500, 1000, 2000, 4000, 8000))]

    def _respond(self, message):
        self._phase = 'Processing'
        from core.cancellation import (
            CancellationToken,
            TaskCancelled,
            cancellation_scope,
        )

        token = CancellationToken()

        with self._task_lock:
            self._task_token = token

            if self._stop.is_set():
                token.cancel()

        try:
            with self._interruption_monitor():
                with cancellation_scope(token):
                    result = self._session.respond(message)

            if token.cancelled:
                self._pending = ""

                return {
                    "ok": True,
                    "response": (
                        "Cancellation requested. Any actions "
                        "already performed may remain in effect."
                    ),
                    "cancelled": True,
                }

        except TaskCancelled:
            self._pending = ""

            return {
                "ok": True,
                "response": (
                    "Task stopped. Previously completed "
                    "actions may remain in effect."
                ),
                "cancelled": True,
            }

        finally:
            with self._task_lock:
                self._task_token = None
        response = str(result.get('response', ''))
        self._pending = re.sub(r'[*#`_]', '', response)[:2000]
        evidence = {k: result[k] for k in ('task_id','task','desktop','programming','project','research','observation') if k in result}
        return {'ok': True, 'response': response.replace('**',''), 'evidence': evidence or None}

    def submit(self, message):
        if not isinstance(message, str) or not 0 < len(message.strip()) <= 1000:
            return {'ok': False, 'error': 'Invalid instruction'}
        if not self._lock.acquire(False):
            return {'ok': False, 'error': 'AEGIS is busy'}
        try:
            self._pending = ''
            self._stop.clear()
            self._interrupted.clear()
            return self._respond(message.strip())
        except Exception as exc:
            return {'ok': False, 'error': type(exc).__name__}
        finally:
            self._phase = 'Ready'
            self._lock.release()


    def enable_voice(self):
        if not self._lock.acquire(False):
            return {'ok': False, 'error': 'AEGIS is busy'}

        try:
            self._stop.clear()
            self._interrupted.clear()
            self._voice_enabled.set()
            return {'ok': True}
        finally:
            self._lock.release()

    def wait_wake(self, threshold=0.35):
        from voice.wakeword import WakeDetector

        if not self._lock.acquire(False):
            return {'ok': False, 'error': 'AEGIS is busy'}

        try:
            if not self._voice_enabled.is_set():
                return {'ok': True, 'stopped': True}

            self._phase = 'Wake standby'

            if self._wake_detector is None:
                self._wake_detector = WakeDetector()

            detected = self._wake_detector.wait(
                self._stop, threshold=threshold
            )

            return {
                'ok': True,
                'detected': detected,
                'stopped': self._stop.is_set(),
            }

        except Exception as exc:
            return {
                'ok': False,
                'error': 'Wake detection failed: ' +
                         type(exc).__name__,
            }

        finally:
            self._phase = 'Ready'
            self._lock.release()

    def listen(self):
        import tempfile
        import numpy as np
        from voice.listener import listen

        if not self._lock.acquire(False):
            return {'ok': False, 'error': 'AEGIS is busy'}

        try:
            if not self._voice_enabled.is_set():
                return {'ok': True, 'stopped': True}

            self._pending = ''
            self._interrupted.clear()
            self._phase = 'Listening'

            def audio_activity(block, rate):
                self._spectrum(block, rate)
                self._level = min(
                    1.0,
                    float(np.sqrt(np.mean(
                        block.astype('float32') ** 2
                    ))) / 3000
                )

            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / 'input.wav'

                captured = listen(
                    path,
                    wait_seconds=20,
                    max_seconds=20,
                    stop_event=self._stop,
                    on_audio=audio_activity,
                )

                if self._stop.is_set():
                    return {'ok': True, 'stopped': True}

                if not captured:
                    return {'ok': True, 'idle': True}

                self._level = 0.0
                self._phase = 'Transcribing'

                from voice.quality import assess_transcript

                speech_result = self._speech.transcribe(path)
                speech_quality = assess_transcript(speech_result)
                transcript = speech_result["text"].strip()

            if self._stop.is_set():
                return {'ok': True, 'stopped': True}

            if speech_quality == "uncertain":
                self._pending = (
                    "I didn't catch that clearly. "
                    "Could you repeat it?"
                )

                return {
                    "ok": True,
                    "response": self._pending,
                    "transcription": "",
                    "speech_quality": "uncertain",
                }

            if speech_quality == "no_speech":
                return {'ok': True, 'idle': True}

            normalized = transcript.lower().strip(" .!?")

            if normalized in {
                "stop listening",
                "aegis stop listening",
                "goodbye aegis",
                "end conversation",
            }:
                self._voice_enabled.clear()
                self._stop.set()

                return {
                    'ok': True,
                    'stopped': True,
                    'transcription': transcript,
                }

            previous_voice = self._session.voice
            self._session.voice = True

            try:
                result = self._respond(transcript[:1000])
            finally:
                self._session.voice = previous_voice

            result['transcription'] = transcript

            if (
                self._stop.is_set()
                or self._interrupted.is_set()
            ):
                self._pending = ''

            if self._interrupted.is_set():
                result['interrupted'] = True

            return result

        except Exception as exc:
            self._voice_enabled.clear()
            self._stop.set()

            return {
                'ok': False,
                'error': 'Voice request failed: ' +
                         type(exc).__name__,
            }

        finally:
            self._level = 0.0
            self._bands = [0.0] * 6
            self._phase = 'Ready'
            self._lock.release()

    def stop_audio(self):
        self._voice_enabled.clear()
        self._stop.set()

        with self._task_lock:
            if self._task_token is not None:
                self._task_token.cancel()

        return True


    def play(self):
        import io
        import wave
        import sounddevice as sd
        import numpy as np

        if not self._lock.acquire(False):
            return {
                'ok': False,
                'error': 'AEGIS is busy',
            }

        try:
            text, self._pending = self._pending, ''

            if (
                not text
                or self._stop.is_set()
                or self._interrupted.is_set()
            ):
                return {
                    'ok': True,
                    'interrupted': self._interrupted.is_set(),
                }

            self._phase = 'Preparing speech'

            with self._interruption_monitor() as monitor:
                data = self._speech.synthesize(text)

                if (
                    self._stop.is_set()
                    or self._interrupted.is_set()
                ):
                    return {
                        'ok': True,
                        'interrupted': True,
                    }

                with wave.open(io.BytesIO(data), 'rb') as audio:
                    if audio.getsampwidth() != 2:
                        raise RuntimeError(
                            'Unsupported audio format'
                        )

                    self._phase = 'Speaking'
                    rate = audio.getframerate()
                    channels = audio.getnchannels()

                    with sd.RawOutputStream(
                        samplerate=rate,
                        channels=channels,
                        dtype='int16',
                        latency='low',
                    ) as output:

                        while True:
                            if (
                                self._stop.is_set()
                                or self._interrupted.is_set()
                            ):
                                output.abort()
                                break

                            block = audio.readframes(
                                max(1, rate // 40)
                            )

                            if not block:
                                break

                            samples = np.frombuffer(
                                block, dtype='<i2'
                            )

                            self._level = min(
                                1.0,
                                float(np.sqrt(np.mean(
                                    samples.astype(
                                        'float32'
                                    ) ** 2
                                ))) / 6000
                            )

                            self._spectrum(
                                samples, rate * channels
                            )

                            output.write(block)

                return {
                    'ok': True,
                    'interrupted': self._interrupted.is_set(),
                    'monitor_error': getattr(
                        monitor, 'error', None
                    ),
                }

        except Exception as exc:
            return {
                'ok': False,
                'error': 'Audio failed: ' +
                         type(exc).__name__,
            }

        finally:
            self._phase = 'Ready'
            self._level = 0.0
            self._bands = [0.0] * 6
            self._lock.release()


class StartupBridge(DesktopBridge):
    def __init__(self):
        super().__init__(None, None)
        self._startup_lock = threading.Lock()
        self._startup = {
            "progress": 0,
            "message": "Initializing system",
            "ready": False,
            "error": None,
        }

    def update_startup(self, progress, message,
                       ready=False, error=None):
        with self._startup_lock:
            self._startup = {
                "progress": progress,
                "message": message,
                "ready": ready,
                "error": error,
            }

    def startup_status(self):
        with self._startup_lock:
            return dict(self._startup)

    def submit(self, message):
        if not self.startup_status()["ready"]:
            return {"ok": False, "error": "Runtime not ready"}
        return super().submit(message)

    def enable_voice(self):
        if not self.startup_status()["ready"]:
            return {"ok": False, "error": "Runtime not ready"}
        return super().enable_voice()


def main():
    bridge = StartupBridge()
    closing = threading.Event()

    resources = {
        "service": None,
        "inference": None,
    }

    def initialize():
        try:
            from runtime.paths import runtime_assets

            bridge.update_startup(
                10, "Checking local runtime"
            )

            assets = runtime_assets()

            bridge.update_startup(
                25, "Optimizing for your hardware"
            )

            from runtime.performance import (
                adaptive_profile, on_battery
            )

            hardware = detect_hardware()
            profile = select_profile(hardware)

            if closing.is_set():
                return

            bridge.update_startup(
                45, "Starting local intelligence"
            )

            service = InferenceService(
                assets["executable"], assets["models"]
            )
            resources["service"] = service
            service.start()

            if closing.is_set():
                return

            inference = LocalInference(profile)
            resources["inference"] = inference

            installed = inference.installed_models()

            profile = adaptive_profile(
                hardware, installed, battery=on_battery()
            )

            inference.profile = profile

            bridge.update_startup(
                58, "Loading local AI model"
            )

            warmup = inference.warmup()

            print(
                "AEGIS runtime:",
                profile,
                "Warmup:", warmup,
                flush=True,
            )

            if closing.is_set():
                return

            bridge.update_startup(
                65, "Restoring execution environment"
            )

            from memory.store import MemoryStore

            session = AssistantSession(
                inference,
                memory=MemoryStore(
                    DATA_ROOT / "memory" / "personal.sqlite3"
                ),
            )
            session.execution.journal.recover_interrupted()

            bridge.update_startup(
                85, "Preparing offline voice"
            )

            speech = SpeechEngine(
                assets["piper"],
                whisper_model=str(assets["whisper"]),
                cpu_threads=profile["speech_threads"],
            )

            if closing.is_set():
                return

            bridge._session = session
            bridge._speech = speech

            bridge.update_startup(
                100, "Ready", ready=True
            )

        except Exception as exc:
            print("Startup failure:", repr(exc), flush=True)

            bridge.update_startup(
                0,
                "Unable to initialize A.E.G.I.S.",
                error=type(exc).__name__,
            )

    window = webview.create_window(
        "A.E.G.I.S.",
        url=(ROOT / "frontend" / "index.html").as_uri(),
        js_api=bridge,
        width=1200,
        height=720,
        min_size=(800, 540),
        background_color="#000000",
        text_select=True,
    )

    worker = threading.Thread(
        target=initialize,
        name="AEGIS-Startup",
        daemon=False,
    )

    def on_loaded():
        if worker.ident is None and not closing.is_set():
            worker.start()

    window.events.loaded += on_loaded

    try:
        webview.start(
            gui="edgechromium",
            debug=False,
        )
    finally:
        closing.set()
        bridge.stop_audio()

        if worker.ident is not None:
            worker.join()

        inference = resources["inference"]
        service = resources["service"]

        try:
            if inference is not None:
                inference.close()
        finally:
            if service is not None:
                service.stop()


if __name__ == "__main__":
    from runtime.lifecycle import SingleInstance

    instance = SingleInstance()

    try:
        main()
    finally:
        instance.close()