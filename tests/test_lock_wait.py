"""Two MCP clients writing at once: the second waits for the lock instead of failing."""

import os
import subprocess
import sys
import time

import pytest

from fl_studio_mcp import safety

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX flock path")

HOLDER = """
import fcntl, sys, time
f = open(sys.argv[1], "a+b")
fcntl.flock(f.fileno(), fcntl.LOCK_EX)
print("locked", flush=True)
time.sleep(float(sys.argv[2]))
"""


def _hold_lock(tmp_path, seconds):
    """Start a separate process that holds undo.lock for `seconds`."""
    proc = subprocess.Popen([sys.executable, "-c", HOLDER, str(tmp_path / "undo.lock"), str(seconds)],
                            stdout=subprocess.PIPE, text=True)
    assert proc.stdout.readline().strip() == "locked"
    return proc


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(safety, "_DIR", tmp_path)
    monkeypatch.setattr(safety, "_PATH", tmp_path / "changelog.jsonl")
    monkeypatch.setattr(safety, "_log", safety.ChangeLog())
    monkeypatch.setattr(safety, "_dry_run", False)
    return tmp_path


def test_waits_for_other_client(isolated):
    write = safety._serialized(lambda: "done")
    holder = _hold_lock(isolated, 0.3)
    try:
        start = time.monotonic()
        assert write() == "done"
        assert time.monotonic() - start >= 0.2
    finally:
        holder.wait()


def test_gives_up_after_wait_time(isolated, monkeypatch):
    monkeypatch.setattr(safety, "_LOCK_WAIT", 0.2)
    write = safety._serialized(lambda: "done")
    holder = _hold_lock(isolated, 2)
    try:
        start = time.monotonic()
        with pytest.raises(BlockingIOError):
            write()
        assert time.monotonic() - start < 1.5
    finally:
        holder.kill()
        holder.wait()
