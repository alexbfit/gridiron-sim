/* GameTime Win — prop edges research screen. Reads data/edges.json written by jobs/edges.py (gameday-refresh). */
(async function () {
  const $ = (id) => document.getElementById(id);
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const safeUrl = (u) => /^https:\/\/(www\.)?kalshi\.com\//i.test(String(u || "")) ? esc(u) : "";
  const pct = (v) => v == null ? "–" : Math.round(v * 100) + "%";
  const BIG = 25;

  let d;
  try {
    const res = await fetch("data/edges.json", { cache: "no-cache" });
    if (!res.ok) throw new Error(res.status);
    d = await res.json();
  } catch (e) {
    $("meta").textContent = "No edge screen published yet — it is written by the gameday refresh once Kalshi posts the week's player markets (usually Wednesday).";
    $("rows").innerHTML = "";
    document.querySelector(".table-wrap").innerHTML = `<div class="empty"><h3>Nothing to screen yet</h3><p>Check back after the next data refresh.</p></div>`;
    return;
  }

  const rows = (d.rows || []).map(r => ({ ...r, flags: r.flags || [] }));
  const st = d.stats || {};
  const when = d.generated_at ? new Date(d.generated_at) : null;
  const whenTxt = when ? when.toLocaleString(undefined, { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "–";
  $("meta").textContent = `Week ${d.week ?? ""}. ${d.sources?.sportsbook ? "Prices from Kalshi and sportsbooks" : "Prices from Kalshi. Sportsbook lines are added Sunday morning"}. Last checked ${whenTxt}.`;

  const nBig = rows.filter(r => Math.abs(r.edge) >= BIG).length;
  const nHi = rows.filter(r => r.confidence === "props+sim").length;
  const tiles = [
    ["Kalshi rungs matched", `${(st.kalshi_matched ?? 0).toLocaleString()} / ${(st.kalshi_rungs ?? 0).toLocaleString()}`, `${st.players_matched ?? 0} slate players`],
    ["Sides with an edge ≥ 3", rows.length.toLocaleString(), `${nBig} are 25+ pt gaps (hidden by default)`],
    ["Sportsbook-backed", nHi.toLocaleString(), nHi ? "rows with a book line behind the model" : "none until the Sunday props pull"],
    ["Without a real quote", (st.kalshi_no_market ?? 0).toLocaleString(), "spread wider than 25¢ — skipped"],
  ];
  $("tiles").innerHTML = tiles.map(([k, v, s]) => `<div class="tile"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div></div>`).join("");

  // shapes table in the methodology
  const labels = { player_pass_yds: "Passing yards", player_rush_yds: "Rushing yards", player_reception_yds: "Receiving yards", player_receptions: "Receptions", player_pass_tds: "Passing TDs", anytime_td: "Touchdowns" };
  const fits = d.implied_cv || {};
  $("shapes").innerHTML = `<tr><th>Market</th><th>Shape</th><th>CV by position (table)</th><th>Market-implied CV (this week)</th></tr>` +
    Object.entries(d.shapes || {}).map(([m, s]) => {
      const shape = typeof s === "string" ? s : "lognormal";
      const cv = typeof s === "string" ? "–" : Object.entries(s).filter(([p]) => p !== "*").map(([p, v]) => `${p} ${v}`).join(" · ");
      const imp = Object.entries(fits).filter(([k]) => k.startsWith(m + "/")).map(([k, v]) => `${k.split("/")[1]} ${v.market_cv}`).join(" · ");
      return `<tr><td>${labels[m] || m}</td><td>${shape}</td><td>${cv}</td><td>${imp || "–"}</td></tr>`;
    }).join("");

  // filters
  const markets = [...new Set(rows.map(r => r.market))];
  $("market").append(...markets.map(m => new Option(labels[m] || m, m)));
  const teams = [...new Set(rows.map(r => r.team))].sort();
  $("team").append(...teams.map(t => new Option(t, t)));
  let sortKey = "edge", sortAsc = false;
  // price, expected value and stake sizing are owner-only columns
  const OWNER_COLS = new Set(["price", "ev", "kelly"]);
  const ALL_COLS = [["player", "Player", "l"], ["team", "Team", "l"], ["market_label", "Stat", "l"], ["rung", "Line", "l"], ["side", "Side", "l"],
                ["our_p", "Our chance"], ["market_p", "Market's chance"], ["price", "Ask"], ["edge", "Gap"], ["ev", "EV / $1"], ["kelly", "Kelly"], ["source", "Where", "l"]];
  const isOwner = () => document.documentElement.classList.contains("owner");

  function visible() {
    const mk = $("market").value, tm = $("team").value, pos = $("pos").value, min = Number($("minEdge").value) || 0;
    const q = $("search").value.trim().toLowerCase(), hideBig = $("hideBig").checked, hiOnly = $("hiOnly").checked;
    return rows.filter(r => (mk === "ALL" || r.market === mk) && (tm === "ALL" || r.team === tm) && (pos === "ALL" || r.pos === pos)
      && Math.abs(r.edge) >= min && (!hideBig || Math.abs(r.edge) < BIG) && (!hiOnly || r.confidence === "props+sim")
      && (!q || r.player.toLowerCase().includes(q)));
  }

  function render() {
    const list = visible().sort((a, b) => {
      const x = a[sortKey], y = b[sortKey];
      const c = typeof x === "number" && typeof y === "number" ? x - y : String(x ?? "").localeCompare(String(y ?? ""));
      return sortAsc ? c : -c;
    });
    // on a phone the numbers people came for sit right after the name, so they show without swiping sideways
    const PHONE_ORDER = ["player", "edge", "our_p", "market_p", "market_label", "rung", "side", "team", "price", "ev", "kelly", "source"];
    const narrow = matchMedia("(max-width: 700px)").matches;
    const FOLDED = new Set(["market_label", "rung", "side"]);        // on a phone these sit under the player's name
    const own = isOwner(), COLS = ALL_COLS.filter(c => (own || !OWNER_COLS.has(c[0])) && !(narrow && FOLDED.has(c[0]))).sort((a, b) => narrow ? PHONE_ORDER.indexOf(a[0]) - PHONE_ORDER.indexOf(b[0]) : 0);
    $("count").textContent = `Showing ${list.length.toLocaleString()} of ${rows.length.toLocaleString()}`;
    const thead = `<tr>${COLS.map(([k, l, cls]) => `<th class="sortable ${cls || ""}" data-k="${k}">${l}${sortKey === k ? (sortAsc ? " ▲" : " ▼") : ""}</th>`).join("")}</tr>`;
    const body = list.length ? list.map(r => {
      const flags = (r.confidence !== "props+sim" ? `<span class="flag low" title="No sportsbook line was available to check our number against">less certain</span>` : "")
        + (Math.abs(r.edge) >= BIG ? `<span class="flag big" title="A gap this large usually means news we haven't caught">check the news</span>` : "");
      const url = safeUrl(r.url);
      const src = r.source === "kalshi" ? (url ? `<a class="link" href="${url}" target="_blank" rel="noopener">Kalshi ↗</a>` : "Kalshi") : esc(r.source.replace("book:", ""));
      const price = r.source === "kalshi" ? (r.price * 100).toFixed(0) + "¢" : (r.price > 0 ? "+" : "") + r.price;
      const status = r.inputs?.status ? ` <span class="badge warn" title="Injury designation">${esc(r.inputs.status)}</span>` : "";
      const tip = `our mean ${r.inputs?.our_mean ?? "–"} (${esc(r.inputs?.mean_src ?? "")})${r.inputs?.cv ? ", CV " + r.inputs.cv : ""}${r.spread != null ? ", spread " + Math.round(r.spread * 100) + "¢" : ""}`;
      const cell = {
        player: `<td class="l"><span class="pos ${esc(r.pos)}" style="color:var(--pc);font-weight:700;font-size:11px;margin-right:6px">${esc(r.pos)}</span>${esc(r.player)}${status}${flags}${narrow ? `<small class="what">${esc(r.market_label)}, ${esc(r.rung)} (${esc(r.side)})</small>` : ""}</td>`,
        team: `<td class="l">${esc(r.team)}</td>`, market_label: `<td class="l">${esc(r.market_label)}</td>`, rung: `<td class="l">${esc(r.rung)}</td>`, side: `<td class="l">${esc(r.side)}</td>`,
        our_p: `<td>${pct(r.our_p)}</td>`, market_p: `<td>${pct(r.market_p)}</td>`, price: `<td>${price}</td>`,
        edge: `<td class="${r.edge > 0 ? "edge-pos" : ""}">${r.edge > 0 ? "+" : ""}${r.edge.toFixed(1)}</td>`,
        ev: `<td class="${r.ev > 0 ? "ev-pos" : ""}">${r.ev > 0 ? "+" : ""}${(r.ev * 100).toFixed(1)}%</td>`, kelly: `<td>${(r.kelly * 100).toFixed(1)}%</td>`, source: `<td class="l">${src}</td>`,
      };
      return `<tr${own ? ` title="${esc(tip)}"` : ""}>${COLS.map(([k]) => cell[k]).join("")}</tr>`;
    }).join("") : `<tr><td colspan="${COLS.length}" class="l" style="text-align:center;color:var(--muted);padding:28px">Nothing matches these filters. Try a smaller gap or clear the search.</td></tr>`;
    $("rows").querySelector("thead").innerHTML = thead;
    $("rows").querySelector("tbody").innerHTML = body;
    $("rows").querySelectorAll("th.sortable").forEach(th => th.onclick = () => { const k = th.dataset.k; if (sortKey === k) sortAsc = !sortAsc; else { sortKey = k; sortAsc = ["player", "team", "market_label", "rung", "side", "source"].includes(k); } render(); });
  }

  ["market", "team", "pos", "minEdge", "search", "hideBig", "hiOnly"].forEach(id => $(id).addEventListener("input", render));
  $("egToggle").addEventListener("click", () => { const box = document.querySelector(".eg-filters"), open = box.classList.toggle("open"); $("egToggle").setAttribute("aria-expanded", String(open)); $("egToggle").textContent = open ? "Hide filters" : "Filters"; });
  render();
  window.GS?.Account?.ready?.then(render);
  matchMedia("(max-width: 700px)").addEventListener?.("change", render);   // owner columns appear once the account check finishes
})();
