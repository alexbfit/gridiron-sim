/* GameTime Win: live draft board for DraftKings Battle Royale. Owner-only page.
   Reads data/draft_board.json (jobs/battle_royale_board.py) and runs the pick engine in assets/draft-engine.js. */
(function () {
  var D, eng, room, state = { pod: 6, seat: 0, picks: [], out: [] }, filter = "", armed = false, marking = false, KEY = "gs_draft_board";
  var $ = function (id) { return document.getElementById(id); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  function save() { try { localStorage.setItem(KEY, JSON.stringify({ slate: D.meta.slate, s: state })); } catch (e) { /* storage is optional */ } }
  function load() { try { var v = JSON.parse(localStorage.getItem(KEY) || "null"); if (v && v.slate === D.meta.slate && v.s && Array.isArray(v.s.picks)) state = v.s; } catch (e) { /* start fresh */ } }

  /* Late news: players marked out here score zero in every sim and the simulated field passes on them. Their
     teammates keep their numbers (the next data refresh re-sims with the news and moves their share). */
  function applyOut() {
    if (!Array.isArray(state.out)) state.out = [];
    D.players.forEach(function (p, i) {
      if (p.x0 === undefined) { p.x0 = p.x; p.s0 = p.s; p.proj0 = p.proj; p.pl0 = p.pl; }
      var o = state.out.indexOf(i) >= 0;
      p.x = o ? new Uint8Array(p.x0.length) : p.x0; p.s = o ? "OUT" : p.s0; p.proj = o ? 0 : p.proj0; p.pl = o ? 0 : p.pl0; p.news = o;
    });
    var box = $("outList");
    box.hidden = !state.out.length;
    box.innerHTML = state.out.length ? "<span>Marked out:</span>" + state.out.map(function (i) {
      return '<button class="chip" type="button" data-o="' + i + '" title="Tap to undo">' + esc(D.players[i].n) + " ×</button>"; }).join("") : "";
  }
  function toggleOut(i) {
    var j = state.out.indexOf(i);
    if (j >= 0) state.out.splice(j, 1); else state.out.push(i);
    marking = false; $("outBtn").setAttribute("aria-pressed", "false"); $("outBtn").textContent = "Mark a player out";
    setRoom(); save(); render();
  }
  function setRoom() {
    applyOut();
    room = D.rooms.filter(function (r) { return r.teams === state.pod; })[0] || D.rooms[0];
    state.pod = room.teams;
    if (state.seat >= room.teams) state.seat = 0;
    state.picks = state.picks.slice(0, room.teams * D.meta.slots.length);
    eng = BREngine(D, room, 20261206);
    $("seat").innerHTML = Array.apply(null, Array(room.teams)).map(function (_, i) { return '<option value="' + i + '">' + (i + 1) + "</option>"; }).join("");
    $("seat").value = state.seat; $("pod").value = state.pod;
  }
  function derive() {
    var T = room.teams, n = D.players.length, avail = new Uint8Array(n).fill(1), bySeat = [];
    for (var s = 0; s < T; s++) bySeat.push([]);
    state.picks.forEach(function (p, k) { bySeat[eng.seatAt(k)].push(p); if (p >= 0) avail[p] = 0; });
    var k = state.picks.length, total = T * eng.R;
    return { avail: avail, bySeat: bySeat, k: k, total: total, done: k >= total, onSeat: k < total ? eng.seatAt(k) : -1 };
  }
  function label(i) {
    var p = D.players[i];
    return esc(p.n) + '<span class="db-pos ' + p.p + '">' + p.p + "</span>" + (p.s ? '<span class="db-stat">' + esc(p.s) + "</span>" : "");
  }
  function times(u) { return (u / (D.meta.podium / D.meta.entries)).toFixed(u > 0.01 ? 0 : 1) + "× field"; }
  function pct(v) { return Math.round(100 * v) + "%"; }
  function tagsFor(i, mine) {
    var p = D.players[i], out = [], qb = mine.filter(function (x) { return D.players[x].p === "QB"; })[0];
    if (qb !== undefined && p.p !== "QB") {
      if (D.players[qb].t === p.t) out.push("stacks with " + D.players[qb].n);
      else if (D.players[qb].t === p.o) out.push("plays against " + D.players[qb].n);
    }
    if (p.p === "QB") { var m = mine.filter(function (x) { return D.players[x].t === p.t && D.players[x].p !== "QB"; }); if (m.length) out.push("throws to " + m.map(function (x) { return D.players[x].n; }).join(", ")); }
    return out.map(function (t) { return '<span class="db-tag">' + esc(t) + "</span>"; }).join("");
  }
  function pick(i) {
    var d = derive(); if (d.done || (i >= 0 && !d.avail[i])) return;
    state.picks.push(i); $("q").value = ""; filter = ""; save(); render();
    if (window.matchMedia("(min-width: 981px)").matches) $("q").focus();       // on a phone the keyboard would cover the board
  }

  function renderClock(d) {
    var T = room.teams, mineTurn = d.onSeat === state.seat;
    $("clock").className = "card db-clock" + (mineTurn ? " mine" : "");
    if (d.done) { $("who").textContent = "Draft complete"; $("when").textContent = ""; }
    else {
      $("who").textContent = mineTurn ? "You are on the clock" : "Spot " + (d.onSeat + 1) + " is picking";
      var nxt = -1; for (var kk = d.k + (mineTurn ? 1 : 0); kk < d.total; kk++) if (eng.seatAt(kk) === state.seat) { nxt = kk; break; }
      $("when").textContent = "Pick " + (d.k + 1) + " of " + d.total + ", round " + (Math.floor(d.k / T) + 1) +
        (nxt < 0 ? "" : mineTurn ? ". Your next pick after this one is " + (nxt - d.k - 1) + " picks away." : ". You pick in " + (nxt - d.k) + (nxt - d.k === 1 ? " pick." : " picks."));
    }
    $("seats").innerHTML = d.bySeat.map(function (l, s) { return '<span class="db-seat' + (s === state.seat ? " me" : "") + (s === d.onSeat ? " on" : "") + '">' + (s === state.seat ? "You" : s + 1) + " · " + l.length + "</span>"; }).join("");
  }
  function renderMine(d) {
    var slots = D.meta.slots, mine = d.bySeat[state.seat], fill = slots.map(function () { return null; }), flex = slots.indexOf("FLEX");
    mine.forEach(function (i) {
      var p = i >= 0 ? D.players[i].p : "?", j = -1;
      slots.forEach(function (s, a) { if (j < 0 && fill[a] === null && s === p) j = a; });
      if (j < 0 && p !== "QB" && flex >= 0 && fill[flex] === null) j = flex;
      if (j < 0) j = fill.lastIndexOf(null);
      if (j >= 0) fill[j] = i;
    });
    $("slots").innerHTML = slots.map(function (s, a) {
      var i = fill[a];
      return '<div class="db-slot"><span class="s">' + s + "</span>" + (i === null ? '<span class="open">open</span><span></span>' : i < 0 ? "<span>Not listed</span><span></span>" :
        "<span>" + label(i) + " <small>" + esc(D.players[i].t) + '</small></span><span class="pts">' + D.players[i].proj.toFixed(1) + "</span>") + "</div>";
    }).join("");
    var listed = mine.filter(function (i) { return i >= 0; });
    $("mineSub").textContent = mine.length + " of " + slots.length;
    if (mine.length === slots.length && listed.length) {
      var u = eng.chance(listed, room.line3), u1 = eng.chance(listed, room.line1), tw = eng.twins(listed);
      $("verdict").innerHTML = "<span>Top 1%: <b>" + (100 * u1).toFixed(1) + "%</b></span><span>Top 3: <b>" + times(u) + "</b></span><span>Same seven elsewhere: <b>" +
        (tw === 0 ? "none seen" : "about " + tw.toFixed(1)) + "</b></span>";
    } else $("verdict").textContent = "Top-1% chance, top-3 read and duplicate check appear when the roster is full.";
  }
  function renderPool(d) {
    var q = filter.toLowerCase(), pf = document.querySelector('.db-tools .chip[aria-pressed="true"]').dataset.p, rows = [];
    D.players.forEach(function (p, i) {
      if (!d.avail[i] || (pf && p.p !== pf) || (q && p.n.toLowerCase().indexOf(q) < 0)) return;
      rows.push('<button class="db-row" type="button" data-i="' + i + '"><span class="rk">' + Math.round(p.adp) + '</span><span class="nm">' + label(i) +
        '</span><span class="val">' + (p.nos ? "–" : p.proj.toFixed(1)) + '</span><span class="meta">' + esc(p.t) + " v " + esc(p.o) +
        (p.news ? " · you marked him out" : p.nos ? " · no numbers yet: our data had him out when this was built" : (p.pl != null ? " · plays " + Math.round(100 * p.pl) + "%, " + p.pi.toFixed(1) + " if he does" : "") + " · best case " + p.p90.toFixed(0) + " · our rank " + Math.round(room.rank[i])) + "</span></button>");
    });
    $("poolList").innerHTML = rows.join("") || '<p class="db-note">Nobody left matches. Clear the search, or use "Pick was someone not listed".</p>';
    $("poolSub").textContent = marking ? "tap the player who was ruled out" : d.done ? "" : "tap a player when " + (d.onSeat === state.seat ? "you take him" : "spot " + (d.onSeat + 1) + " takes him");
  }
  function renderAdvice(d) {
    var mineTurn = d.onSeat === state.seat, mine = d.bySeat[state.seat].filter(function (i) { return i >= 0; }), list = $("advList");
    if (d.done || d.bySeat[state.seat].length >= eng.R) {
      $("advTitle").textContent = "Your draft is done"; $("advSub").textContent = "";
      list.innerHTML = '<p class="db-note">Your seven are set. The numbers under My roster are the read on this lineup.</p>'; return;
    }
    var sv = eng.survive(d.avail, d.bySeat, d.k, state.seat, 80), html = "";
    if (mineTurn) {
      var res = eng.choose(d.avail, d.bySeat, d.k, state.seat), top = Math.max.apply(null, [1e-9].concat(res.ranked.map(function (r) { return r.u; })));
      $("advTitle").textContent = res.last ? "Last pick" : "Take now";
      $("advSub").textContent = "chance of a " + ({ line1: "top-1%", line01: "top-0.1%", line3: "top-3" }[D.meta.engine.line] || "top-1%") + " finish";
      var rows = res.ranked.slice(0, 8), bi = rows.map(function (r) { return r.i; }).indexOf(res.best);
      if (bi > 0) rows.unshift(rows.splice(bi, 1)[0]); else if (bi < 0) { var b = res.ranked.filter(function (r) { return r.i === res.best; })[0]; if (b) rows.unshift(b); }
      html = rows.map(function (r) {
        var p = D.players[r.i], isBest = r.i === res.best;
        return '<button class="db-row' + (isBest ? " best" : "") + '" type="button" data-i="' + r.i + '"><span class="rk">' + Math.round(p.adp) + '</span><span class="nm">' + label(r.i) +
          '</span><span class="val">' + (100 * r.u).toFixed(1) + '%</span><span class="bar"><i style="width:' + Math.max(3, Math.round(100 * r.u / top)) + '%"></i></span><span class="meta">' +
          (isBest ? '<span class="db-tag pick">Engine pick</span>' : "") + tagsFor(r.i, mine) + "<span>" + esc(p.t) + " v " + esc(p.o) + "</span>" +
          (r.then >= 0 ? "<span>then " + esc(D.players[r.then].n) + " next turn</span>" : "") + (sv ? "<span>still there at your next pick: " + pct(sv.p[r.i]) + "</span>" : "") +
          (r.twins ? "<span>same seven elsewhere: about " + r.twins.toFixed(1) + "</span>" : "") + "</span></button>";
      }).join("") + '<p class="db-note">Tap a row to take him. The top name is our pick. Each chance plays the rest of the draft out, and small gaps between them are noise.</p>';
    } else {
      var counts = eng.countsOf(d.bySeat)[state.seat], ok = eng.allowed(counts), sc = eng.pulled(counts, mine), el = [];
      for (var i = 0; i < D.players.length; i++) if (d.avail[i] && ok[D.players[i].pc]) el.push(i);
      el.sort(function (a, b) { return sc[a] - sc[b]; });
      var likely = el.filter(function (x) { return !sv || sv.p[x] >= 0.1; });       // leave out players who will be gone
      if (likely.length >= 5) el = likely;
      $("advTitle").textContent = "Targets for your next pick"; $("advSub").textContent = "chance he is still there";
      html = el.slice(0, 10).map(function (x) {
        var p = D.players[x], v = sv ? sv.p[x] : 0;
        return '<div class="db-row"><span class="rk">' + Math.round(p.adp) + '</span><span class="nm">' + label(x) + '</span><span class="val">' + pct(v) +
          '</span><span class="bar"><i style="width:' + Math.max(3, Math.round(100 * v)) + '%"></i></span><span class="meta">' + tagsFor(x, mine) + "<span>" + esc(p.t) + " v " + esc(p.o) + " · projected " + p.proj.toFixed(1) + "</span></span></div>";
      }).join("") + '<p class="db-note">In our order, with teammates of your quarterback moved up. The full read runs when you are on the clock.</p>';
    }
    list.innerHTML = html;
  }
  function render() {
    var d = derive();
    renderClock(d); renderMine(d); renderPool(d);
    $("advList").style.opacity = ".5";
    setTimeout(function () { renderAdvice(d); $("advList").style.opacity = "1"; }, 0);
  }

  function start(recs) {
    D = BRData(recs);
    $("pod").innerHTML = D.rooms.map(function (r) { return '<option value="' + r.teams + '">' + r.teams + " drafters</option>"; }).join("");
    if (!state.picks.length && D.meta.pod) state.pod = D.meta.pod;     // the room size real standings point to
    load(); setRoom();
    var m = /^DK-(\d{4})-(\d+)-/.exec(D.meta.slate), wk = m ? "Week " + (+m[2]) + " Sunday games" : D.meta.slate;
    $("foot").textContent = wk + ". " + D.players.length + " players, " + D.meta.sims.toLocaleString() + " sims, built " + D.meta.made +
      (D.meta.setup === "props" ? ", with this week's props" : ", before this week's props") + ". The rank shown is DraftKings' default draft rank and the points are our projection.";
    $("pod").onchange = function () { state.pod = +this.value; state.picks = []; setRoom(); save(); render(); };
    $("seat").onchange = function () { state.seat = +this.value; save(); render(); };
    $("undo").onclick = function () { state.picks.pop(); save(); render(); };
    $("reset").onclick = function () {
      var b = this;
      if (!armed) { armed = true; b.textContent = "Tap again to clear the draft"; b.classList.add("btn-danger"); setTimeout(function () { armed = false; b.textContent = "Start over"; b.classList.remove("btn-danger"); }, 3000); return; }
      armed = false; b.textContent = "Start over"; b.classList.remove("btn-danger"); state.picks = []; save(); render();
    };
    $("other").onclick = function () { pick(-1); };
    $("q").oninput = function () { filter = this.value.trim(); renderPool(derive()); };
    $("q").onkeydown = function (e) { if (e.key === "Enter") { var first = $("poolList").querySelector("button.db-row"); if (first && filter) pick(+first.dataset.i); } };
    document.querySelectorAll(".db-tools .chip").forEach(function (b) {
      b.onclick = function () { document.querySelectorAll(".db-tools .chip").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); }); renderPool(derive()); };
    });
    $("outBtn").onclick = function () {
      marking = !marking; this.setAttribute("aria-pressed", marking ? "true" : "false");
      this.textContent = marking ? "Cancel: tap a player to mark him out" : "Mark a player out"; renderPool(derive());
    };
    $("outList").onclick = function (e) { var c = e.target.closest("button[data-o]"); if (c) toggleOut(+c.dataset.o); };
    $("poolList").onclick = $("advList").onclick = function (e) {
      var r = e.target.closest("button.db-row"); if (!r) return;
      if (marking && this.id === "poolList") toggleOut(+r.dataset.i); else pick(+r.dataset.i);
    };
    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key === "z" && document.activeElement !== $("q")) { e.preventDefault(); $("undo").click(); }
      else if (e.key === "/" && document.activeElement !== $("q")) { e.preventDefault(); $("q").focus(); }
    });
    render();
  }

  fetch("data/draft_board.json", { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(start).catch(function () {
    $("clock").hidden = true; $("grid").hidden = true; document.querySelector(".db-setup").hidden = true;
    var box = document.createElement("div"); box.className = "empty";
    box.innerHTML = "<h3>No draft board yet</h3><p>The next data refresh builds it for this week's Sunday games.</p>";
    document.querySelector("main").appendChild(box);
  });
})();
