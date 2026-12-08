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
        from voice.quality import assess_transcript

        message = transcript["text"]
        quality = assess_transcript(transcript)

        if quality == "uncertain":
            return {
                "status": "uncertain",
                "response": (
                    "I didn't catch that clearly. "
                    "Could you repeat it?"
                ),
                "transcription": "",
            }

        if quality == "no_speech":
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
