"""Flashback: the owner's own real entries are not field copies of his recorded lineups."""
import flashback as fb


def test_own_entries_are_not_counted_as_copies():
    a, b = tuple("abcdefghi"), tuple("abcdefghj")
    entries = [(1, "alexdk (1/20)", 200.0, []), (2, "AlexDK (2/20)", 200.0, []), (3, "other", 200.0, []),
               (4, "someone", 150.0, []), (5, "nolineup", 100.0, [])]
    ids_all = [a, a, a, b, None]
    ok = [0, 1, 2, 3]
    # before the fix lineup a showed 3 copies (two of them the owner's own entries) and its prize was split 4 ways
    assert fb.our_dup_counts([a, b], entries, ids_all, ok, "alexdk").tolist() == [2.0, 2.0]
    # player order does not matter; with no username every real entry counts, as before
    assert fb.our_dup_counts([tuple(reversed(a))], entries, ids_all, ok, None).tolist() == [4.0]


def test_model_view_defaults_to_the_live_props_weight():
    import inspect
    assert 'default=1.0' in [l for l in inspect.getsource(fb.main).splitlines() if '"--props"' in l][0]
