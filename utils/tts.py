"""Tamil / English text-to-speech with gTTS. Audio files are cached so the same message is generated only once."""

import hashlib
import os


def speak(text, lang, audio_dir):
    """Creates an mp3 for `text` and returns its file name, or None if TTS failed (e.g. no internet).
    When None is returned, the browser falls back to its own speech engine."""
    if not text:
        return None
    os.makedirs(audio_dir, exist_ok=True)
    lang = "ta" if lang == "ta" else "en"
    key = hashlib.md5(f"{lang}:{text}".encode("utf-8")).hexdigest()[:16]
    filename = f"{lang}_{key}.mp3"
    path = os.path.join(audio_dir, filename)
    if os.path.exists(path):
        return filename
    try:
        from gtts import gTTS

        gTTS(text=text, lang=lang, slow=False).save(path)
        return filename
    except Exception as exc:  # noqa: BLE001 - network errors etc.
        print("[WARN] gTTS failed:", exc)
        if os.path.exists(path):
            os.remove(path)
        return None
