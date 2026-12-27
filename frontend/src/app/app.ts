/**
 * Composant App : la page entière.
 *
 * Contient les autres composants et affiche l'état de l'analyse.
 */

import { JsonPipe } from '@angular/common';
import { Component, inject } from '@angular/core';
import { AgentService } from './agent/agent.service';
import { Board } from './board/board';

@Component({
  selector: 'app-root', // balise présente dans src/index.html
  imports: [Board, JsonPipe], // ce que app.html a le droit d'utiliser
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  protected readonly agent = inject(AgentService);
}
