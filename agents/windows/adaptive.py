"""Unified semantic and visual observation."""

from agents.windows.universal import WindowObserver
from agents.windows.visual import VisualObserver
from agents.windows.ocr import recognize


class AdaptiveObserver:
    def __init__(self, identity):
        self.identity = identity

    def observe(self, visual=False):
        result = {
            "semantic": None,
            "visual": None,
            "errors": [],
        }

        try:
            result["semantic"] = WindowObserver(
                self.identity
            ).observe()

        except Exception as exc:
            result["errors"].append({
                "method": "semantic",
                "error": type(exc).__name__,
            })

        semantic = result["semantic"]

        if visual or not semantic or not semantic["controls"]:
            try:
                observer = VisualObserver(self.identity)
                snapshot = observer.capture()
                image = snapshot.pop("image")

                try:
                    data = recognize(image)

                    observer.guard()

                    result["visual"] = {
                        "snapshot_id": snapshot["snapshot_id"],
                        "bounds": snapshot["bounds"],
                        "text": data["text"],
                        "lines": data["lines"],
                        "language": data["language"],
                        "observed_at": snapshot["observed_at"],
                    }

                finally:
                    image.close()

            except Exception as exc:
                result["errors"].append({
                    "method": "visual",
                    "error": type(exc).__name__,
                })

        result["status"] = (
            "observed"
            if (
                result["visual"] is not None
                or (
                    result["semantic"]
                    and result["semantic"]["controls"]
                )
            )
            else "unavailable"
        )

        return result
