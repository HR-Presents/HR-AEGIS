
import psutil

from runtime.hardware import select_profile


def on_battery():
    try:
        battery = psutil.sensors_battery()
        return battery is not None and not battery.power_plugged
    except (OSError, AttributeError, NotImplementedError):
        return False


def adaptive_profile(hardware, installed, battery=False):
    profile = select_profile(
        hardware,
        force_cpu=battery,
    )

    installed = set(installed)

    available = hardware["available_ram_gib"]
    logical = hardware["logical_cores"]
    physical = hardware["physical_cores"]

    if profile["model"] not in installed:
        candidates = (
            ["qwen3.5:2b", "qwen3.5:0.8b"]
            if available >= 5 and hardware["ram_gib"] >= 8
            else ["qwen3.5:0.8b"]
        )

        selected = next(
            (model for model in candidates if model in installed),
            None,
        )

        if selected is None:
            raise RuntimeError(
                "No compatible local AI model installed"
            )

        profile["model"] = selected
        profile["acceleration"] = "cpu"

    if profile["acceleration"] == "cpu":
        limit = 4 if battery else 6

        profile["num_thread"] = max(
            1, min(physical, logical - 2, limit)
        )

        profile["num_batch"] = 64 if battery else 128
        profile["keep_alive"] = "2m" if battery else "10m"

    profile["speech_threads"] = max(
        1, min(physical, logical - 2, 2 if battery else 4)
    )

    profile["power_mode"] = (
        "battery" if battery else "balanced"
    )

    profile["voice_tokens"] = 160
    profile["chat_tokens"] = 768

    return profile


def response_budget(profile, voice=False):
    key = "voice_tokens" if voice else "chat_tokens"
    default = 160 if voice else 768

    return min(
        int(profile.get(key, default)),
        max(128, profile["num_ctx"] // 4),
    )
