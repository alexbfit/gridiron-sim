/* GameTime Win — Parlay of the week. Reads data/parlay.json + data/parlay_history.json (jobs/parlay.py) and
   data/parlay_backtest.json (research/parlay/backtest.py). */
(async function () {
  const $ = (id) => document.getElementById(id);
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const odds = (p) => p == null ? "–" : (p > 0 ? "+" : "") + p;
  const money = (v) => (v < 0 ? "-$" : "$") + Math.round(Math.abs(v)).toLocaleString();
  const pct = (v) => v == null ? "–" : Math.round(v * 1000) / 10 + "%";
  const get = async (f) => { try { const r = await fetch("data/" + f, { cache: "no-cache" }); return r.ok ? await r.json() : null; } catch (e) { return null; } };
  const [cur, hist, bt] = await Promise.all([get("parlay.json"), get("parlay_history.json"), get("parlay_backtest.json")]);
  const RES = { win: ["ok", "Won"], loss: ["danger", "Lost"], push: ["", "Push"], void: ["", "Void"] };
  const tile = (k, v, s, cls = "") => `<div class="tile ${cls}"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div></div>`;

  // ---------------------------------------------------------------- this week
  const legs = cur?.legs || [];
  if (!legs.length) {
    $("plMeta").textContent = "";
    $("plCard").innerHTML = `<div class="empty"><h3>No card yet this week</h3><p>The parlay posts on Sunday morning, once DraftKings has the week's lines up.</p></div>`;
  } else {
    const when = cur.generated_at ? new Date(cur.generated_at).toLocaleString(undefined, { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "–";
    const st = { open: "Open", short: "Short card", won: "Won", lost: "Lost", void: "Void" }[cur.status] || cur.status;
    $("plMeta").innerHTML = `Week ${esc(cur.week ?? "")} · posted ${esc(when)} · ${esc(cur.book || "DraftKings")} prices at that time · <span class="badge ${cur.status === "won" ? "ok" : cur.status === "lost" ? "danger" : ""}">${esc(st)}</span>`
      + (legs.length < 4 ? ` <span class="badge warn">Only ${legs.length} legs qualified this week</span>` : "");
    const rows = legs.map((l, i) => {
      const kick = l.kickoff ? new Date(l.kickoff).toLocaleString(undefined, { weekday: "short", hour: "numeric", minute: "2-digit" }) : "";
      const what = l.kind === "spread" ? `${esc(l.detail)} · ${esc(l.game)}` : `${esc(l.detail)} · ${esc(l.game)}`;
      const r = RES[l.result];
      return `<div class="pl-leg"><div class="n">${i + 1}</div><div class="pick">${esc(l.pick)}</div>
        <div class="px">${odds(l.price)}${r ? `<br><span class="badge ${r[0]}">${r[1]}${l.actual ? " · " + esc(l.actual) : ""}</span>` : ""}</div>
        <div class="what">${what}${kick ? " · " + esc(kick) : ""}</div></div>`;
    }).join("");
    $("plCard").innerHTML = rows + `<div class="pl-foot"><div><span class="lbl">Parlay odds</span><span class="big">${odds(cur.american)}</span></div>
      <div><span class="lbl">A $10 bet pays</span><span class="big">${money(10 * (cur.decimal || 1))}</span></div>
      <div class="fine">Odds and payout as posted. Shop the price where you bet: lines move.</div></div>`;
  }

  // ---------------------------------------------------------------- live record
  const done = (hist?.weeks || []).concat(cur && ["won", "lost", "void"].includes(cur.status) && !(hist?.weeks || []).some(w => w.season === cur.season && w.week === cur.week) ? [cur] : [])
    .filter(w => w.legs?.length);
  const graded = done.filter(w => ["won", "lost"].includes(w.status));
  const pnl = graded.reduce((s, w) => s + (w.status === "won" ? 10 * (w.decimal - 1) : -10), 0);
  const legsW = graded.flatMap(w => w.legs).filter(l => l.result === "win").length, legsN = graded.flatMap(w => w.legs).filter(l => ["win", "loss"].includes(l.result)).length;
  $("liveTiles").innerHTML = tile("Cards graded", graded.length, graded.length ? `${graded.filter(w => w.status === "won").length} hit` : "the first one posts this Sunday")
    + tile("Legs won", legsN ? `${legsW} / ${legsN}` : "–", legsN ? pct(legsW / legsN) : "pushes and voids left out")
    + tile("Profit at $10 a week", graded.length ? money(Math.round(pnl * 100) / 100) : "–", graded.length ? `on ${money(10 * graded.length)} bet` : "", pnl > 0 ? "accent" : "");
  $("liveRows").querySelector("thead").innerHTML = `<tr><th class="l">Week</th><th class="l">Legs</th><th>Odds</th><th>Result</th><th>$10 bet</th></tr>`;
  $("liveRows").querySelector("tbody").innerHTML = done.length ? done.slice().reverse().map(w => `<tr><td class="l">${esc(w.season)} wk ${esc(w.week)}</td>
      <td class="l">${w.legs.map(l => `<span class="${l.result === "win" ? "pl-w" : l.result === "loss" ? "pl-l" : ""}">${esc(l.pick)}</span>`).join(" · ")}</td><td>${odds(w.american)}</td>
      <td class="${w.status === "won" ? "pl-w" : w.status === "lost" ? "pl-l" : ""}">${esc({ won: "Won", lost: "Lost", void: "Void", open: "Pending", short: "Pending" }[w.status] || w.status)}</td>
      <td>${w.status === "won" ? "+" + money(10 * (w.decimal - 1)) : w.status === "lost" ? "-$10" : "–"}</td></tr>`).join("")
    : `<tr><td colspan="5" class="l" style="text-align:center;color:var(--muted);padding:22px">Nothing graded yet. Cards are graded the day after the last game.</td></tr>`;

  // ---------------------------------------------------------------- backtest
  if (!bt) { $("btTiles").innerHTML = ""; return; }
  const T = bt.parlay?.["2025-2026 (test)"] || {}, A = bt.parlay?.all || {};
  $("btTiles").innerHTML = tile("Test weeks", T.weeks ?? "–", `${T.parlays_hit ?? 0} parlays hit`)
    + tile("Legs won (test)", T.legs ? pct(T.legs_won / T.legs) : "–", `${T.legs_won ?? 0} of ${T.legs ?? 0}; 52.4% breaks even`)
    + tile("Profit at $10 a week (test)", T.staked ? money(T.profit_per_10) : "–", T.staked ? `on ${money(T.staked)} bet` : "", T.profit_per_10 > 0 ? "accent" : "")
    + tile("All tested weeks", `${A.parlays_hit ?? 0} / ${A.weeks ?? 0}`, A.staked ? `hits · ${money(A.profit_per_10)} on ${money(A.staked)}` : "");
  const sp = (bt.spread_legs || []).map(r => `<tr><td>${esc(r.period)}</td><td>${r.n}</td><td>${pct(r.win_pct)}</td></tr>`).join("");
  const pr = (bt.prop_legs || []).map(r => `<tr><td>${esc(r.leg)}</td><td>${esc(r.period)}</td><td>${r.n}</td><td>${pct(r.win_pct)}</td><td>${r.roi == null ? "–" : (r.roi > 0 ? "+" : "") + pct(r.roi)}</td></tr>`).join("");
  const wk = (bt.weeks || []).map(w => `<tr><td>${w.season} wk ${w.week}</td><td>${w.leg_wins}/${w.legs.length}</td><td>${w.hit ? "<b>hit</b> " + w.decimal + "x" : ""}</td><td style="white-space:normal">${w.legs.map(l => esc(l.desc) + (l.won === 1 ? " ✓" : l.won === 0 ? " ✗" : " –")).join("; ")}</td></tr>`).join("");
  $("btMethod").innerHTML = `<p><b>Rule:</b> ${esc(bt.rule)}</p>
    <p>Road divisional underdogs against the spread (nflverse closing lines, at -110):</p><table><tr><th>Period</th><th>Games</th><th>Covered</th></tr>${sp}</table>
    <p style="margin-top:10px">DraftKings unders, -135 to +100 (Sunday 7 AM prices):</p><table><tr><th>Leg</th><th>Period</th><th>Bets</th><th>Won</th><th>ROI</th></tr>${pr}</table>
    <p style="margin-top:10px">Weekly parlays (weeks with DraftKings props on file; weeks without 4 qualifying legs skipped). Expected hit rate with 54% legs: ${pct(bt.expected?.parlay_hit_pct_at_54pct_legs)}. The edge per leg is thin and the sample is small, so treat this as a fun long shot with a small tilt, not an income.</p>
    <div class="table-wrap"><table><tr><th>Week</th><th>Legs won</th><th>Parlay</th><th>Legs</th></tr>${wk}</table></div>
    <p class="fine">Built ${esc(bt.built_at)} by research/parlay/backtest.py.</p>`;
})();
