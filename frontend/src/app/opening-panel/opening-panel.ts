/**
 * Composant OpeningPanel : la zone « Ouverture » de la page.
 *
 * Affiche le nom de l'ouverture, à qui de jouer, et si la position est théorique.
 */

import { Component, computed, input } from '@angular/core';
import { AgentResponse } from '../agent/agent.models';

@Component({
  selector: 'app-opening-panel',
  templateUrl: './opening-panel.html',
  styleUrl: './opening-panel.css',
})
export class OpeningPanel {
  /** Donnée qui entre dans le composant : la réponse de l'agent. */
  readonly response = input.required<AgentResponse>();

  /** Le deuxième bloc de la FEN indique le trait : w (white) ou b (black). */
  protected readonly turn = computed(() =>
    this.response().fen.split(' ')[1] === 'b' ? 'Aux noirs de jouer' : 'Aux blancs de jouer',
  );

  /**
   * Position théorique = Lichess connaît au moins un coup joué par des maîtres.
   * Si Lichess est en panne, on ne peut pas le savoir.
   */
  protected readonly theory = computed(() => {
    const { moves, unavailable } = this.response();
    if (unavailable.includes('lichess')) {
      return { label: 'Théorie inconnue : Lichess ne répond pas', status: 'unknown' };
    }
    return moves.some((move) => move.sources.includes('lichess'))
      ? { label: 'Position théorique', status: 'yes' }
      : { label: 'Hors théorie', status: 'no' };
  });
}
