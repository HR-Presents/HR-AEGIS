"""Context-aware local voice conversation."""

from collections import deque

SYSTEM = (
    "You are A.E.G.I.S., developed by HR-Presents. "
    "You are a local voice-first AI assistant. "
    "Respond naturally in one to three short sentences. "
    "Use plain spoken English without markdown. "
    "Never claim to execute actions without verified evidence."
)


class VoiceConversation:
    def __init__(self, inference, speech):
        self.inference = inference
        self.speech = speech
        self.history = deque(maxlen=8)

    def handle_audio(self, audio_path):
        transcript = self.speech.transcribe(audio_path)
        message = transcript["text"]

        if not message:
            return {
                "status": "no_speech",
                "transcription": "",
            }

        if message.lower().strip(" .!?") in {
            "stop listening",
            "aegis stop listening",
            "exit",
            "goodbye aegis",
        }:
            return {
                "status": "stop",
                "transcription": message,
            }

        messages = [
            {"role": "system", "content": SYSTEM},
            *self.history,
            {"role": "user", "content": message},
        ]

        while True:
            try:
                result = self.inference.chat(messages)
                break
            except ValueError:
                if not self.history:
                    raise

                self.history.popleft()

                if self.history:
                    self.history.popleft()

                messages = [
                    {"role": "system", "content": SYSTEM},
                    *self.history,
                    {"role": "user", "content": message},
                ]

        answer = result["response"]

        self.history.append({
            "role": "user",
            "content": message,
        })

        self.history.append({
            "role": "assistant",
            "content": answer,
        })

        return {
            "status": "answered",
            "transcription": message,
            "response": answer,
            "model": result["model"],
        }
