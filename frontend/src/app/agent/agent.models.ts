/**
 * Forme des données renvoyées par la route /api/v1/agent/{fen}.
 *
 * Copie, côté Angular, des schémas Pydantic de backend/app/schemas.py :
 * si un champ change là-bas, il faut le changer ici.
 */

export interface Opening {
  eco: string; // ex. "C50"
  name: string; // ex. "Italian Game"
}

/** Une ligne du tableau commun ; null si la source ne fournit pas la valeur. */
export interface Move {
  uci: string;
  san: string;
  sources: string[]; // "lichess", "stockfish" ou les deux
  games: number | null;
  white_pct: number | null;
  draws_pct: number | null;
  black_pct: number | null;
  opening: Opening | null;
  score_cp: number | null;
  mate: number | null;
  pv: string[] | null;
  lichess_rank: number | null;
  stockfish_rank: number | null;
}

/** Une fiche d'ouverture trouvée par le RAG. */
export interface OpeningDocument {
  name: string;
  eco: string;
  moves: string;
  source_url: string;
  score: number;
}

export interface Video {
  video_id: string;
  title: string;
  channel: string;
  url: string;
  embed_url: string;
  kind: 'opening' | 'general';
}

export interface AgentResponse {
  fen: string;
  opening: Opening | null; // null = aucune ouverture identifiée
  moves: Move[];
  documents: OpeningDocument[];
  videos: Video[];
  answer: string | null; // null = LLM indisponible
  unavailable: string[]; // services en panne, ex. ["llm"]
}

/** État d'un service, renvoyé par la route /api/v1/status. */
export type ServiceState = 'up' | 'down' | 'unknown';

export interface ServicesStatus {
  services: { name: string; state: ServiceState }[];
}
