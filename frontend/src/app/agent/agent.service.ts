/**
 * Service AgentService : le seul fichier de l'interface qui appelle l'API.
 *
 * Il garde la position et la réponse de l'agent dans des signaux :
 * les composants les lisent, et l'affichage suit leurs changements.
 */

import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { computed, inject, Injectable, signal } from '@angular/core';
import { AgentResponse, ServicesStatus } from './agent.models';

const API_URL = 'http://localhost:8000/api/v1';

/** Position de départ d'une partie d'échecs. */
export const START_FEN = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

@Injectable({ providedIn: 'root' }) // un seul exemplaire, partagé par tous les composants
export class AgentService {
  private readonly http = inject(HttpClient);

  /** Position affichée sur l'échiquier. */
  readonly fen = signal(START_FEN);

  /** Dernière réponse de l'agent ; null = pas encore d'analyse. */
  readonly response = signal<AgentResponse | null>(null);

  /** true entre l'envoi de la requête et la réponse. */
  readonly loading = signal(false);

  /** Message d'erreur ; null = pas d'erreur. */
  readonly error = signal<string | null>(null);

  /** État des services ; null = pas encore reçu, ou API injoignable. */
  readonly status = signal<ServicesStatus | null>(null);

  /** true si l'API n'a pas répondu à la demande d'état. */
  readonly apiDown = signal(false);

  /** true si les pièces ont bougé depuis l'analyse affichée. */
  readonly outdated = computed(() => {
    const response = this.response();
    return response !== null && response.fen !== this.fen();
  });

  /** Demande à l'agent d'analyser la position affichée. */
  analyze(): void {
    this.loading.set(true);
    this.error.set(null);

    const url = `${API_URL}/agent/${encodeURIComponent(this.fen())}`;
    this.http.get<AgentResponse>(url).subscribe({
      next: (response) => {
        this.response.set(response);
        this.loading.set(false);
        this.refreshStatus();
      },
      error: (error: HttpErrorResponse) => {
        this.response.set(null); // ne pas laisser l'ancienne analyse sous l'erreur
        this.error.set(errorMessage(error));
        this.loading.set(false);
        this.refreshStatus();
      },
    });
  }

  /** Nouvelle partie : position de départ, sans résultat ni erreur. */
  reset(): void {
    this.fen.set(START_FEN);
    this.response.set(null);
    this.error.set(null);
  }

  /** Demande l'état des services : à l'ouverture de la page, puis après chaque analyse. */
  refreshStatus(): void {
    this.http.get<ServicesStatus>(`${API_URL}/status`).subscribe({
      next: (status) => {
        this.status.set(status);
        this.apiDown.set(false);
      },
      error: () => {
        this.status.set(null);
        this.apiDown.set(true);
      },
    });
  }
}

/** Traduit un code HTTP en message pour l'utilisateur. */
function errorMessage(error: HttpErrorResponse): string {
  if (error.status === 0) {
    return "L'API ne répond pas. Vérifiez qu'elle est démarrée.";
  }
  if (error.status === 422) {
    return "Cette position n'est pas valide aux échecs : elle ne peut pas être analysée.";
  }
  return `L'analyse a échoué (erreur ${error.status}).`;
}
