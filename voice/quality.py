"""Conservative speech-quality screening."""

import math
import re


def assess_segments(segments):
    accepted = []
    rejected = 0

    for segment in segments:
        text = segment.text.strip()

        if not text:
            continue

        logprob = float(segment.avg_logprob)
        silence = float(segment.no_speech_prob)
        compression = float(segment.compression_ratio)

        metrics = (logprob, silence, compression)

        if not all(math.isfinite(x) for x in metrics):
            rejected += 1
            continue

        if (
            logprob < -1.0
            or silence > 0.65
            or compression > 2.4
        ):
            rejected += 1
            continue

        accepted.append(text)

    text = " ".join(accepted).strip()

    if rejected:
        status = "uncertain"
    elif not text:
        status = "no_speech"
    else:
        status = "accepted"

    return {
        "text": text,
        "quality": status,
        "rejected_segments": rejected,
    }


def assess_transcript(transcript):
    text = transcript.get("text", "").strip()
    quality = transcript.get("quality", "accepted")

    if quality not in {"accepted", "no_speech"}:
        return "uncertain"

    if not text:
        return "no_speech"

    if len(text) > 1000:
        return "uncertain"

    words = re.findall(r"\w+", text.casefold())

    if not words:
        return "no_speech"

    if len(words) >= 6:
        if len(set(words)) == 1:
            return "uncertain"

    return "accepted"
