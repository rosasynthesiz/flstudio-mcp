"""Audio tools refuse non-audio files up front instead of hanging the server.

librosa falls back to ffmpeg for anything soundfile can't read, and on a file
that isn't audio that can block forever. These tests check the guard refuses
such files before any analysis code runs (no librosa needed), and that real
audio headers still pass.
"""
from __future__ import annotations

import struct

import pytest
from fastmcp import Client

from fl_studio_mcp.server import build_server
from fl_studio_mcp.tools import audio, mixing
from fl_studio_mcp.utils.audio_files import check_audio_file
from tests.conftest import FakeBridge


def _wav_bytes():
    data = b"\x00\x00" * 8
    fmt = struct.pack("<HHIIHH", 1, 1, 44100, 88200, 2, 16)
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body


@pytest.mark.parametrize("name, content", [
    ("ok.wav", _wav_bytes()),
    ("ok.mp3", b"ID3\x04\x00\x00\x00\x00\x00\x00" + b"\x00" * 16),
    ("bare.mp3", b"\xff\xfb\x90\x64" + b"\x00" * 16),
    ("ok.flac", b"fLaC\x00\x00\x00\x22" + b"\x00" * 16),
    ("ok.ogg", b"OggS\x00\x02" + b"\x00" * 16),
    ("ok.aiff", b"FORM\x00\x00\x00\x10AIFF" + b"\x00" * 16),
    ("UPPER.WAV", _wav_bytes()),
])
def test_real_audio_passes(tmp_path, name, content):
    p = tmp_path / name
    p.write_bytes(content)
    assert check_audio_file(str(p)) is None


@pytest.mark.parametrize("name, content, needle", [
    ("song.flp", b"FLhd\x06\x00\x00\x00", "unsupported file type"),
    ("clip.mp4", b"\x00\x00\x00\x18ftypmp42", "unsupported file type"),
    ("noext", b"RIFF\x00\x00\x00\x00WAVE", "unsupported file type"),
    ("fake.wav", b"this is not audio at all", "does not look like"),
    ("fake.mp3", b"<html>not an mp3</html>", "does not look like"),
    ("empty.wav", b"", "empty"),
])
def test_non_audio_refused(tmp_path, name, content, needle):
    p = tmp_path / name
    p.write_bytes(content)
    err = check_audio_file(str(p))
    assert err and needle in err


def test_missing_file(tmp_path):
    assert "file not found" in check_audio_file(str(tmp_path / "nope.wav"))


def _boom(*_a, **_k):
    raise AssertionError("analysis must not run on a non-audio file")


@pytest.mark.asyncio
@pytest.mark.parametrize("tool, arg", [
    ("fl_reference_match", "reference_audio_path"),
    ("fl_analyze_audio", "path"),
    ("fl_extract_melody", "path"),
    ("fl_extract_chords", "path"),
    ("fl_extract_drums", "path"),
])
async def test_tools_refuse_before_loading(tmp_path, monkeypatch, tool, arg):
    for fn in ("analyze_bands", "audio_analyze", "audio_extract_melody", "audio_extract_chords"):
        monkeypatch.setattr(audio, fn, _boom)
    p = tmp_path / "project.flp"
    p.write_bytes(b"FLhd\x06\x00\x00\x00")
    async with Client(build_server()) as client:
        r = (await client.call_tool(tool, {arg: str(p)})).data
    assert r["ok"] is False
    assert "unsupported file type" in r["error"]


@pytest.mark.asyncio
async def test_eq_intent_on_pro_q_points_to_working_tools(monkeypatch):
    monkeypatch.setattr(mixing, "get_bridge", lambda: FakeBridge())
    monkeypatch.setattr(mixing, "_plugin_name_at", lambda *_a: "FabFilter Pro-Q 4")
    async with Client(build_server()) as client:
        r = (await client.call_tool("fl_apply_eq_intent",
                                    {"track": 1, "slot": 0, "intent": "remove_mud"})).data
    assert r["ok"] is False
    assert "fl_plugin_find_params" in r["guidance"]
