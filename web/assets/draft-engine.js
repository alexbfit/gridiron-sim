/* GameTime Win: Battle Royale pick engine for the owner's draft board (web/draft.html). The same text is embedded in
   jobs/battle_royale_board.html and mirrors jobs/battle_royale_engine.py; tests/test_battle_royale_engine.py keeps them in step. */
/* The pick engine. Mirrors jobs/battle_royale_engine.py: keep the two in step. */
var POS = ["QB", "RB", "WR", "TE"];
function b64bytes(s) { var b = atob(s), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; }
function BRData(recs) {
  var meta = recs.filter(function (r) { return r.kind === "meta"; })[0];
  var players = recs.filter(function (r) { return r.kind === "player"; }).map(function (p) {
    return { n: p.n, p: p.p, t: p.t, o: p.o, adp: p.adp, proj: p.proj, p90: p.p90, x: b64bytes(p.x), pc: POS.indexOf(p.p), s: p.s || "", nos: !!p.nos, pl: p.pl == null ? null : p.pl, pi: p.pi };
  });
  var u16 = function (s) { var b = b64bytes(s), a = new Float32Array(b.length / 2); for (var i = 0; i < a.length; i++) a[i] = (b[2 * i] | (b[2 * i + 1] << 8)) / 10; return a; };
  var rooms = recs.filter(function (r) { return r.kind === "room"; }).map(function (r) {
    var sv = b64bytes(r.sevens), h = new Uint32Array(sv.length / 4);
    for (var i = 0; i < h.length; i++) h[i] = (sv[4 * i] | (sv[4 * i + 1] << 8) | (sv[4 * i + 2] << 16) | (sv[4 * i + 3] << 24)) >>> 0;
    return { teams: r.teams, field: r.field, rank: r.rank, line3: u16(r.line3), line01: u16(r.line01), line1: u16(r.line1), sevens: h, field_dup: r.field_dup, plan: r.plan || null };
  });
  return { meta: meta, players: players, rooms: rooms };
}
function BREngine(D, room, seed) {
  var P = D.players, n = P.length, S = D.meta.sims, step = D.meta.step, E = D.meta.engine;
  var T = room.teams, R = D.meta.slots.length, BASE = [1, 1, 2, 1], FLEXABLE = [false, true, true, true], NF = 1, NB = 1;
  var pos = P.map(function (p) { return p.pc; }), adp = P.map(function (p) { return p.adp; }), rank = room.rank;
  var plan = room.plan || null, order0 = plan ? plan.room : adp, noise0 = plan ? plan.noise : E.noise;   // how the other seats draft
  var st = (seed >>> 0) || 1;
  function rnd() { st = (st + 0x6D2B79F5) | 0; var t = Math.imul(st ^ (st >>> 15), 1 | st); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
  function gauss() { var u = 0; while (u === 0) u = rnd(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rnd()); }
  function seatAt(k) { var r = Math.floor(k / T), j = k % T; return r % 2 === 0 ? j : T - 1 - j; }
  function fits(c, p) {
    var rigid = 0, total = 0;
    for (var q = 0; q < 4; q++) { var o = c[q] - BASE[q] + (q === p ? 1 : 0); if (o > 0) { total += o; if (!FLEXABLE[q]) rigid += o; } }
    return rigid <= NB && total <= NF + NB;
  }
  function allowed(c) { return [0, 1, 2, 3].map(function (p) { return fits(c, p); }); }
  function legalSits(ro) {
    var cnt = [0, 0, 0, 0], any = false;
    ro.forEach(function (i) { cnt[pos[i]]++; });
    var out = ro.map(function (i) {
      var c = cnt.slice(), ok = true, rigid = 0, total = 0;
      c[pos[i]]--;
      for (var q = 0; q < 4; q++) { if (c[q] < BASE[q]) ok = false; var o = c[q] - BASE[q]; if (o > 0) { total += o; if (!FLEXABLE[q]) rigid += o; } }
      ok = ok && rigid === 0 && total <= NF;
      any = any || ok;
      return ok;
    });
    return any ? out : ro.map(function () { return true; });
  }
  /* Smoothed share of sims in which the roster's best legal six clears the line. */
  function chance(ro, line) {
    var full = ro.length >= R, legal = full ? legalSits(ro) : null, xs = ro.map(function (i) { return P[i].x; }), acc = 0, h = E.h;
    for (var s = 0; s < S; s++) {
      var sum = 0, mn = 1e9;
      for (var j = 0; j < xs.length; j++) { var v = xs[j][s]; sum += v; if (full && legal[j] && v < mn) mn = v; }
      if (!full) mn = 0;
      acc += 1 / (1 + Math.exp(-(((sum - mn) * step - line[s]) / h)));
    }
    return acc / S;
  }
  /* Identical sevens expected in the contest, from the simulated field. */
  function twins(ro) {
    if (ro.length < R) return 0;
    var b = ro.slice().sort(function (a, c) { return a - c; }), h = 2166136261;
    for (var i = 0; i < b.length; i++) {                            /* two bytes per player, low byte first */
      h ^= b[i] & 255; h = Math.imul(h, 16777619) >>> 0;
      h ^= (b[i] >>> 8) & 255; h = Math.imul(h, 16777619) >>> 0;
    }
    var a = room.sevens, lo = 0, hi = a.length;
    while (lo < hi) { var m = (lo + hi) >> 1; if (a[m] < h) lo = m + 1; else hi = m; }
    var c = 0; while (lo + c < a.length && a[lo + c] === h) c++;
    return c * D.meta.entries / room.field;
  }
  /* The room plan (PLAN in jobs/battle_royale_engine.py): starters first, two backs at most, teammates of the
     quarterback and players he faces moved up, and the highest ceiling left with the last pick. */
  function planned(cntMe, picks) {
    var end = picks.length >= R - 1, sc = (end ? plan.last : plan.first).slice(), NO = 1e6, i, qb = -1, held = {};
    picks.forEach(function (x) { if (pos[x] === 0 && qb < 0) qb = x; if (pos[x] === 2 || pos[x] === 3) held[P[x].t] = 1; });
    var over = BASE.map(function (b, q) { return Math.max(0, cntMe[q] - b); }), flexUsed = over[1] + over[2] + over[3];
    for (i = 0; i < n; i++) {
      var p = pos[i], full = cntMe[p] >= BASE[p];
      if (qb >= 0) { if (P[i].t === P[qb].t && p >= 2) sc[i] -= plan.pull; if (P[i].t === P[qb].o && p !== 0) sc[i] -= plan.bring; }
      else if (p === 0 && held[P[i].t]) sc[i] -= plan.pull;
      if (full && (p === 0 || p === 3)) sc[i] += plan.te_flex;
      if (cntMe[p] >= plan.cap[p]) sc[i] += NO;
      if (!end && full && (p === 0 || flexUsed >= NF)) sc[i] += NO;
    }
    return sc;
  }
  /* Our board with stacking pulled up; a second quarterback or tight end waits for the last pick. */
  function pulled(cntMe, picks) {
    if (plan) return planned(cntMe, picks);
    var sc = rank.slice(), i, qb = picks.filter(function (x) { return pos[x] === 0; })[0];
    if (qb !== undefined) { for (i = 0; i < n; i++) if (P[i].t === P[qb].t && pos[i] !== 0) sc[i] -= E.pull; }
    else {
      var held = {}; picks.forEach(function (x) { if (pos[x] === 2 || pos[x] === 3) held[P[x].t] = 1; });
      for (i = 0; i < n; i++) if (pos[i] === 0 && held[P[i].t]) sc[i] -= E.pull;
    }
    [0, 3].forEach(function (p) { if (cntMe[p] >= BASE[p] && picks.length < R - 1) for (var j = 0; j < n; j++) if (pos[j] === p) sc[j] += E.te_flex; });
    return sc;
  }
  function countsOf(bySeat) { return bySeat.map(function (l) { var c = [0, 0, 0, 0]; l.forEach(function (i) { if (i >= 0) c[pos[i]]++; }); return c; }); }
  /* Players listed out with no numbers of ours: real drafters pass on them, so simulated drafters do too. */
  var OUTISH = /^(OUT|O|IR|D|PUP|SUSP|NA|NFI|DND)$/i, skip = P.map(function (p) { return OUTISH.test(p.s || "") || p.pl === 0; });   // the field passes on anyone who is out
  function noisyOrder(avail) {
    var live = [], key = new Float64Array(n);
    for (var i = 0; i < n; i++) if (avail[i] && !skip[i]) { live.push(i); key[i] = order0[i] + noise0 * (1 + E.adp_sd * order0[i]) * gauss(); }
    return live.sort(function (a, b) { return key[a] - key[b]; });
  }
  function oppPick(order, gone, cs, finalRound) {
    var okp = allowed(cs), i;
    if (!finalRound) { okp[0] = okp[0] && cs[0] < BASE[0]; okp[3] = okp[3] && cs[3] < BASE[3]; }
    for (i = 0; i < order.length; i++) if (!gone[order[i]] && okp[pos[order[i]]]) return order[i];
    for (i = 0; i < order.length; i++) if (!gone[order[i]]) return order[i];
    return -1;
  }
  /* Share of play-outs in which each player is still there at my next turn. */
  function survive(avail, bySeat, k, seat, runs) {
    var nPicks = T * R, start = seatAt(k) === seat ? k + 1 : k, end = -1, kk;
    for (kk = start; kk < nPicks; kk++) if (seatAt(kk) === seat) { end = kk; break; }
    if (end < 0) return null;
    var left = new Float32Array(n), counts = countsOf(bySeat);
    runs = runs || 60;
    for (var r = 0; r < runs; r++) {
      var order = noisyOrder(avail), gone = new Uint8Array(n), cnt = counts.map(function (c) { return c.slice(); });
      for (kk = start; kk < end; kk++) { var s = seatAt(kk), pk = oppPick(order, gone, cnt[s], Math.floor(kk / T) === R - 1); if (pk >= 0) { gone[pk] = 1; cnt[s][pos[pk]]++; } }
      for (var i = 0; i < n; i++) if (avail[i] && !gone[i]) left[i] += 1 / runs;
    }
    return { gap: end - start, at: end, p: left };
  }
  /* What to take now. Returns { best, ranked: [{ i, u }], last }. u is the smoothed chance of clearing the line. */
  function choose(avail, bySeat, k, seat, opt) {
    opt = opt || {};
    var rolls = opt.rolls || 10, nc = opt.cands || 12, line = opt.line || room[E.line || "line3"], nPicks = T * R;
    var counts = countsOf(bySeat), mine = bySeat[seat].filter(function (i) { return i >= 0; }), myN = bySeat[seat].length, last = myN === R - 1;
    var okp = allowed(counts[seat]), el = [], i;
    for (i = 0; i < n; i++) if (avail[i] && okp[pos[i]]) el.push(i);
    if (E.reach_rounds != null && !plan) {                                    /* never far ahead of the default rank */
      var near = el.filter(function (x) { return adp[x] <= k + 1 + E.reach_rounds * T; });
      if (near.length) el = near;
    }
    if (!el.length) return { best: -1, ranked: [], last: last };
    var sc = pulled(counts[seat], mine), byBoard = el.slice().sort(function (a, b) { return sc[a] - sc[b]; });
    if (last) {
      var fin = byBoard.slice(0, 60).map(function (c) { var ro = mine.concat([c]), tw = twins(ro), u = chance(ro, line); return { i: c, u: u / (1 + tw), raw: u, twins: tw }; });
      if (!plan) fin.sort(function (a, b) { return b.u - a.u; });     /* the plan keeps its own order; the chances are for reading */
      return { best: fin[0].i, ranked: fin, last: true };
    }
    var cand = byBoard.slice(0, plan ? 8 : nc);
    if (!plan) el.slice().sort(function (a, b) { return adp[a] - adp[b]; }).slice(0, 3).forEach(function (c) { if (cand.indexOf(c) < 0) cand.push(c); });
    var orders = []; for (var r = 0; r < rolls; r++) orders.push(noisyOrder(avail));
    function play(c, order, then) {
      var gone = new Uint8Array(n), cnt = counts.map(function (x) { return x.slice(); }), me = mine.concat([c]);
      gone[c] = 1; cnt[seat][pos[c]]++;
      for (var kk = k + 1; kk < nPicks; kk++) {
        var s = seatAt(kk), pick = -1;
        if (s === seat) {
          var ok2 = allowed(cnt[seat]);
          if (then >= 0 && !gone[then] && ok2[pos[then]]) pick = then;
          else { var scm = pulled(cnt[seat], me), bv = 1e18; for (var a = 0; a < order.length; a++) { var x = order[a]; if (!gone[x] && ok2[pos[x]] && scm[x] < bv) { pick = x; bv = scm[x]; } } }
          then = -1;
          if (pick >= 0) me.push(pick);
        } else pick = oppPick(order, gone, cnt[s], Math.floor(kk / T) === R - 1);
        if (pick >= 0) { gone[pick] = 1; cnt[s][pos[pick]]++; }
      }
      return me;
    }
    function avg(c, then) { var tot = 0; orders.forEach(function (o) { tot += chance(play(c, o, then), line); }); return tot / orders.length; }
    var ranked = cand.map(function (c) { return { i: c, u: avg(c, -1) }; });
    if (plan) return { best: ranked[0].i, ranked: ranked, last: false };
    ranked.sort(function (a, b) { return b.u - a.u; });
    /* A player we like who will still be there next turn: someone else now and him then can beat taking him now. */
    var nPlans = E.plans || 3, top = ranked.slice(0, nPlans + 1);
    top.slice(0, nPlans).forEach(function (b) { top.forEach(function (c) { if (c.i !== b.i && adp[c.i] < adp[b.i]) { var v = avg(c.i, b.i); if (v > c.u) { c.u = v; c.then = b.i; } } }); });
    ranked.sort(function (a, b) { return b.u - a.u; });
    var best = ranked[0];
    ranked.forEach(function (x) { if (x.u >= E.tie * ranked[0].u && adp[x.i] < adp[best.i]) best = x; });   /* as good as the best: take the one who will not last */
    return { best: best.i, ranked: ranked, last: false };
  }
  return { T: T, R: R, seatAt: seatAt, fits: fits, allowed: allowed, countsOf: countsOf, pulled: pulled, chance: chance, twins: twins, survive: survive, choose: choose };
}
if (typeof module !== "undefined") module.exports = { BRData: BRData, BREngine: BREngine };
