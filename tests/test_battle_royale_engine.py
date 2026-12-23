"""Pick engine and strategy lab for Battle Royale: jobs/battle_royale_engine.py and jobs/battle_royale_lab.py."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import battle_royale as br              # noqa: E402
import battle_royale_engine as eng      # noqa: E402
import battle_royale_lab as lab         # noqa: E402
from test_battle_royale import DK, random_pool   # noqa: E402


def setup(rooms=120):
    pool = random_pool(teams=10, sims=200)
    adp = br.vorp_board(pool, DK)
    contest = br.make_contest("opening-drive")
    field = br.field_report(pool, br.draft_rooms(pool, adp, DK, rooms, np.random.default_rng(2)), DK, contest)
    return pool, adp, contest, field


def test_engine_scores_match_the_core_and_fits_follows_the_slots():
    pool, adp, contest, field = setup()
    e = eng.Engine(pool, DK, adp, eng.lines(field["sorted"], contest["entries"], 3))
    ro = br.draft_rooms(pool, adp, DK, 30, np.random.default_rng(5)).reshape(-1, 7)
    assert np.allclose(e.scores(ro), br.roster_scores(ro.reshape(30, 6, 7), pool, DK), atol=1e-3)
    #            QB RB WR TE
    assert e.fits([1, 1, 2, 1], 0) and e.fits([1, 1, 2, 1], 1)          # flex and bench both open
    assert not e.fits([2, 1, 2, 1], 0)                                  # a third quarterback has nowhere to go
    assert e.fits([2, 1, 2, 1], 3) and not e.fits([2, 2, 2, 1], 1)      # QB on the bench: one flex left, then full
    assert e.fits([0, 2, 3, 1], 0) and not e.fits([0, 2, 3, 1], 2)      # flex and bench used: only the missing QB fits
    line = eng.lines(field["sorted"], contest["entries"], 3)
    assert line.shape == (200,) and (line >= np.median(field["sorted"], axis=0)).all()


def test_engine_drafts_legal_rooms_and_beats_the_default_rank_in_its_own_sims():
    pool, adp, contest, field = setup(rooms=400)
    rows = eng.lab_rows(pool, DK, adp, field, contest, rooms=8, which=[0, 1, 2])
    assert [r[0] for r in rows] == ["Pick engine"] * 3 and all(callable(r[2]["fn"]) for r in rows)
    assert len(eng.lab_rows(pool, DK, adp, field, contest, rooms=8)) == len(eng.VARIANTS)
    hero = {k: v for k, v in rows[1][2].items() if k != "rooms"}
    got, base = [], []
    for seat in (0, 3, 5):
        ro = br.draft_rooms(pool, adp, DK, 8, np.random.default_rng(seat), hero={**hero, "seat": seat})
        assert all(len(set(room.ravel().tolist())) == 42 for room in ro)
        assert br.can_sit(ro.reshape(-1, 7), pool, DK).any(1).all()     # every roster is a legal seven
        got.append(br.payouts_multi(br.roster_scores(ro[:, [seat], :], pool, DK), field["sorted"], [br.payout_vector(11800, "1-118:1")])[0].mean())
        ref = br.draft_rooms(pool, adp, DK, 8, np.random.default_rng(seat), hero={"board": adp, "seat": seat})
        base.append(br.payouts_multi(br.roster_scores(ref[:, [seat], :], pool, DK), field["sorted"], [br.payout_vector(11800, "1-118:1")])[0].mean())
    assert np.mean(got) > np.mean(base)


def test_engine_last_pick_avoids_a_seven_the_field_already_has():
    pool, adp, contest, field = setup()
    order = np.argsort(adp)
    pos = pool["pos"]
    take = lambda p, n: [int(i) for i in order if pos[i] == p][:n]
    mine = take("QB", 1) + take("RB", 2) + take("WR", 2) + take("TE", 1)
    avail = np.ones(len(pos), dtype=bool)
    avail[mine] = False
    plain = eng.Engine(pool, DK, adp, eng.lines(field["sorted"], contest["entries"], 3))
    first, ranked = plain.choose(avail, [mine] + [[] for _ in range(5)], 36, 0, explain=True)
    assert len(ranked) >= 2 and ranked[0][1] == first
    from collections import Counter
    twin = Counter(br.roster_keys(np.array([mine + [first]])))
    wary = eng.Engine(pool, DK, adp, eng.lines(field["sorted"], contest["entries"], 3), keys=(twin, 1000), entries=11800)
    assert wary.choose(avail, [mine] + [[] for _ in range(5)], 36, 0) != first


def test_lab_runs_a_week_and_summarizes(tmp_path):
    pool, adp, contest, field = setup()
    act = pool["X"][:, 7].astype(np.float64)                             # one sim plays the part of the real results
    rows, fld = lab.run_week(pool, adp, act, DK, contest, rooms=150, hero_rooms=12, seed=3)
    assert len(rows) == 25 and {"Control", "Room plan", "Board", "Quarterback", "Tight end", "Start", "Stacking", "Seventh pick"} == {r["group"] for r in rows.values()}
    ctl = rows["Default rank, exactly"]
    assert 0 <= ctl["pod"] <= 1 and 0 <= ctl["dup"] <= 1 and ctl["a_pts"] is not None
    rows2, _ = lab.run_week(pool, adp, None, DK, contest, rooms=150, hero_rooms=12, seed=4)
    assert rows2["Default rank, exactly"]["a_pts"] is None
    summ = lab.summarize([{"slate": "DK-2026-04-main", "rows": rows}, {"slate": "DK-2026-05-main", "rows": rows2}], contest)
    s = {x["strategy"]: x for x in summ}["Default rank, exactly"]
    assert s["weeks"] == 2 and s["graded"] == 1 and s["podium_se"] is not None and "actual_pts" in s
    args = lab.parse_args(["--season", "2026", "--weeks", "4-5", "--hero-rooms", "12"])
    lab.write_md(tmp_path / "lab.md", summ, [{"slate": "DK-2026-04-main"}, {"slate": "DK-2026-05-main"}], contest, DK, args)
    md = (tmp_path / "lab.md").read_text()
    assert "Success measure" in md and "## Seventh pick" in md and "1 time in 3,933" in md


def test_board_data_file(tmp_path):
    import base64, json
    import battle_royale_board as bb
    pool, adp, contest, field = setup()
    data = bb.build({"slate_key": "DK-2026-13-main"}, pool, adp, contest, field_size=600, pods=(6, 12))
    assert len(data["players"]) <= 255 and [r["teams"] for r in data["rooms"]] == [6, 12]
    first = data["players"][0]
    x = np.frombuffer(base64.b64decode(first["x"]), dtype=np.uint8)
    i = list(pool["name"]).index(first["n"])
    assert first["adp"] == 1.0 and len(x) == 200 and np.abs(x * bb.STEP - pool["X"][i]).max() <= bb.STEP / 2 + 1e-6
    room = data["rooms"][0]
    line = np.frombuffer(base64.b64decode(room["line3"]), dtype=np.uint16) / 10.0
    assert len(line) == 200 and len(room["rank"]) == len(data["players"])
    sevens = np.frombuffer(base64.b64decode(room["sevens"]), dtype=np.uint32)
    assert 0 < len(sevens) <= room["field"] and (np.diff(sevens.astype(np.int64)) >= 0).all()
    h = 2166136261                                                     # the browser's hash: two bytes per player, low first
    for b in (1, 0, 2, 0, 300 & 255, 300 >> 8):
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    assert int(bb.fnv(np.array([[1, 2, 300]], dtype=np.uint16))[0]) == h
    path = bb.write(data, tmp_path)
    recs = json.loads(path.read_text())
    assert recs[0]["kind"] == "meta" and recs[0]["podium"] == 3 and sum(r["kind"] == "player" for r in recs) == len(data["players"])
    assert len(path.read_text().splitlines()) == len(recs) + 2          # one record per line


def test_room_plan_keeps_its_rules_and_the_browser_drafts_the_same_way(tmp_path):
    import json, shutil, subprocess
    import battle_royale_board as bb
    pool, adp, contest, field = setup()
    hero = eng.plan_hero(pool, adp, DK)
    for seat in range(6):
        mine = br.draft_rooms(pool, adp, DK, 20, np.random.default_rng(seat), hero={**hero, "seat": seat})[:, seat]
        pos = pool["pos"][mine]
        assert ((pos == "RB").sum(1) <= 2).all() and ((pos == "QB").sum(1) == 1).all() and ((pos == "TE").sum(1) >= 1).all()
        assert ((pos[:, :6] == "QB").sum(1) == 1).all()                # a full starting six before the bench
    node = shutil.which("node")
    if not node:
        return
    data = bb.build({"slate_key": "DK-2026-13-main"}, pool, adp, contest, field_size=600, pods=(6, 12))
    assert "plan" in data["rooms"][0] and "plan" not in data["rooms"][1]
    path = bb.write(data, tmp_path)
    # one draft: the other seats take the room's order, our seat asks the engine; the same draft in Python must match
    js = tmp_path / "run.js"
    js.write_text("""
const E = require(process.argv[2]), D = E.BRData(JSON.parse(require("fs").readFileSync(process.argv[3], "utf8"))), room = D.rooms[0], out = [];
for (let seat = 0; seat < 6; seat++) {
  const eng = E.BREngine(D, room, 5), avail = D.players.map(() => true), by = [[], [], [], [], [], []];
  for (let k = 0; k < 42; k++) {
    const s = eng.seatAt(k), ok = eng.allowed(eng.countsOf(by)[s]); let pick = -1;
    if (s === seat) pick = eng.choose(avail, by, k, seat, { rolls: 1 }).best;
    else { let b = 1e18; D.players.forEach((p, i) => { if (avail[i] && ok[p.pc] && room.plan.room[i] < b) { b = room.plan.room[i]; pick = i; } }); }
    avail[pick] = false; by[s].push(pick);
  }
  out.push(by[seat].map(i => D.players[i].n));
}
console.log(JSON.stringify(out));
""")
    root = Path(__file__).resolve().parents[1]
    got = json.loads(subprocess.run([node, str(js), str(root / "web" / "assets" / "draft-engine.js"), str(path)], check=True, capture_output=True, text=True).stdout)
    order = eng.plan_boards(pool, adp, DK)[2]
    for seat in range(6):
        ro = br.draft_rooms(pool, order, DK, 1, np.random.default_rng(0), noise=0.0, stack_pull=0.0, te_flex=0.0, hero={**hero, "seat": seat})
        assert got[seat] == [pool["name"][i] for i in ro[0, seat]], seat


def test_a_thin_slate_drops_only_the_rooms_it_cannot_fill():
    import battle_royale_board as bb
    pool, adp, contest, field = setup()
    orig, notes = br.draft_rooms, []
    def thin(p, a, fmt, *k, **kw):                                     # week 16 of 2026: 8 games could not fill 12-person rooms
        if fmt.teams >= limit:
            raise SystemExit("draft ran out of players")
        return orig(p, a, fmt, *k, **kw)
    try:
        br.draft_rooms, limit = thin, 12
        data = bb.build({"slate_key": "DK-2026-16-main"}, pool, adp, contest, field_size=300, pods=(6, 12), log=notes.append)
        assert [r["teams"] for r in data["rooms"]] == [6] and any("12-person rooms left out" in n for n in notes)
        limit = 2
        try:
            bb.build({"slate_key": "DK-2026-16-main"}, pool, adp, contest, field_size=300, pods=(6, 12))
            assert False, "no room size left must stop the build"
        except SystemExit:
            pass
    finally:
        br.draft_rooms = orig


def test_market_lean_and_reach_limit():
    pool, adp, contest, field = setup()
    mk = eng.market_points(pool, adp)
    for p in ("QB", "RB", "WR", "TE"):
        idx = np.flatnonzero(pool["pos"] == p)
        idx = idx[np.argsort(adp[idx])]
        assert (np.diff(mk[idx]) <= 1e-9).all()                       # never rises as the rank falls
        assert abs(mk[idx].sum() - pool["proj"][idx].sum()) < 1e-6    # same total, re-spread
    half = eng.shrink_pool(pool, adp, 0.5)
    want = np.clip((0.5 * np.maximum(pool["proj"], 0.1) + 0.5 * mk) / np.maximum(pool["proj"], 0.1), 0.5, 2.0) * pool["proj"]
    assert np.allclose(half["proj"], want) and np.allclose(half["X"].mean(1), pool["X"].mean(1) * want / np.maximum(pool["proj"], 1e-9), rtol=1e-3, atol=1e-3)
    assert eng.shrink_pool(pool, adp, 0.0) is pool
    line = eng.lines(field["sorted"], contest["entries"], 118)
    avail = np.ones(len(adp), dtype=bool)
    held = eng.Engine(pool, DK, adp, line, reach=2)
    assert adp[held.choose(avail, [[] for _ in range(6)], 0, 0)] <= 3
    late = adp.copy(); late[np.argmin(held.rank)] = 200.0              # our favourite sits far down the default rank
    assert eng.Engine(pool, DK, late, line, reach=6).choose(avail, [[] for _ in range(6)], 0, 0) != int(np.argmin(held.rank))


def test_site_draft_board_is_owner_only_and_matches_the_engine():
    root = Path(__file__).resolve().parents[1]
    shell = (root / "web" / "assets" / "shell.js").read_text()
    owner = shell[shell.index("const OWNER_PAGES"):].split("\n", 1)[0]
    member = shell[shell.index("const MEMBER_PAGES"):].split("\n", 1)[0]
    assert '"draft.html"' in owner and '"draft.html"' in member, "the draft board is the owner's own: signed in and owner only"
    nav = [l for l in shell.split("\n") if '"draft.html", "Draft board"' in l]
    assert len(nav) == 1 and "isOwner()" in nav[0]
    page = (root / "web" / "draft.html").read_text()
    assert 'content="noindex"' in page and "assets/draft-engine.js" in page and "data/draft_board.json" in (root / "web" / "draft.js").read_text()
    for public in ("index.html", "signup.html", "terms.html", "privacy.html"):
        assert "draft.html" not in (root / "web" / public).read_text(), public      # nothing public points into the tool
    # one engine, two homes: the site script and the standalone board carry the same text
    alone = (root / "jobs" / "battle_royale_board.html").read_text().split('<script id="engine">\n', 1)[1].split("</script>", 1)[0]
    site = (root / "web" / "assets" / "draft-engine.js").read_text()
    assert site.endswith(alone) and site.index(alone) < 400


def test_board_lists_every_draftkings_player(tmp_path):
    """A player DraftKings lets you draft must be on the board even when our numbers drop him (e.g. listed out on
    Tuesday, active on Sunday), so his pick can be marked; and a pool bigger than 255 players must work."""
    import base64, csv
    import battle_royale_board as bb
    pool, adp, contest, field = setup()
    order = np.argsort(adp)
    path = tmp_path / "snake.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Position", "Name + ID", "Name", "ID", "Roster Position", "Salary", "Game Info", "TeamAbbrev", "AvgPointsPerGame", "Status"])
        for k, i in enumerate(order):
            t, o = pool["team"][i], pool["opp"][i]
            w.writerow([pool["pos"][i], "", pool["name"][i], k, "", k + 2, f"{t}@{o} 12/06/2026 01:00PM ET", t, 0, ""])
        w.writerow(["WR", "", "Christian Watson", 999, "", 1, "GB@NO 12/06/2026 01:00PM ET", "GB", 19.4, "Q"])   # ranked first, no numbers
        for k in range(300):                                                                          # a long tail
            w.writerow(["TE", "", f"Depth Player {k}", 1000 + k, "", 500 + k, "GB@NO 12/06/2026 01:00PM ET", "NO", 0, "O" if k % 2 else ""])
        w.writerow(["K", "", "A Kicker", 5000, "", 3, "GB@NO 12/06/2026 01:00PM ET", "GB", 7, ""])        # not a Battle Royale position
    snake = bb.read_snake(path)
    assert len(snake) == len(adp) + 301 and {r["pos"] for r in snake} <= {"QB", "RB", "WR", "TE"}
    w = next(r for r in snake if r["name"] == "Christian Watson")
    assert (w["team"], w["opp"], w["status"]) == ("GB", "NO", "Q")
    data = bb.build({"slate_key": "DK-2026-13-main"}, pool, adp, contest, field_size=600, pods=(6,), snake=snake)
    P = data["players"]
    assert len(P) == len(snake) > 255 and [p["adp"] for p in P] == list(range(1, len(P) + 1))
    assert P[0]["n"] == "Christian Watson" and P[0]["nos"] == 1 and P[0]["proj"] == 0 and P[0]["s"] == "Q"
    assert not any(np.frombuffer(base64.b64decode(P[0]["x"]), dtype=np.uint8))
    assert sum(1 for p in P if not p.get("nos")) == len(adp)                # everyone we have numbers for kept them
    room = data["rooms"][0]
    assert room["rank"][0] == 999.0 and len(room["rank"]) == len(P)
    sev = np.frombuffer(base64.b64decode(room["sevens"]), dtype=np.uint32)
    assert len(sev) > 0                                                     # field sevens map onto the longer list


def test_board_shows_a_questionable_players_play_chance():
    import battle_royale_board as bb
    pool, adp, contest, field = setup()
    pool = dict(pool)
    i = int(np.argmin(adp))
    pool["play"] = np.ones(len(adp)); pool["play"][i] = 0.68
    pool["proj_play"] = pool["proj"] / pool["play"]
    data = bb.build({"slate_key": "DK-2026-13-main"}, pool, adp, contest, field_size=300, pods=(6,))
    rec = next(r for r in data["players"] if r["n"] == pool["name"][i])
    assert rec["pl"] == 0.68 and rec["pi"] == round(float(pool["proj_play"][i]), 1)
    assert sum("pl" in r for r in data["players"]) == 1
    root = Path(__file__).resolve().parents[1]
    for f in ("web/draft.js", "jobs/battle_royale_board.html"):
        assert '" if he does"' in (root / f).read_text()


def test_board_field_skips_players_who_are_out_and_pages_can_mark_one_out():
    import battle_royale_board as bb
    pool, adp, contest, field = setup()
    pool = dict(pool)
    i = int(np.argmin(adp))                                            # the first player off the board is ruled out
    pool["play"] = np.ones(len(adp)); pool["play"][i] = 0.0
    pool["proj_play"] = pool["proj"].copy()
    seen = []
    orig = br.draft_rooms
    try:
        br.draft_rooms = lambda p, a, *k, **kw: (seen.append(np.asarray(a).copy()), orig(p, a, *k, **kw))[1]
        bb.build({"slate_key": "DK-2026-13-main"}, pool, adp, contest, field_size=300, pods=(6, 12))
    finally:
        br.draft_rooms = orig
    assert len(seen) == 2 and all(a[i] > np.delete(a, i).max() for a in seen)   # last on the field's board, plan or not
    seen = seen[1:]                                                    # 12-person rooms still draft from the default rank
    assert (np.delete(seen[0], i) == np.delete(adp, i)).all()          # nobody else moves
    root = Path(__file__).resolve().parents[1]
    for f in ("web/draft.js", "jobs/battle_royale_board.html"):
        txt = (root / f).read_text()
        assert 'id="outBtn"' in (root / ("web/draft.html" if f.startswith("web") else f)).read_text() and "function applyOut" in txt
    eng_js = (root / "web" / "assets" / "draft-engine.js").read_text()
    assert "p.pl === 0" in eng_js and "pl: p.pl" in eng_js             # the play chance reaches the page and the field
