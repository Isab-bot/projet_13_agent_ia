/**
 * Composant StatusBar : le bandeau d'état des services, en haut de la page.
 *
 * Couleur et symbole : ✓ vert = répond, ✕ rouge = en panne, ? gris = non testé.
 */

import { Component, computed, inject } from '@angular/core';
import { ServiceState } from '../agent/agent.models';
import { AgentService } from '../agent/agent.service';

/** Services affichés, dans l'ordre du bandeau. */
const SERVICES = [
  { name: 'lichess', label: 'Lichess' },
  { name: 'stockfish', label: 'Stockfish' },
  { name: 'rag', label: 'Milvus' },
  { name: 'llm', label: 'Ollama' },
  { name: 'youtube', label: 'YouTube' },
  { name: 'mongodb', label: 'MongoDB' },
];

const DISPLAY = {
  up: { symbol: '✓', text: 'répond' },
  down: { symbol: '✕', text: 'en panne' },
  unknown: { symbol: '?', text: 'non testé' },
};

@Component({
  selector: 'app-status-bar',
  templateUrl: './status-bar.html',
  styleUrl: './status-bar.css',
})
export class StatusBar {
  protected readonly agent = inject(AgentService);

  protected readonly items = computed(() => {
    const api: ServiceState = this.agent.apiDown()
      ? 'down'
      : this.agent.status()
        ? 'up'
        : 'unknown';
    return [
      { label: 'API', state: api },
      ...SERVICES.map(({ name, label }) => ({ label, state: this.stateOf(name) })),
    ].map((item) => ({ ...item, ...DISPLAY[item.state] }));
  });

  constructor() {
    this.agent.refreshStatus(); // à l'ouverture de la page
  }

  private stateOf(name: string): ServiceState {
    const state =
      this.agent.status()?.services.find((service) => service.name === name)?.state ?? 'unknown';

    // YouTube n'est pas testé par la route (quota) : on regarde la dernière analyse
    const response = this.agent.response();
    if (name === 'youtube' && state === 'unknown' && response !== null && !this.agent.apiDown()) {
      return response.unavailable.includes('youtube') ? 'down' : 'up';
    }
    return state;
  }
}
