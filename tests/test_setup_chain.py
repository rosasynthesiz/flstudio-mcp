"""fl_setup_chain: the plan reads the slot listing and the installed library.

Regression: the slot listing was stored in a local named `pl`, which shadowed
the `plugin_library` module, so `pl.list_installed()` raised
AttributeError: 'dict' object has no attribute 'list_installed'.
"""
from __future__ import annotations

import pytest
from fastmcp import Client

from fl_studio_mcp import protocol
from fl_studio_mcp.server import build_server
from fl_studio_mcp.tools import chains
from tests.conftest import FakeBridge


@pytest.mark.asyncio
async def test_setup_chain_returns_plan_for_loaded_plugins(monkeypatch):
    bridge = FakeBridge({protocol.CMD_PLUGIN_LIST: {"track": 1, "slots": [
        {"slot": 1, "name": "Fruity parametric EQ 2"},
        {"slot": 3, "name": "Fruity Limiter"},
        {"slot": 5, "name": "Fruity Reeverb 2"},
    ]}})
    monkeypatch.setattr(chains, "get_bridge", lambda: bridge)
    monkeypatch.setattr(chains.pl, "list_installed", lambda: {"found": False})

    async with Client(build_server()) as client:
        result = (await client.call_tool(
            "fl_setup_chain", {"track": 1, "chain_type": "vocal"})).data

    assert result["ok"] is True
    assert result["loaded_plugins"] == [
        "Fruity parametric EQ 2", "Fruity Limiter", "Fruity Reeverb 2"]
    assert result["configure_now"]
    assert result["library_found"] is False
