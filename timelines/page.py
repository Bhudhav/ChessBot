"""Builds one self-contained web page from the analysis: no server, nothing loaded from other sites."""
import html
import json

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE_SHORT__</title>
<meta name="claude:search" content="An interactive chess board that replays every game of a world championship match and shows alternative timelines: lines both players could really have played, each move checked by Stockfish. Pick a game, step through the moves, and open a timeline to walk it and compare it with the real game. Dark wine page with a wooden board and cyan branch markers, like a multiverse viewer for chess games.">
<style>
:root{color-scheme:dark;--bg:#2a0f16;--bg2:#3a1620;--ink:#f6eee6;--mute:#cdb9b4;--line:#5a2a35;--acc:#38d1ff;--light:#f0d9b5;--dark:#b58863;--hi:#f6f669}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:16px/1.55 Inter,"Segoe UI",system-ui,-apple-system,sans-serif;overflow-x:clip}
.band{padding-block:clamp(20px,3vw,40px);padding-inline:max(5vw,16px)}
.wrap{max-width:1240px;margin:0 auto}
h1{font-size:clamp(32px,5vw,52px);line-height:1.05;margin:0 0 12px;font-weight:700;letter-spacing:-.01em}
.lede{max-width:70ch;color:var(--mute);margin:0}
.lede b{color:var(--ink);font-weight:600}
.stats{display:flex;flex-wrap:wrap;gap:12px 36px;margin-top:22px}
.stat b{display:block;font-size:clamp(26px,3.4vw,40px);line-height:1;font-weight:700}
.stat span{color:var(--mute);font-size:14px}
.stat.acc b{color:var(--acc)}
.games{display:flex;gap:8px;overflow-x:auto;padding-bottom:6px;margin-top:22px}
.games button{flex:none;min-height:44px;padding:6px 14px;border-radius:10px;border:1px solid var(--line);background:var(--bg2);color:var(--ink);font:inherit;font-size:15px;cursor:pointer}
.games button[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.games small{display:block;font-size:12px;opacity:.75}
main{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:clamp(18px,3vw,40px);align-items:start}
@media(max-width:860px){main{grid-template-columns:minmax(0,1fr)}}
.boardbox{display:grid;grid-template-columns:22px minmax(0,1fr);gap:10px}
.evalbar{position:relative;border-radius:6px;overflow:hidden;background:#111;border:1px solid var(--line)}
.evalbar i{position:absolute;left:0;right:0;bottom:0;background:#f4f4f4;transition:height .25s}
.board{display:grid;grid-template-columns:repeat(8,1fr);aspect-ratio:1;border-radius:6px;overflow:hidden;box-shadow:0 18px 40px rgba(0,0,0,.45)}
.sq{position:relative;display:grid;place-items:center;font-size:clamp(22px,5.2vw,46px);line-height:1;user-select:none}
.sq.l{background:var(--light)}.sq.d{background:var(--dark)}
.sq.m::after{content:"";position:absolute;inset:0;background:var(--hi);opacity:.42}
.sq.t::after{content:"";position:absolute;inset:0;background:var(--acc);opacity:.45}
.pc{position:relative;z-index:1}
.pc.w{color:#fff;text-shadow:0 0 2px #000,0 0 1px #000,0 1px 0 #000}
.pc.b{color:#161616;text-shadow:0 0 1px rgba(255,255,255,.35)}
.coord{position:absolute;font-size:10px;font-weight:700;opacity:.7;z-index:2}
.coord.f{right:3px;bottom:1px}.coord.r{left:3px;top:1px}
.sq.l .coord{color:var(--dark)}.sq.d .coord{color:var(--light)}
.nav{display:flex;gap:8px;margin:12px 0 0 32px;flex-wrap:wrap;align-items:center}
.nav button,.btn{min-height:44px;min-width:44px;padding:6px 14px;border-radius:10px;border:1px solid var(--line);background:var(--bg2);color:var(--ink);font:inherit;cursor:pointer}
.nav button:focus-visible,.btn:focus-visible,.games button:focus-visible,.mv:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.where{color:var(--mute);font-size:14px;margin-left:4px}
.mode{display:inline-block;font-size:13px;padding:3px 10px;border-radius:99px;background:var(--acc);color:#04202b;font-weight:700;margin-bottom:8px}
.mode.real{background:var(--ink);color:var(--bg)}
h2{font-size:22px;line-height:1.2;margin:0 0 4px}
.sub{color:var(--mute);font-size:14px;margin:0 0 14px}
.moves{display:flex;flex-wrap:wrap;gap:2px 4px;max-height:260px;overflow:auto;padding:10px;border:1px solid var(--line);border-radius:10px;background:var(--bg2)}
.num{color:var(--mute);font-size:13px;padding:6px 2px 6px 6px}
.mv{border:0;background:none;color:var(--ink);font:inherit;font-size:15px;padding:6px 7px;border-radius:6px;cursor:pointer;min-height:32px}
.mv.on{background:var(--ink);color:var(--bg)}
.mv.br{box-shadow:inset 0 -3px 0 var(--acc)}
.mv.om{text-decoration:underline dotted;text-underline-offset:4px}
.mv.tl{color:var(--acc)}.mv.tl.on{background:var(--acc);color:#04202b}
.mv.past{opacity:.55}
.mv small{font-size:11px;opacity:.8;margin-left:3px}
.key{display:flex;flex-wrap:wrap;gap:6px 16px;color:var(--mute);font-size:13px;margin:8px 0 18px}
.key i{display:inline-block;width:18px;height:3px;background:var(--acc);vertical-align:middle;margin-right:6px}
.cards{display:grid;gap:12px}
.card{border:1px solid var(--line);border-radius:12px;padding:14px 16px;background:var(--bg2)}
.card.on{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc)}
.card h3{font-size:17px;margin:0 0 6px}
.card h3 em{font-style:normal;color:var(--acc)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 8px}
.chip{font-size:12.5px;padding:3px 9px;border-radius:99px;border:1px solid var(--acc);color:var(--acc)}
.card p{margin:6px 0;font-size:15px}
.card .why{color:var(--mute);font-size:14px}
.note{border-left:3px solid var(--acc);padding-left:10px}
.note b{font-size:12.5px;color:var(--mute);font-weight:600;display:block}
.check{font-size:13px;color:var(--mute)}
.compare{display:grid;grid-template-columns:120px minmax(0,1fr);gap:14px;align-items:center;margin-top:14px;padding:12px;border:1px dashed var(--line);border-radius:12px}
.compare .board{box-shadow:none}.compare .sq{font-size:13px}.compare .coord{display:none}
.compare p{margin:0;font-size:14px;color:var(--mute)}
.empty{color:var(--mute);border:1px dashed var(--line);border-radius:12px;padding:16px}
footer{color:var(--mute);font-size:14px;border-top:1px solid var(--line)}
footer p{max-width:80ch}
@media(prefers-reduced-motion:reduce){.evalbar i{transition:none}}
</style>
</head>
<body>
<header class="band"><div class="wrap">
<h1>__TITLE__</h1>
<p class="lede">Every game of the match, and the timelines it could have taken. A timeline is a line <b>both players could really have played</b>: Stockfish checked every move, for both sides, and each one is within <b>__THRESHOLD__ pawns</b> of its best move in that position. Claude wrote the notes, and code checked every move and number in them.</p>
<div class="stats" id="stats"></div>
<div class="games" id="games" role="group" aria-label="Games"></div>
</div></header>
<section class="band" style="padding-top:0"><div class="wrap">
<main>
<div>
<div class="boardbox"><div class="evalbar" id="evalbar" aria-hidden="true"><i id="evalfill"></i></div><div class="board" id="board" role="img" aria-label="Chess board"></div></div>
<div class="nav">
<button id="first" aria-label="First move">&#9198;</button><button id="prev" aria-label="Previous move">&#9664;</button><button id="next" aria-label="Next move">&#9654;</button><button id="last" aria-label="Last move">&#9197;</button>
<span class="where" id="where"></span>
</div>
</div>
<div>
<span class="mode real" id="mode">Real game</span>
<h2 id="gtitle"></h2>
<p class="sub" id="gsub"></p>
<div class="moves" id="moves"></div>
<div class="key"><span><i></i>a timeline starts here</span><span><u style="text-decoration:underline dotted">dotted</u>: the only good move</span></div>
<div id="panel"></div>
</div>
</main>
</div></section>
<footer class="band"><div class="wrap">
<p>How it works: python-chess reads the games. Stockfish (depth __BDEPTH__ for the real moves, __VDEPTH__ for checking timelines) ranks the moves in every position. Any move within __THRESHOLD__ pawns of the best one, other than the move played, starts a timeline, and every later move in it is checked the same way on its own. Tags are worked out in code from the boards and scores. Engine scores at a fixed depth can change with a deeper search, so treat them as strong estimates, not proof.</p>
<p>Built with Claude Code agents (planner, tester, coder, reviewer). The engine handles the chess; the language model only handles the words.</p>
</div></footer>
<script type="application/json" id="data">__DATA__</script>
<script>
{
const D = JSON.parse(document.getElementById('data').textContent);
const G = D.games;
const GLYPH = {k:'♚',q:'♛',r:'♜',b:'♝',n:'♞',p:'♟'};
const TAG = {changes_who_is_better:"Changes who's better", sound_sacrifice:'Sound sacrifice', different_kind_of_game:'Different kind of game', only_one_good_move:'Only one good move'};
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = cp => Math.abs(cp) >= 90000 ? (cp > 0 ? 'White mates' : 'Black mates') : (cp >= 0 ? '+' : '') + (cp / 100).toFixed(1);
const num = n => Number(n || 0).toLocaleString('en');
let S = {g: 0, t: -1, c: 0};

function squares(fen, marks) {
  const rows = fen.split(' ')[0].split('/');
  let out = '';
  rows.forEach((row, r) => {
    let f = 0;
    for (const ch of row) {
      if (/\d/.test(ch)) { for (let i = 0; i < +ch; i++) { out += cell(r, f, ''); f++; } }
      else { out += cell(r, f, ch); f++; }
    }
  });
  return out;
  function cell(r, f, ch) {
    const sq = 'abcdefgh'[f] + (8 - r);
    const cls = ((r + f) % 2 ? 'd' : 'l') + (marks[sq] ? ' ' + marks[sq] : '');
    const piece = ch ? `<span class="pc ${ch === ch.toUpperCase() ? 'w' : 'b'}">${GLYPH[ch.toLowerCase()]}</span>` : '';
    const coords = (r === 7 ? `<span class="coord f">${'abcdefgh'[f]}</span>` : '') + (f === 0 ? `<span class="coord r">${8 - r}</span>` : '');
    return `<div class="sq ${cls}">${piece}${coords}</div>`;
  }
}
function marksFor(uci, cls) { return uci ? {[uci.slice(0, 2)]: cls, [uci.slice(2, 4)]: cls} : {}; }
function realFen(g, c) { return c === 0 ? g.start_fen : g.plies[c - 1].fen; }
function realEval(g, c) { return c === 0 ? (g.plies[0] ? g.plies[0].eval_before_white : 0) : g.plies[c - 1].eval_after_white; }

function stats() {
  const t = {games: G.length, positions: 0, legal: 0, within: 0, verified: 0};
  G.forEach(g => { const s = g.stats || {}; t.positions += s.positions || 0; t.legal += s.legal_alternatives || 0; t.within += s.alternatives_within_threshold || 0; t.verified += (g.timelines || []).length; });
  document.getElementById('stats').innerHTML = [
    [num(t.games), 'games'], [num(t.positions), 'positions analysed'], [num(t.legal), 'other moves looked at'],
    [num(t.within), `within ${D.settings.max_loss_cp / 100} pawns of best`], [num(t.verified), 'timelines checked move by move', 'acc']
  ].map(([b, s, c]) => `<div class="stat ${c || ''}"><b>${esc(b)}</b><span>${esc(s)}</span></div>`).join('');
}
function games() {
  document.getElementById('games').innerHTML = G.map((g, i) =>
    `<button data-g="${i}" aria-pressed="${i === S.g}">${esc(g.label)}<small>${esc(g.result.replace('1/2', '½').replace('1/2', '½'))} · ${(g.timelines || []).length} timelines</small></button>`).join('');
}
function view() {
  const g = G[S.g], t = S.t >= 0 ? g.timelines[S.t] : null;
  let fen, ev, marks, where;
  if (t) {
    fen = S.c === 0 ? t.start_fen : t.moves[S.c - 1].fen;
    ev = S.c === 0 ? g.plies[t.branch_ply].eval_before_white : t.moves[S.c - 1].eval_after_white;
    marks = S.c === 0 ? {} : marksFor(t.moves[S.c - 1].uci, 't');
    where = S.c === 0 ? `Before ${t.real_label}: where the timelines split` : `Timeline: ${t.moves[S.c - 1].label}`;
  } else {
    fen = realFen(g, S.c); ev = realEval(g, S.c);
    marks = S.c === 0 ? {} : marksFor(g.plies[S.c - 1].uci, 'm');
    where = S.c === 0 ? 'Start' : `Real game: ${g.plies[S.c - 1].label}`;
  }
  document.getElementById('board').innerHTML = squares(fen, marks);
  const pct = 50 + 50 * Math.tanh(ev / 400);
  document.getElementById('evalfill').style.height = pct + '%';
  document.getElementById('where').textContent = `${where} \u00B7 Stockfish ${fmt(ev)}`;
  const mode = document.getElementById('mode');
  mode.textContent = t ? 'Timeline' : 'Real game'; mode.className = 'mode' + (t ? '' : ' real');
  document.getElementById('gtitle').textContent = `${g.label}: ${g.white} vs ${g.black}`;
  document.getElementById('gsub').textContent = `${g.result}${g.date ? ' · ' + g.date : ''} · ${g.plies.length} plies · ${(g.stats || {}).alternatives_within_threshold || 0} moves within ${D.settings.max_loss_cp / 100} pawns of best`;
  moves(g, t); panel(g, t);
}
function moves(g, t) {
  const branch = new Set((g.timelines || []).map(x => x.branch_ply));
  let h = '';
  const upto = t ? t.branch_ply : g.plies.length;
  for (let i = 0; i < upto; i++) {
    const p = g.plies[i];
    if (i % 2 === 0) h += `<span class="num">${i / 2 + 1}.</span>`;
    const cls = ['mv', !t && S.c === i + 1 ? 'on' : '', branch.has(i) ? 'br' : '', p.only_move ? 'om' : '', t ? 'past' : ''].join(' ');
    h += `<button class="${cls}" data-c="${i + 1}" ${t ? 'data-real="1"' : ''}>${esc(p.san)}</button>`;
  }
  if (t) {
    t.moves.forEach((m, k) => {
      const i = t.branch_ply + k;
      if (i % 2 === 0 || k === 0) h += `<span class="num">${Math.floor(i / 2) + 1}.${i % 2 ? '..' : ''}</span>`;
      const cls = ['mv tl', S.c === k + 1 ? 'on' : '', m.only_move ? 'om' : ''].join(' ');
      h += `<button class="${cls}" data-c="${k + 1}" title="${esc(m.loss_cp === 0 ? "Stockfish's top move" : (m.loss_cp / 100).toFixed(2) + ' pawns from best')}">${esc(m.san)}</button>`;
    });
  }
  const el = document.getElementById('moves'); el.innerHTML = h;
  const on = el.querySelector('.on'); if (on) on.scrollIntoView({block: 'nearest'});
}
function card(g, t, k) {
  const worst = Math.max(...t.moves.map(m => m.loss_cp));
  const chips = t.tags.map(x => `<span class="chip">${esc(TAG[x.kind] || x.kind)}</span>`).join('');
  const why = t.tags.map(x => `<p class="why">${esc(x.text)}</p>`).join('');
  const note = t.note ? `<p class="note"><b>Claude's note (checked)</b>${esc(t.note)}</p>` : '';
  return `<div class="card ${S.t === k ? 'on' : ''}">
    <h3><em>${esc(t.branch_label)}</em> instead of ${esc(t.real_label)}</h3>
    <div class="chips">${chips}</div>${note}${why}
    <p class="check">Stockfish check: ${t.moves.length} moves, every one within ${D.settings.max_loss_cp / 100} pawns of best (furthest ${(worst / 100).toFixed(2)}). Ends ${esc(fmt(t.end_eval_white))}; the real game was ${esc(fmt(t.real_eval_white))}.</p>
    <button class="btn" data-t="${k}">${S.t === k ? 'Back to the real game' : 'Walk this timeline'}</button></div>`;
}
function panel(g, t) {
  const el = document.getElementById('panel');
  if (!g.timelines || !g.timelines.length) { el.innerHTML = '<p class="empty">No timeline in this game passed every check.</p>'; return; }
  let compare = '';
  if (t && S.c > 0) {
    const realPly = Math.min(t.branch_ply + S.c, g.plies.length);
    compare = `<div class="compare"><div class="board">${squares(realFen(g, realPly), marksFor(realPly ? g.plies[realPly - 1].uci : '', 'm'))}</div>
      <p>The real game at the same moment${realPly ? ' (after ' + esc(g.plies[realPly - 1].label) + ')' : ''}: ${esc(fmt(realEval(g, realPly)))}. This timeline: ${esc(fmt(t.moves[S.c - 1].eval_after_white))}.</p></div>`;
  }
  const order = t ? [S.t, ...g.timelines.map((_, k) => k).filter(k => k !== S.t)] : g.timelines.map((_, k) => k);
  el.innerHTML = compare + '<div class="cards" style="margin-top:14px">' + order.map(k => card(g, g.timelines[k], k)).join('') + '</div>';
}
function len() { const g = G[S.g]; return S.t >= 0 ? g.timelines[S.t].moves.length : g.plies.length; }
function go(c) { S.c = Math.max(0, Math.min(len(), c)); view(); }
document.getElementById('games').addEventListener('click', e => { const b = e.target.closest('[data-g]'); if (!b) return; S = {g: +b.dataset.g, t: -1, c: 0}; open(); games(); view(); });
document.getElementById('moves').addEventListener('click', e => { const b = e.target.closest('[data-c]'); if (!b) return; if (b.dataset.real) { S.t = -1; } go(+b.dataset.c); });
document.getElementById('panel').addEventListener('click', e => { const b = e.target.closest('[data-t]'); if (!b) return; const k = +b.dataset.t; if (S.t === k) { const bp = G[S.g].timelines[k].branch_ply; S.t = -1; go(bp); } else { S.t = k; go(1); } });
document.getElementById('first').onclick = () => go(0);
document.getElementById('prev').onclick = () => go(S.c - 1);
document.getElementById('next').onclick = () => go(S.c + 1);
document.getElementById('last').onclick = () => go(len());
document.addEventListener('keydown', e => { if (e.target.closest('input,textarea')) return; if (e.key === 'ArrowLeft') go(S.c - 1); if (e.key === 'ArrowRight') go(S.c + 1); });
function open() { const g = G[S.g]; S.c = g.timelines && g.timelines.length ? g.timelines[0].branch_ply : 0; }
S.g = Math.max(0, G.findIndex(g => g.timelines && g.timelines.length));
open(); stats(); games(); view();
}
</script>
</body>
</html>
"""


def render(data):
    """data: {"title": str, "settings": {...}, "games": [game reports from finder.analyse_game]}."""
    s = data.get("settings", {})
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    title = data.get("title") or "Match timelines"
    out = TEMPLATE
    for k, v in {
        "__TITLE_SHORT__": html.escape(data.get("short_title") or "Match timelines"),
        "__TITLE__": html.escape(title),
        "__THRESHOLD__": f"{s.get('max_loss_cp', 30) / 100:.1f}",
        "__BDEPTH__": str(s.get("branch_depth", "")),
        "__VDEPTH__": str(s.get("verify_depth", "")),
        "__DATA__": payload,
    }.items():
        out = out.replace(k, v)
    return out
