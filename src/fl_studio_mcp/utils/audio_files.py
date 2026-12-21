"""Check an audio path before librosa / Basic Pitch opens it.

librosa.load() reads WAV/FLAC/OGG/AIFF through soundfile and hands anything
else to audioread, which pipes it through ffmpeg. On a file that isn't audio
(a .flp project, a video, a renamed text file) that fallback can sit waiting
on ffmpeg forever, and because the tools run inside the MCP server process the
whole server stops answering until FL / the client is restarted.

So every tool that loads an audio file calls :func:`check_audio_file` first.
It looks at the extension AND the first bytes of the file, so a renamed
non-audio file is refused too. Pure stdlib: no librosa import needed.
"""
from __future__ import annotations

import os
from typing import Optional

# Extensions the analysis tools accept. Everything except MP3 is read by
# soundfile directly; MP3 goes through ffmpeg (needs it on PATH).
AUDIO_EXTENSIONS = (".wav", ".wave", ".mp3", ".flac", ".ogg", ".oga", ".aif", ".aiff", ".aifc")


def _looks_like_audio(head: bytes, ext: str) -> bool:
    """True if the file's first bytes match its audio container."""
    if ext in (".wav", ".wave"):
        # RIFF/WAVE, RF64 (large WAV) and Sony Wave64.
        return (head[:4] in (b"RIFF", b"RF64") and head[8:12] == b"WAVE") or head[:4] == b"riff"
    if ext == ".flac":
        return head[:4] == b"fLaC"
    if ext in (".ogg", ".oga"):
        return head[:4] == b"OggS"
    if ext in (".aif", ".aiff", ".aifc"):
        return head[:4] == b"FORM" and head[8:12] in (b"AIFF", b"AIFC")
    if ext == ".mp3":
        if head[:3] == b"ID3":
            return True
        # Bare MPEG audio frame: 11-bit frame sync (0xFFE).
        return len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0
    return False


def check_audio_file(path: str) -> Optional[str]:
    """Return None if *path* is an audio file the tools can load, else an
    error message to hand back to the caller (never raises)."""
    if not path or not os.path.isfile(path):
        return "file not found: %s" % path
    ext = os.path.splitext(path)[1].lower()
    if ext not in AUDIO_EXTENSIONS:
        return ("unsupported file type %r: use an audio file (%s). Export or bounce "
                "the audio first; projects, video and other files can't be analyzed."
                % (ext or "(no extension)", ", ".join(e.lstrip(".") for e in AUDIO_EXTENSIONS)))
    try:
        if os.path.getsize(path) == 0:
            return "file is empty: %s" % path
        with open(path, "rb") as f:
            head = f.read(16)
    except OSError as e:
        return "can't read %s: %s" % (path, e)
    if not _looks_like_audio(head, ext):
        return ("%s does not look like a real %s file (its contents don't match the "
                "extension); re-export it as audio and try again." % (path, ext.lstrip(".").upper()))
    return None
