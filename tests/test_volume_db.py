"""dB volumes must follow FL Studio's own fader curve, not 20*log10(v / 0.8)."""
import math
from types import SimpleNamespace

import pytest


def fl_db(norm, unity):
    """FL's utils.VolTodB, unrounded, with x = 1 at 0 dB."""
    return 20 * math.log10((math.exp(norm / unity * math.log(11)) - 1) * 0.1)


def fake_fl(controller):
    state = {"mixer": 0.8, "channel": 0.78125}

    def getter(key, unity):
        return lambda i, mode=0: fl_db(state[key], unity) if mode else state[key]

    controller.mixer = SimpleNamespace(
        getTrackVolume=getter("mixer", 0.8),
        setTrackVolume=lambda i, v: state.__setitem__("mixer", v))
    controller.channels = SimpleNamespace(
        getChannelVolume=getter("channel", 1.0),
        setChannelVolume=lambda i, v: state.__setitem__("channel", v))
    return state


@pytest.mark.parametrize("db", [5.5, 0.0, -0.2, -6.0, -13.3, -40.0])
def test_mixer_db_write_lands_on_the_requested_db(controller, db):
    fake_fl(controller)
    out = controller._dispatch("mixer_set_volume", {"track": 1, "value": db, "unit": "db"})
    assert out["vol_db"] == pytest.approx(db, abs=0.01)


@pytest.mark.parametrize("db", [0.0, -5.2, -20.0])
def test_channel_db_write_lands_on_the_requested_db(controller, db):
    fake_fl(controller)
    out = controller._dispatch("channel_set_volume", {"channel": 0, "value": db, "unit": "db"})
    assert out["vol_db"] == pytest.approx(db, abs=0.01)


def test_known_mixer_points(controller):
    assert controller._db_to_norm(0.0, 0.8) == pytest.approx(0.8)
    assert controller._db_to_norm(-13.32, 0.8) == pytest.approx(0.3837, abs=0.0005)


@pytest.mark.parametrize("db,norm", [(12.0, 1.0), (1e6, 1.0), (-120.0, 0.0), (-1e6, 0.0)])
def test_db_out_of_range_is_clamped(controller, db, norm):
    assert controller._db_to_norm(db, 0.8) == norm


def test_reads_report_the_db_fl_gives(controller):
    controller.mixer = SimpleNamespace(getTrackVolume=lambda i, mode=0: -13.3 if mode else 0.3837)
    assert controller._mixer_vol(1) == {"vol_norm": 0.3837, "vol_db": -13.3}
