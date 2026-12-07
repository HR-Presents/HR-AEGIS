"""Voice adapter for the shared intelligence engine."""

from core.assistant import AssistantSession


class VoiceConversation:
    def __init__(self, inference, speech):
        self.speech = speech
        self.session = AssistantSession(
            inference, voice=True
        )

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

        result = self.session.respond(message)

        return {
            **result,
            "status": "answered",
            "transcription": message,
        }
