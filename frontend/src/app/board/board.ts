/**
 * Composant Board : la zone « Échiquier » de la page.
 *
 * Garde l'échiquier (ngx-chess-board) et le champ FEN synchronisés :
 * un coup joué met à jour la FEN, une FEN saisie déplace les pièces.
 */

import { Component, signal } from '@angular/core';
import { MoveChange, NgxChessBoardModule, NgxChessBoardView } from 'ngx-chess-board';

/** Position de départ d'une partie d'échecs. */
const START_FEN = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

@Component({
  selector: 'app-board', // nom de la balise : <app-board />
  imports: [NgxChessBoardModule], // ce que board.html a le droit d'utiliser
  templateUrl: './board.html',
  styleUrl: './board.css',
})
export class Board {
  /** FEN de la position affichée ; la page se met à jour quand elle change. */
  protected readonly fen = signal(START_FEN);

  /** Message affiché sous le champ FEN ; null = pas d'erreur. */
  protected readonly fenError = signal<string | null>(null);

  /** Échiquier -> champ FEN : appelée après chaque coup autorisé. */
  protected onMove(event: MoveChange): void {
    this.fen.set(event.fen);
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