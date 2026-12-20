from fl_studio_mcp.music.vst_intents import pick_param, resolve_intent


def test_resonance_intent_matches_standalone_q_not_substrings():
    spec = resolve_intent("more_resonance")
    assert spec is not None

    params = [
        {"i": 0, "name": "EQ"},
        {"i": 1, "name": "Filter Freq"},
        {"i": 2, "name": "Square"},
        {"i": 3, "name": "Filter Q"},
    ]
    picked = pick_param(params, spec["keywords"])
    assert picked is not None
    assert picked["name"] == "Filter Q"


def test_resonance_intent_returns_none_when_only_q_substrings_exist():
    spec = resolve_intent("less_resonance")
    assert spec is not None

    params = [
        {"i": 0, "name": "EQ"},
        {"i": 1, "name": "Filter Freq"},
        {"i": 2, "name": "Sequencer"},
        {"i": 3, "name": "Quality"},
    ]
    assert pick_param(params, spec["keywords"]) is None


def test_resonance_intent_matches_exact_q_param():
    spec = resolve_intent("more_resonance")
    assert spec is not None

    params = [
        {"i": 0, "name": "Freq"},
        {"i": 1, "name": "Q"},
    ]
    picked = pick_param(params, spec["keywords"])
    assert picked is not None
    assert picked["name"] == "Q"


def test_pick_param_handles_tied_scores_without_comparing_dicts():
    params = [
        {"name": "Filter A Cutoff"},
        {"name": "Filter B Cutoff"},
    ]
    picked = pick_param(params, ("cutoff",))
    assert picked == {"name": "Filter A Cutoff"}
