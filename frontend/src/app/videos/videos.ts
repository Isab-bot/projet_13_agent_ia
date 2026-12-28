/**
 * Composant Videos : la zone « Vidéos » de la page.
 *
 * Affiche les vidéos YouTube dans des lecteurs intégrés, avec leur lien.
 */

import { Component, computed, inject, input } from '@angular/core';
import { DomSanitizer } from '@angular/platform-browser';
import { AgentResponse } from '../agent/agent.models';

/** Seule adresse acceptée dans un lecteur intégré. */
const YOUTUBE_EMBED = 'https://www.youtube.com/embed/';

@Component({
  selector: 'app-videos',
  templateUrl: './videos.html',
  styleUrl: './videos.css',
})
export class Videos {
  private readonly sanitizer = inject(DomSanitizer);

  /** Donnée qui entre dans le composant : la réponse de l'agent. */
  readonly response = input.required<AgentResponse>();

  /**
   * Angular bloque par sécurité toute adresse placée dans une <iframe>.
   * On ne l'autorise que pour les adresses du lecteur YouTube.
   */
  protected readonly videos = computed(() =>
    this.response()
      .videos.filter((video) => video.embed_url.startsWith(YOUTUBE_EMBED))
      .map((video) => ({
        ...video,
        player: this.sanitizer.bypassSecurityTrustResourceUrl(video.embed_url),
      })),
  );
}
