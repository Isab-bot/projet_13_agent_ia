/**
 * Composant App : la page entière.
 *
 * Place les autres composants et affiche l'état de l'analyse.
 */

import { JsonPipe } from '@angular/common';
import { Component, inject } from '@angular/core';
import { AgentService } from './agent/agent.service';
import { Board } from './board/board';
import { MovesTable } from './moves-table/moves-table';
import { OpeningPanel } from './opening-panel/opening-panel';

@Component({
  selector: 'app-root', // balise présente dans src/index.html
  imports: [Board, JsonPipe, MovesTable, OpeningPanel], // ce que app.html a le droit d'utiliser
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  protected readonly agent = inject(AgentService);
}
