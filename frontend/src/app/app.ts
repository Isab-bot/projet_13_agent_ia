/**
 * Composant App : la page entière.
 *
 * Place les autres composants et affiche l'état de l'analyse.
 */

import { Component, inject } from '@angular/core';
import { AgentService } from './agent/agent.service';
import { Board } from './board/board';
import { Explanation } from './explanation/explanation';
import { MovesTable } from './moves-table/moves-table';
import { OpeningPanel } from './opening-panel/opening-panel';
import { Videos } from './videos/videos';

@Component({
  selector: 'app-root', // balise présente dans src/index.html
  imports: [Board, Explanation, MovesTable, OpeningPanel, Videos], // ce que app.html a le droit d'utiliser
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  protected readonly agent = inject(AgentService);
}
