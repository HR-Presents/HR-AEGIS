"""Shared voice conversation pipeline."""

from core.assistant import respond


class VoiceConversation:
    def __init__(self, inference, speech):
        self.inference = inference
        self.speech = speech

    def handle_audio(self, audio_path):
        transcript = self.speech.transcribe(audio_path)
        message = transcript["text"]

        if not message:
            return {
                "status": "no_speech",
                "transcription": "",
            }

        result = respond(self.inference, message)

        return {
            "status": "answered",
            "transcription": message,
            "response": result["response"],
            "model": result["model"],
        }
