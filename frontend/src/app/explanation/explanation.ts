/**
 * Composant Explanation : la zone « Explication » de la page.
 *
 * Affiche le texte du LLM au fur et à mesure, puis les fiches du RAG qui l'ont nourri.
 * Le texte est déjà reçu en entier : l'affichage progressif est un effet visuel
 * (décision du 28/12), pas un streaming du LLM.
 */

import { Component, computed, effect, input, signal } from '@angular/core';
import { AgentResponse } from '../agent/agent.models';

/** Délai entre deux mots affichés, en millisecondes. */
const WORD_DELAY_MS = 30;

@Component({
  selector: 'app-explanation',
  templateUrl: './explanation.html',
  styleUrl: './explanation.css',
})
export class Explanation {
  /** Donnée qui entre dans le composant : la réponse de l'agent. */
  readonly response = input.required<AgentResponse>();

  /** Mots du texte, chacun suivi de ses espaces ; vide si le LLM est en panne. */
  private readonly words = computed(
    () => withoutMarkdown(this.response().answer ?? '').match(/\S+\s*/g) ?? [],
  );

  /** Nombre de mots déjà affichés par l'effet visuel. */
  private readonly shown = signal(0);

  /** true si l'utilisateur a demandé tout le texte d'un coup. */
  private readonly skipped = signal(false);

  protected readonly writing = computed(
    () => !this.skipped() && this.shown() < this.words().length,
  );
  protected readonly text = computed(() =>
    (this.writing() ? this.words().slice(0, this.shown()) : this.words()).join(''),
  );

  /** Pourquoi il n'y a pas de fiche à montrer. */
  protected readonly noDocumentReason = computed(() => {
    const { opening, unavailable } = this.response();
    if (unavailable.includes('rag')) {
      return 'Fiches indisponibles : la base documentaire ne répond pas.';
    }
    return opening === null
      ? "Aucune fiche : elles se cherchent avec le nom de l'ouverture, qui n'est pas identifiée."
      : 'Aucune fiche trouvée pour cette ouverture.';
  });

  constructor() {
    // À chaque nouvelle réponse, on repart de zéro et on ajoute un mot à la fois
    effect((onCleanup) => {
      const total = this.words().length;
      this.skipped.set(false);
      if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
        this.shown.set(total); // animations désactivées dans Windows : tout d'un coup
        return;
      }
      this.shown.set(0);
      let count = 0;
      const timer = setInterval(() => {
        count += 1;
        this.shown.set(count);
        if (count >= total) clearInterval(timer);
      }, WORD_DELAY_MS);
      onCleanup(() => clearInterval(timer));
    });
  }

  /** Bouton « Tout afficher » : saute l'effet visuel. */
  protected showAll(): void {
    this.skipped.set(true);
  }
}

/** Retire les signes de mise en forme Markdown que le LLM ajoute parfois (**gras**, # titre). */
function withoutMarkdown(text: string): string {
  return text.replaceAll('**', '').replace(/^#+\s*/gm, '');
}
