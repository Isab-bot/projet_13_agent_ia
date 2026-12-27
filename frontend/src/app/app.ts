/**
 * Composant App : la page entière.
 *
 * Contient les autres composants (pour l'instant : l'échiquier).
 */

import { Component } from '@angular/core';
import { Board } from './board/board';

@Component({
  selector: 'app-root', // balise présente dans src/index.html
  imports: [Board], // ce que app.html a le droit d'utiliser
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {}