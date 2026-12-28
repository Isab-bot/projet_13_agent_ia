/**
 * Composant Board : la zone « Échiquier » de la page.
 *
 * Garde l'échiquier (ngx-chess-board) et le champ FEN synchronisés :
 * un coup joué met à jour la FEN, une FEN saisie déplace les pièces.
 * Le bouton « Analyser » demande au service d'appeler l'agent.
 */

import { Component, inject, signal } from '@angular/core';
import { MoveChange, NgxChessBoardModule, NgxChessBoardView } from 'ngx-chess-board';
import { AgentService } from '../agent/agent.service';

@Component({
  selector: 'app-board', // nom de la balise : <app-board />
  imports: [NgxChessBoardModule], // ce que board.html a le droit d'utiliser
  templateUrl: './board.html',
  styleUrl: './board.css',
})
export class Board {
  protected readonly agent = inject(AgentService);

  /** FEN de la position affichée : gardée par le service, qui l'envoie à l'API. */
  protected readonly fen = this.agent.fen;

  /** Message affiché sous le champ FEN ; null = pas d'erreur. */
  protected readonly fenError = signal<string | null>(null);

  /** Échiquier -> champ FEN : appelée après chaque coup autorisé. */
  protected onMove(event: MoveChange): void {
    this.fen.set(event.fen);
    this.fenError.set(null);
  }

  /** Appelée par le bouton « Nouvelle partie ». */
  protected newGame(chessboard: NgxChessBoardView): void {
    chessboard.reset(); // replace les pièces
    this.agent.reset(); // remet la FEN de départ et efface les résultats
    this.fenError.set(null);
  }

  /**
   * Champ FEN -> échiquier : appelée par le bouton « Afficher ».
   *
   * Si la FEN est illisible, ngx-chess-board remet la position de départ sans prévenir :
   * on compare donc la position obtenue à la position demandée.
   */
  protected loadFen(text: string, chessboard: NgxChessBoardView): void {
    const fen = text.trim(); // retire les espaces copiés par erreur
    chessboard.setFEN(fen);

    if (piecePlacement(chessboard.getFEN()) !== piecePlacement(fen)) {
      chessboard.setFEN(this.fen()); // remet la position précédente
      this.fenError.set('FEN illisible : la position précédente est conservée.');
      return;
    }

    this.fen.set(fen);
    this.fenError.set(null);
  }
}

/** Premier bloc de la FEN : la place des pièces, sans le trait ni les compteurs. */
function piecePlacement(fen: string): string {
  return fen.split(' ')[0];
}
