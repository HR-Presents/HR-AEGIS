import os
import sys
import threading
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

import webview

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
        self._pending = ''

    def activity(self):
        return {'phase': self._phase, 'level': self._level}

    def _respond(self, message):
        self._phase = 'Processing'
        result = self._session.respond(message)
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
            return self._respond(message.strip())
        except Exception as exc:
            return {'ok': False, 'error': type(exc).__name__}
        finally:
            self._phase = 'Ready'
            self._lock.release()

    def listen(self):
        import tempfile, wave, sounddevice as sd, numpy as np
        if not self._lock.acquire(False):
            return {'ok': False, 'error': 'AEGIS is busy'}
        try:
            self._pending = ''
            self._stop.clear()
            self._phase = 'Listening'
            chunks = []
            with sd.InputStream(samplerate=16000, channels=1, dtype='int16', blocksize=800) as stream:
                for _ in range(120):
                    block, overflow = stream.read(800)
                    if overflow:
                        raise RuntimeError('Audio overflow')
                    chunks.append(block.copy())
                    self._level = min(1.0, float(np.sqrt(np.mean(block.astype('float32')**2)))/3000)
            self._level = 0.0
            self._phase = 'Transcribing'
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / 'input.wav'
                with wave.open(str(path), 'wb') as out:
                    out.setnchannels(1); out.setsampwidth(2); out.setframerate(16000)
                    out.writeframes(np.concatenate(chunks).tobytes())
                transcript = self._speech.transcribe(path)['text'].strip()
            if not transcript:
                return {'ok': False, 'error': 'No speech detected. Try again.'}
            result = self._respond(transcript[:1000])
            result['transcription'] = transcript
            return result
        except Exception as exc:
            return {'ok': False, 'error': 'Voice request failed: ' + type(exc).__name__}
        finally:
            self._level = 0.0
            self._phase = 'Ready'
            self._lock.release()

    def stop_audio(self):
        self._stop.set()
        return True

    def play(self):
        import io, wave, sounddevice as sd, numpy as np
        if not self._lock.acquire(False):
            return {'ok': False, 'error': 'AEGIS is busy'}
        try:
            text, self._pending = self._pending, ''
            if not text or self._stop.is_set():
                return {'ok': True}
            self._phase = 'Preparing speech'
            data = self._speech.synthesize(text)
            with wave.open(io.BytesIO(data), 'rb') as audio:
                if audio.getsampwidth() != 2:
                    raise RuntimeError('Unsupported audio format')
                self._phase = 'Speaking'
                with sd.RawOutputStream(samplerate=audio.getframerate(), channels=audio.getnchannels(), dtype='int16') as output:
                    while not self._stop.is_set():
                        block = audio.readframes(max(1,audio.getframerate()//20))
                        if not block: break
                        self._level = min(1.0,float(np.sqrt(np.mean(np.frombuffer(block,dtype='<i2').astype('float32')**2)))/6000)
                        output.write(block)
            return {'ok': True}
        except Exception as exc:
            return {'ok': False, 'error': 'Audio failed: ' + type(exc).__name__}
        finally:
            self._phase = 'Ready'
            self._level = 0.0
            self._lock.release()


def main():
    source = Path(os.environ["AEGIS_DEV_SOURCE"])
    executable = next(
        (source / "inference-engine").rglob("ollama.exe")
    )
    models = source / "models"

    profile = select_profile(detect_hardware())
    service = InferenceService(executable, models)
    inference = None

    try:
        service.start()
        inference = LocalInference(profile)
        session = AssistantSession(inference)
        candidates = sorted(
            (source / "assets").rglob("*.onnx")
        )
        voices = [
            p for p in candidates
            if Path(str(p) + ".json").is_file()
        ]

        if not voices:
            raise RuntimeError("Piper voice model not found")

        speech = SpeechEngine(voices[0])
        bridge = DesktopBridge(session, speech)
        print("Offline voice ready:", voices[0].name, flush=True)

        window = webview.create_window(
            "A.E.G.I.S.",
            url=(ROOT / "frontend" / "index.html").as_uri(),
            js_api=bridge,
            width=1200,
            height=720,
            min_size=(800, 540),
            background_color="#101112",
            text_select=True
        )

        webview.start(
            gui="edgechromium",
            debug=False
        )

    finally:
        if inference is not None:
            inference.close()
        service.stop()


if __name__ == "__main__":
    main()
