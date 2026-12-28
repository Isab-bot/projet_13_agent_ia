/**
 * Composant Waiting : l'attente pendant l'analyse.
 *
 * Affiche un sablier, une barre animée et le temps écoulé. La barre ne montre pas
 * un pourcentage : l'API ne dit pas où elle en est.
 */

import { Component, DestroyRef, inject, signal } from '@angular/core';

@Component({
  selector: 'app-waiting',
  templateUrl: './waiting.html',
  styleUrl: './waiting.css',
})
export class Waiting {
  /** Secondes écoulées depuis le clic sur « Analyser ». */
  protected readonly seconds = signal(0);

  constructor() {
    // Le composant n'existe que pendant l'attente : le compteur démarre avec lui
    const start = Date.now();
    const timer = setInterval(
      () => this.seconds.set(Math.floor((Date.now() - start) / 1000)),
      1000,
    );
    inject(DestroyRef).onDestroy(() => clearInterval(timer)); // et s'arrête avec lui
  }
}
