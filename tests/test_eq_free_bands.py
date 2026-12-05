"""EQ intents must not reuse a band that already holds a filter.

Regression: a high-pass band sits at 0 dB gain, so _scan_bands flagged it as
free and the next intent (e.g. remove_mud) overwrote the high-pass.
"""
from __future__ import annotations

from fl_studio_mcp import protocol
from fl_studio_mcp.music.eq_curves import db_to_norm, eq2_band_param_index
from fl_studio_mcp.tools.mixing import _scan_bands


class BandBridge:
    """Answers CMD_PLUGIN_GET_PARAM from a per-band (type string, gain dB) map."""

    def __init__(self, bands):
        self.by_param = {}
        for band, (type_s, gain_db) in bands.items():
            self.by_param[eq2_band_param_index(band, "type")] = {"s": type_s}
            self.by_param[eq2_band_param_index(band, "level")] = {"v": db_to_norm(gain_db)}

    def call(self, command, params=None):
        assert command == protocol.CMD_PLUGIN_GET_PARAM
        return dict(self.by_param[params["param"]])


def _free_by_band(bands):
    return {b["band"]: b["free"] for b in _scan_bands(BandBridge(bands), 1, 1)}


def test_filter_bands_at_zero_gain_are_not_free():
    free = _free_by_band({
        1: ("High pass", 0.0),
        2: ("Low pass", 0.0),
        3: ("Band pass", 0.0),
        4: ("Notch", 0.0),
        5: ("Peaking", 0.0),
        6: ("High shelf", 0.0),
        7: ("Disabled", 0.0),
    })
    assert free == {1: False, 2: False, 3: False, 4: False,
                    5: True, 6: True, 7: True}


def test_gain_bands_in_use_are_not_free():
    free = _free_by_band({b: ("Peaking", -2.4) for b in range(1, 8)})
    assert not any(free.values())
