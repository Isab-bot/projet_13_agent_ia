/**
 * Composant MovesTable : la zone « Coups recommandés » de la page.
 *
 * Affiche les données de Lichess et de Stockfish telles que l'API les renvoie,
 * sans passer par le LLM (bilan de mentorat du 21/12).
 */

import { DecimalPipe } from '@angular/common';
import { Component, input } from '@angular/core';
import { Move } from '../agent/agent.models';

@Component({
  selector: 'app-moves-table',
  imports: [DecimalPipe], // met en forme les nombres : 627286 -> 627 286
  templateUrl: './moves-table.html',
  styleUrl: './moves-table.css',
})
export class MovesTable {
  /** Donnée qui entre dans le composant : les coups renvoyés par l'agent. */
  readonly moves = input.required<Move[]>();

  /** Évaluation de Stockfish, en pions : 35 centipawns -> +0,35. */
  protected evaluation(move: Move): string {
    if (move.mate !== null) {
      return `Mat en ${Math.abs(move.mate)} pour les ${move.mate > 0 ? 'blancs' : 'noirs'}`;
    }
    if (move.score_cp === null) {
      return '–'; // coup proposé par Lichess seulement
    }
    const pawns = (move.score_cp / 100).toFixed(2).replace('.', ',');
    return move.score_cp > 0 ? `+${pawns}` : pawns.replace('-', '−');
  }
}
