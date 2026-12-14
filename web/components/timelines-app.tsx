"use client"

import { motion } from "framer-motion"
import { Chessboard } from "react-chessboard"
import { useEffect, useMemo, useState } from "react"
import { AlertCircle, ArrowDown, ArrowLeft, ArrowUp, Bookmark, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, GitBranch, Info, Pause, Play, RotateCcw, Settings2, Sparkles } from "lucide-react"
import { isData, type Data, type Game, type Timeline, evalPercent, formatEval, formatScore, moveNumber } from "@/lib/timelines"

function Mark({ kind }: { kind: string }) {
  const common = "size-4 shrink-0"
  if (kind === "sound_sacrifice") return <Sparkles className={common} aria-hidden />
  if (kind === "changes_who_is_better") return <ArrowUp className={common} aria-hidden />
  if (kind === "only_one_good_move") return <AlertCircle className={common} aria-hidden />
  return <GitBranch className={common} aria-hidden />
}

function Brand() {
  return <a href="#top" className="flex items-center gap-3" aria-label="Timelines home"><span className="brand-mark"><span /><span /><span /></span><span className="font-serif text-[22px] tracking-tight">timelines<span className="text-accent">.</span></span></a>
}

function Header({ title }: { title: string }) {
  return <header className="topbar"><div className="mx-auto flex h-full max-w-[1440px] items-center justify-between px-5 md:px-10"><Brand /><div className="hidden items-center gap-2 text-xs tracking-wide text-quiet md:flex"><span className="live-dot" /> MATCH ARCHIVE <span className="mx-2 text-line">/</span> {title}</div><button className="icon-button" aria-label="About Timelines"><CircleHelp size={19} /></button></div></header>
}

function Intro({ data, selectedGame }: { data: Data; selectedGame?: Game }) {
  const name = selectedGame ? `${selectedGame.white} vs ${selectedGame.black}` : "World Championship Match"
  return <motion.section className="intro" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }}><div className="eyebrow"><span className="eyebrow-rule" /> ALTERNATIVE CHESS HISTORIES</div><div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end"><div><h1 className="font-serif text-balance">Every move,<br className="hidden sm:block" /> a <em>different</em> future.</h1><p className="intro-copy">Replay a world championship match. Then follow the moves that almost changed everything.</p></div><div className="match-stamp"><span className="stamp-label">NOW EXPLORING</span><span className="stamp-match">{name}</span><span className="stamp-date">{selectedGame?.round || "A match, reimagined"}{selectedGame?.date ? ` · ${selectedGame.date}` : ""}</span></div></div></motion.section>
}

function MatchNav({ data, activeId, onSelect }: { data: Data; activeId?: string; onSelect: (id: string) => void }) {
  return <div className="match-nav-wrap"><div className="match-nav-head"><span>THE MATCH</span><span>{String(data.games.length).padStart(2, "0")} GAMES</span></div><div className="match-nav" role="tablist" aria-label="Match games">{data.games.map((game, index) => <button key={game.id} role="tab" aria-selected={game.id === activeId} className={`match-tab ${game.id === activeId ? "active" : ""}`} onClick={() => onSelect(game.id)}><span className="tab-number">{String(index + 1).padStart(2, "0")}</span><span className="tab-label">{game.label}</span><span className="tab-result">{game.result}</span></button>)}</div></div>
}

function EvalBar({ score }: { score: number }) {
  const percentage = evalPercent(score)
  return <div className="eval-column" aria-label={`Evaluation: ${formatEval(score)}`}><div className="eval-score">{formatScore(score)}</div><div className="eval-track"><div className="eval-white" style={{ height: `${percentage}%` }} /><div className="eval-black" /></div><span className="eval-side">{score >= 0 ? "WHITE" : "BLACK"}</span></div>
}

function BoardPanel({ game, timeline, plyIndex, onPlyChange, onBranch }: { game: Game; timeline: Timeline | null; plyIndex: number; onPlyChange: (index: number) => void; onBranch: (timeline: Timeline | null) => void }) {
  const [playing, setPlaying] = useState(false)
  const [flip, setFlip] = useState(false)
  const moves = timeline ? timeline.moves : game.plies
  const startFen = timeline ? timeline.start_fen : game.start_fen
  const fen = plyIndex < 0 ? startFen : moves[Math.min(plyIndex, moves.length - 1)]?.fen || startFen
  const score = plyIndex < 0 ? (timeline ? timeline.real_eval_white : 0) : timeline ? moves[Math.min(plyIndex, moves.length - 1)]?.eval_after_white ?? 0 : moves[Math.min(plyIndex, moves.length - 1)]?.eval_after_white ?? 0
  const move = plyIndex >= 0 ? moves[Math.min(plyIndex, moves.length - 1)] : null
  const currentRealPly = timeline ? Math.min(timeline.branch_ply + Math.max(0, plyIndex), game.plies.length - 1) : plyIndex
  const activeTimeline = timeline
  useEffect(() => { setPlaying(false) }, [game.id, timeline?.id])
  useEffect(() => {
    if (!playing) return
    const timer = window.setInterval(() => onPlyChange(plyIndex >= moves.length - 1 ? -1 : plyIndex + 1), 1150)
    return () => window.clearInterval(timer)
  }, [playing, plyIndex, moves.length, onPlyChange])
  const options = useMemo(() => ({ position: fen, boardOrientation: flip ? "black" as const : "white" as const, allowDragging: false, animationDurationInMs: 220, boardStyle: { borderRadius: "4px", overflow: "hidden" }, darkSquareStyle: { backgroundColor: "#54736d" }, lightSquareStyle: { backgroundColor: "#e8e5d8" }, showNotation: true }), [fen, flip])
  const realPosition = currentRealPly < 0 ? game.start_fen : game.plies[Math.max(0, currentRealPly)]?.fen || game.start_fen
  const realScore = currentRealPly < 0 ? 0 : game.plies[Math.max(0, currentRealPly)]?.eval_after_white || 0
  return <section className="board-panel" aria-label="Chess position replay"><div className="players-row"><div className="player-card"><span className="player-piece black-piece">♚</span><span><b>{game.black}</b><small>BLACK</small></span></div><span className="versus">VS</span><div className="player-card"><span className="player-piece white-piece">♔</span><span><b>{game.white}</b><small>WHITE</small></span></div></div>
    <div className="board-stage"><div className="board-wrap"><div className="board-caption top-caption"><span>{timeline ? "ALTERNATIVE LINE" : "THE REAL GAME"}</span><span>{move ? `${moveNumber(move.ply)} ${move.san}` : "Starting position"}</span></div><div className="board-with-eval"><EvalBar score={score} /><div className="board"><Chessboard options={options} /></div></div><div className="board-caption bottom-caption"><span>{timeline ? timeline.title || timeline.branch_label : game.label}</span><span>{timeline ? "WHAT IF" : game.result}</span></div></div></div>
    <div className="transport"><div className="transport-actions"><button className="transport-button" aria-label="Go to start" onClick={() => onPlyChange(-1)}><RotateCcw /></button><button className="transport-button" aria-label="Previous move" onClick={() => onPlyChange(Math.max(-1, plyIndex - 1))}><ChevronLeft /></button><button className="play-button" aria-label={playing ? "Pause replay" : "Play replay"} onClick={() => setPlaying(!playing)}>{playing ? <Pause /> : <Play />}</button><button className="transport-button" aria-label="Next move" onClick={() => onPlyChange(Math.min(moves.length - 1, plyIndex + 1))}><ChevronRight /></button><button className={`transport-button flip-button ${flip ? "selected" : ""}`} aria-label="Flip board" onClick={() => setFlip(!flip)}><ArrowDown /></button></div><div className="ply-count"><span>{plyIndex < 0 ? "START" : `${moveNumber(moves[plyIndex]?.ply || 1)} ${moves[plyIndex]?.san || ""}`}</span><span className="count-divider">/</span><span>{moves.length} plies</span></div></div>
    <div className="real-compare"><div className="compare-heading"><span>REAL GAME AT THIS MOMENT</span><span>{timeline ? moveNumber(currentRealPly + 1) : "LIVE POSITION"}</span></div><div className="compare-row"><div className="mini-board"><Chessboard options={{ position: realPosition, boardOrientation: flip ? "black" : "white", allowDragging: false, animationDurationInMs: 0, showNotation: false, darkSquareStyle: { backgroundColor: "#54736d" }, lightSquareStyle: { backgroundColor: "#e8e5d8" } }} /></div><div className="compare-info"><span>{timeline ? (currentRealPly >= 0 ? game.plies[currentRealPly]?.san : "Starting position") : "Same as main line"}</span><small>{timeline ? "The move they actually played" : "Compare an alternative to reveal the fork"}</small></div><b>{formatEval(realScore)}</b></div></div>
    {activeTimeline && <button className="return-line" onClick={() => onBranch(null)}><ArrowLeft size={15} /> Return to the real game</button>}
  </section>
}

function MoveStrip({ game, timeline, plyIndex, onSelect, onBranch }: { game: Game; timeline: Timeline | null; plyIndex: number; onSelect: (index: number) => void; onBranch: (timeline: Timeline | null) => void }) {
  const moves = timeline ? timeline.moves : game.plies
  const branchOffset = timeline ? timeline.branch_ply : 0
  const grouped: { number: number; white?: typeof moves[number]; black?: typeof moves[number]; whiteIndex?: number; blackIndex?: number }[] = []
  moves.forEach((item, index) => {
    const absolutePly = branchOffset + index
    const number = Math.floor(absolutePly / 2) + 1
    let row = grouped[grouped.length - 1]
    if (!row || row.number !== number) { row = { number }; grouped.push(row) }
    if (absolutePly % 2 === 0) { row.white = item; row.whiteIndex = index }
    else { row.black = item; row.blackIndex = index }
  })
  return <div className="moves-panel"><div className="panel-heading"><div><span className="panel-kicker">MOVE BY MOVE</span><h3>The score</h3></div><span className="move-total">{moves.length} PLIES</span></div><div className="move-list" aria-label="Moves">{grouped.map(row => <div className="move-row" key={row.number}><span className="move-number">{row.number}.</span>{([row.white, row.black] as const).map((entry, side) => { const index = side === 0 ? row.whiteIndex : row.blackIndex; if (!entry || index === undefined) return <span key={side} className="move-cell empty">—</span>; const original = timeline ? game.plies[branchOffset + index] : entry; const deviates = !!timeline && original?.san !== entry.san; return <button key={side} onClick={() => onSelect(index)} className={`move-cell ${plyIndex === index ? "current" : ""} ${entry.only_move ? "only-move" : ""} ${deviates ? "deviates" : ""}`} title={`${entry.label}${entry.only_move ? " · only move" : ""}`}>{entry.san}{entry.only_move && <span className="move-star">✦</span>}</button> })}</div>)}</div><div className="move-legend"><span><i className="legend-current" />Current position</span><span><i className="legend-best" />Only good move</span></div><div className="branch-note"><Info size={15} /><span>{timeline ? `This line branches after ${timeline.branch_label}. ` : "A gold star marks the only move that held the position. "}Every move has been engine-checked.</span></div>
    {timeline && <button className="switch-line" onClick={() => onBranch(null)}>Back to main line <ArrowLeft size={14} /></button>}
  </div>
}

function EvalGraph({ game, timeline, onBranch }: { game: Game; timeline: Timeline | null; onBranch: (timeline: Timeline | null) => void }) {
  const real = game.plies
  const candidates = timeline ? timeline.moves : []
  const width = 600, height = 152, inset = 8
  const xAt = (index: number, length: number) => inset + (length <= 1 ? 0 : index * (width - inset * 2) / (length - 1))
  const yAt = (score: number) => Math.min(height - 8, Math.max(8, height / 2 - score / 22))
  const points = (items: { eval_after_white: number }[]) => items.map((item, index) => `${xAt(index, items.length)},${yAt(item.eval_after_white)}`).join(" ")
  const nearestTimelineAt = (index: number) => game.timelines.filter(candidate => candidate.branch_ply === index).slice(0, 4)
  return <section className="graph-panel"><div className="panel-heading graph-heading"><div><span className="panel-kicker">THE MOMENTUM</span><h3>Evaluation over time</h3></div><span className="graph-key"><i className="key-real" />Real game <i className="key-alt" />This timeline</span></div><div className="graph-wrap"><div className="graph-zero">0.0</div><svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Evaluation changes across the game" preserveAspectRatio="none"><line x1="0" x2={width} y1={height / 2} y2={height / 2} className="graph-midline"/><line x1="0" x2={width} y1="20" y2="20" className="graph-faint"/><line x1="0" x2={width} y1={height - 14} y2={height - 14} className="graph-faint"/><polyline points={points(real)} className="graph-real" />{timeline && <polyline points={points(candidates)} className="graph-alt" />}{nearestTimelineAt(Math.max(0, timeline ? timeline.branch_ply : Math.floor(real.length / 2))).map((candidate, index) => { const px = xAt(candidate.branch_ply, real.length); return <g key={candidate.id} role="button" tabIndex={0} aria-label={`Explore ${candidate.title || candidate.branch_label}`} onClick={() => onBranch(candidate)} onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") onBranch(candidate) }}><circle cx={px} cy={yAt(real[candidate.branch_ply]?.eval_after_white || 0)} r="10" className="branch-hit"/><circle cx={px} cy={yAt(real[candidate.branch_ply]?.eval_after_white || 0)} r="3.5" className="branch-dot"/><title>{candidate.title || candidate.branch_label}</title></g> })}</svg></div><div className="graph-axis"><span>MOVE 1</span><span>{`MOVE ${Math.ceil(real.length / 2)}`}</span><span>{game.result}</span></div><p className="graph-help">Select a gold marker to explore a verified alternative.</p></section>
}

function TimelineCard({ timeline, index, active, onClick }: { timeline: Timeline; index: number; active: boolean; onClick: () => void }) {
  const gain = timeline.end_eval_white - timeline.real_eval_white
  const description = timeline.tags[0]?.text || "A different way the game could have unfolded"
  return <button className={`timeline-card ${active ? "active" : ""}`} onClick={onClick}><div className="timeline-card-top"><span className="card-index">{String(index + 1).padStart(2, "0")}</span><span className="card-branch">{moveNumber(timeline.branch_ply + 1)} <b>{timeline.branch_label}</b><ChevronRight size={14} /></span><Bookmark size={17} className="bookmark-icon" /></div><div className="timeline-card-title">{timeline.title || description}</div><div className="timeline-card-description">{timeline.note || description}</div><div className="timeline-card-bottom"><div className="timeline-tags">{timeline.tags.slice(0, 2).map(tag => <span key={tag.kind}><Mark kind={tag.kind} />{tag.text}</span>)}</div><div className={`eval-change ${gain > 0 ? "positive" : gain < 0 ? "negative" : "neutral"}`}>{gain > 0 ? "+" : ""}{(gain / 100).toFixed(1)}<small> eval</small></div></div></button>
}

function TimelineShelf({ game, active, onBranch }: { game: Game; active: Timeline | null; onBranch: (timeline: Timeline | null) => void }) {
  const timelines = [...game.timelines].sort((a, b) => Math.abs(b.end_eval_white - b.real_eval_white) - Math.abs(a.end_eval_white - a.real_eval_white))
  return <section className="timeline-shelf"><div className="shelf-heading"><div><span className="panel-kicker">ALTERNATIVE HISTORIES</span><h2>What if?</h2><p>Every line is engine-verified. Each one begins with a move the players could have played.</p></div><div className="shelf-count"><span>{String(timelines.length).padStart(2, "0")}</span><small>VERIFIED<br/>TIMELINES</small></div></div>{timelines.length ? <div className="timeline-grid">{timelines.map((item, index) => <TimelineCard key={item.id} timeline={item} index={index} active={active?.id === item.id} onClick={() => onBranch(active?.id === item.id ? null : item)} />)}</div> : <div className="no-timelines"><GitBranch size={18}/><span>No verified alternatives in this game.</span></div>}</section>
}

function LoadingState() { return <div className="loading-state"><div className="loader-mark"><span/><span/><span/></div><p>Setting the pieces…</p></div> }
function EmptyState({ reason, onRetry }: { reason: string; onRetry: () => void }) { return <main className="empty-state"><div className="empty-mark"><AlertCircle size={22}/></div><span className="panel-kicker">MATCH DATA UNAVAILABLE</span><h1 className="font-serif">The board is waiting.</h1><p>{reason}</p><div className="empty-instructions"><code>public/timelines.json</code><span>Expected: a JSON file with a match title, settings, and games array.</span></div><button className="empty-retry" onClick={onRetry}><RotateCcw size={15}/> Try again</button></main> }

export function TimelinesApp() {
  const [data, setData] = useState<Data | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [gameId, setGameId] = useState("")
  const [timeline, setTimeline] = useState<Timeline | null>(null)
  const [plyIndex, setPlyIndex] = useState(-1)
  const [showNotes, setShowNotes] = useState(false)
  const load = async () => {
    setLoading(true); setError("")
    try {
      const response = await fetch("/timelines.json", { cache: "no-store" })
      if (!response.ok) throw new Error("The match file could not be found. Add your timelines.json file to the public folder and try again.")
      const value: unknown = await response.json()
      if (!isData(value)) throw new Error("The match file does not match the expected data shape. Check that it contains a title, settings, and a games array.")
      if (!value.games.length) throw new Error("This match file does not contain any games yet. Add at least one game to timelines.json and try again.")
      setData(value); setGameId(value.games[0].id)
    } catch (caught) { setData(null); setError(caught instanceof Error ? caught.message : "The match data could not be loaded.") }
    finally { setLoading(false) }
  }
  useEffect(() => { void load() }, [])
  const game = data?.games.find(item => item.id === gameId) || data?.games[0]
  const branch = (selected: Timeline | null) => { setTimeline(selected); setPlyIndex(-1) }
  if (loading) return <div className="app-shell"><Header title="Loading match"/><LoadingState/></div>
  if (error || !data || !game) return <div className="app-shell" id="top"><Header title="Awaiting data"/><EmptyState reason={error || "The match data is not available yet."} onRetry={() => void load()}/></div>
  return <div className="app-shell" id="top"><Header title={data.short_title || data.title}/><main className="mx-auto max-w-[1440px] px-5 pb-16 md:px-10"><Intro data={data} selectedGame={game}/><MatchNav data={data} activeId={game.id} onSelect={(id) => { setGameId(id); setTimeline(null); setPlyIndex(-1) }}/><div className="explorer-grid"><BoardPanel game={game} timeline={timeline} plyIndex={plyIndex} onPlyChange={setPlyIndex} onBranch={branch}/><div className="right-rail"><MoveStrip game={game} timeline={timeline} plyIndex={plyIndex} onSelect={setPlyIndex} onBranch={branch}/><EvalGraph game={game} timeline={timeline} onBranch={branch}/></div></div><TimelineShelf game={game} active={timeline} onBranch={branch}/><section className="method-note"><div className="method-icon"><Settings2 size={17}/></div><div><span className="panel-kicker">HOW THESE LINES ARE MADE</span><p>Alternatives are checked by Stockfish at depth {data.settings.verify_depth}. A move is included only when its evaluation loss stays within {data.settings.max_loss_cp} centipawns. No invented continuations; only positions the players could have reached.</p></div><button aria-expanded={showNotes} onClick={() => setShowNotes(!showNotes)}>{showNotes ? "Less" : "Method"}<ChevronDown size={15}/></button>{showNotes && <p className="method-detail">The real game and each candidate line are evaluated from White&apos;s perspective. Alternative lines begin at the position before the indicated real move; their remaining plies are paired against the corresponding real-game positions.</p>}</section></main><footer className="footer"><div className="mx-auto flex max-w-[1440px] flex-col gap-4 px-5 py-8 md:flex-row md:items-center md:justify-between md:px-10"><Brand/><span>Made for the moves that never happened.</span><span className="footer-engine">STOCKFISH VERIFIED · OPEN CHESS PIECE ARTWORK</span></div></footer></div>
}
