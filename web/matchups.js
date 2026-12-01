/* GameTime Win: weekly matchup board. Reads data/matchups.json written by jobs/matchups.py. Owner-only page. */
(async function () {
  const $ = (id) => document.getElementById(id);
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const sign = (v) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1);
  const money = (n) => n == null ? "" : "$" + Number(n).toLocaleString("en-US");
  const PART = { "offense": "Offense", "defense": "Defense gives up", "WR points allowed": "Points to receivers", "RB points allowed": "Points to backs",
                 "TE points allowed": "Points to tight ends", "pocket": "Pass protection" };
  const STEP = 8;

  let d;
  try {
    const res = await fetch("data/matchups.json", { cache: "no-cache" });
    if (!res.ok) throw new Error(res.status);
    d = await res.json();
  } catch (e) {
    $("meta").textContent = "No matchup board has been built yet. The next data refresh writes it.";
    for (const id of ["tested", "spotsSec"]) $(id).hidden = true;
    document.querySelectorAll(".section").forEach(s => s.hidden = true);
    const box = document.createElement("div"); box.className = "empty";
    box.innerHTML = "<h3>Nothing to show yet</h3><p>Check back after the next refresh.</p>";
    document.querySelector("main").appendChild(box);
    return;
  }

  const when = d.generated_at ? new Date(d.generated_at) : null;
  const whenTxt = when ? when.toLocaleString(undefined, { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "";
  $("meta").textContent = `Week ${d.week}. ${d.injury_report_posted ? "This week's injury report is in." : "This week's injury report is not posted yet, so only players who missed the last game are flagged."} Built ${whenTxt}.`;
  $("lb").textContent = d.lookback ?? 6;

  // a z-score drawn as a bar from the centre line; 3 standard deviations fills a half
  const meter = (v) => `<span class="meter" aria-hidden="true"><i class="${v >= 0 ? "up" : "down"}" style="width:${Math.min(50, Math.abs(v) / 3 * 50).toFixed(1)}%"></i></span>`;
  const parts = (obj) => `<div class="parts">${Object.entries(obj).map(([k, v]) =>
    `<span class="lbl">${esc(PART[k] || k)}</span>${meter(v)}<span class="num">${sign(v)}</span>`).join("")}</div>`;
  const gone = (list) => !list.length ? "" : `<div><div class="sub">Missing regulars</div><div class="gone">${list.map(p =>
    `<span class="badge ${p.out === false ? "warn" : "danger"}">${esc(p.team ? p.team + " " : "")}${esc(p.name)}, ${esc(p.pos)} · ${esc(String(p.status).toLowerCase())}</span>`).join("")}</div></div>`;
  const who = (list) => !list.length ? "" : `<div><div class="sub">Who it points at</div><div class="who">${list.map(p =>
    `<span class="badge"><b>${esc(p.name)}</b> ${esc(p.pos)}${p.salary ? " · " + money(p.salary) : ""}${p.proj != null ? " · " + p.proj + " pts" : ""}</span>`).join("")}</div></div>`;
  const card = (s) => `<article class="card spot">
      <div class="spot-top"><h3>${esc(s.label)}<small>against ${esc(s.def)}</small></h3>
        <span class="score ${s.score >= 0 ? "up" : "down"}" title="Average of the parts, plus half a point for each missing regular defender">${sign(s.score)}</span></div>
      ${parts(s.parts)}${gone(s.missing || [])}${who(s.players || [])}</article>`;

  const spots = (d.spots || []).filter(s => typeof s.score === "number");
  let kind = "all", shown = STEP;
  function paint() {
    const list = spots.filter(s => kind === "all" || s.kind === kind);
    const best = list.filter(s => s.score > 0);
    $("best").innerHTML = best.slice(0, shown).map(card).join("") || `<div class="empty"><p>No spot favours the offense here this week.</p></div>`;
    $("moreBest").hidden = best.length <= shown;
    $("worst").innerHTML = list.filter(s => s.score < 0).slice(-6).reverse().map(card).join("") || `<div class="empty"><p>None this week.</p></div>`;
  }
  document.querySelectorAll(".mm-bar .chip").forEach(b => b.addEventListener("click", () => {
    kind = b.dataset.kind; shown = STEP;
    document.querySelectorAll(".mm-bar .chip").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
    paint();
  }));
  $("moreBest").addEventListener("click", () => { shown += STEP; paint(); });
  paint();

  const cover = (list, title) => !list || !list.length ? "" : `<div><div class="sub">${title}</div><table class="cover"><thead><tr><th>Defender</th><th>Targets</th><th>Yards per target</th><th>Rating allowed</th></tr></thead><tbody>${
    list.map(c => `<tr><td>${esc(c.name)}${c.pos ? ", " + esc(c.pos) : ""}</td><td>${c.targets}</td><td>${c.yds_per_tgt}</td><td>${c.rating ?? ""}</td></tr>`).join("")}</tbody></table></div>`;
  const side = (s) => {
    if (!s.rated) return `<div class="side"><h4>${esc(s.off)} offense against ${esc(s.def)}</h4><p class="hint">Not enough games yet to rate this side.</p></div>`;
    const pos = s.position || {};
    const rows = { "Passing": s.pass.edge, "Running": s.run.edge, "Pass protection": s.pocket.edge, "Points to quarterbacks": pos.QB?.z ?? 0,
                   "Points to backs": pos.RB?.z ?? 0, "Points to receivers": pos.WR?.z ?? 0, "Points to tight ends": pos.TE?.z ?? 0 };
    const out = [...(s.def_out || []).map(p => ({ ...p, team: s.def })), ...(s.ol_out || []).map(p => ({ ...p, team: s.off }))];
    return `<div class="side"><h4>${esc(s.off)} offense against ${esc(s.def)}</h4>${parts(rows)}${gone(out)}${cover(s.weak_cover, "Giving up the most in coverage")}${cover(s.strong_cover, "Toughest in coverage")}</div>`;
  };
  $("games").innerHTML = (d.games || []).map(g => `<details class="card game"><summary>${esc(g.game)}<span>${g.total != null ? "Total " + g.total : ""}${g.gametime ? " · " + esc(g.gametime) + " ET" : ""}</span></summary>
      <div class="game-body">${(g.sides || []).map(side).join("")}</div></details>`).join("") || `<div class="empty"><p>No games on this slate.</p></div>`;
})();
