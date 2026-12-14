export type MatchResult = "1-0" | "0-1" | "1/2-1/2" | "*"
export type TagKind = "changes_who_is_better" | "sound_sacrifice" | "different_kind_of_game" | "only_one_good_move"
export type TMove = { ply: number; uci: string; san: string; label: string; fen: string; loss_cp: number; best_san: string; eval_after_white: number; only_move: boolean }
export type Ply = { ply: number; uci: string; san: string; label: string; fen: string; eval_before_white: number; eval_after_white: number; loss_cp: number; best_san: string; only_move: boolean }
export type Timeline = { id: string; branch_ply: number; mover: "White" | "Black"; start_fen: string; branch_label: string; real_label: string; moves: TMove[]; end_eval_white: number; real_eval_white: number; real_end_ply: number; tags: { kind: TagKind; text: string }[]; note: string | null; title?: string | null }
export type Game = { id: string; label: string; white: string; black: string; result: MatchResult; date: string | null; round: string; start_fen: string; final_eval_white: number; plies: Ply[]; timelines: Timeline[]; stats: { positions: number; legal_alternatives: number; alternatives_within_threshold: number; candidates_checked: number; timelines_verified: number } }
export type Data = { title: string; short_title?: string; settings: { max_loss_cp: number; branch_depth: number; verify_depth: number }; games: Game[] }

export function isData(value: unknown): value is Data {
  if (!value || typeof value !== "object") return false
  const data = value as Partial<Data>
  return typeof data.title === "string" && !!data.settings && typeof data.settings.max_loss_cp === "number" && typeof data.settings.branch_depth === "number" && typeof data.settings.verify_depth === "number" && Array.isArray(data.games)
}

export function formatEval(value: number) {
  if (Math.abs(value) >= 90000) return value > 0 ? "White mates" : "Black mates"
  const pawns = value / 100
  return `${pawns > 0 ? "+" : ""}${pawns.toFixed(1)}`
}

export function formatScore(value: number) {
  if (Math.abs(value) >= 90000) return value > 0 ? "Mates White" : "Mates Black"
  return `${value > 0 ? "+" : ""}${(value / 100).toFixed(1)}`
}

export function moveNumber(ply: number) {
  return `${Math.ceil(ply / 2)}${ply % 2 ? "." : "..."}`
}

export function evalPercent(value: number) {
  if (Math.abs(value) >= 90000) return value > 0 ? 97 : 3
  return Math.min(97, Math.max(3, 50 + value / 24))
}
