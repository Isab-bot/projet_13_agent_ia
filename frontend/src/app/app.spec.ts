/** Tests de la page entière : ce que voit l'utilisateur, avec une fausse API. */

import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { AgentResponse } from './agent/agent.models';
import { START_FEN } from './agent/agent.service';
import { App } from './app';
import { appConfig } from './app.config';

const AGENT_URL = `http://localhost:8000/api/v1/agent/${encodeURIComponent(START_FEN)}`;

/** Réponse complète de l'agent ; chaque test ne change que ce qui l'intéresse. */
function agentResponse(changes: Partial<AgentResponse> = {}): AgentResponse {
  return {
    fen: START_FEN,
    opening: { eco: 'C50', name: 'Italian Game' },
    moves: [
      {
        uci: 'e2e4',
        san: 'e4',
        sources: ['lichess', 'stockfish'],
        games: 1368125,
        white_pct: 33,
        draws_pct: 43,
        black_pct: 24,
        opening: null,
        score_cp: 35,
        mate: null,
        pv: null,
        lichess_rank: 1,
        stockfish_rank: 1,
      },
    ],
    documents: [],
    videos: [],
    answer: 'Texte du LLM',
    unavailable: [],
    ...changes,
  };
}

describe('Page', () => {
  let fixture: ComponentFixture<App>;
  let page: HTMLElement;
  let api: HttpTestingController;

  beforeEach(async () => {
    // jsdom (faux navigateur des tests) ne connaît pas matchMedia
    window.matchMedia = () => ({ matches: true }) as MediaQueryList;

    TestBed.configureTestingModule({
      providers: [...appConfig.providers, provideHttpClientTesting()],
    });
    fixture = TestBed.createComponent(App);
    page = fixture.nativeElement;
    api = TestBed.inject(HttpTestingController);
    await fixture.whenStable();
  });

  /** Clique sur le bouton « Analyser » et renvoie la requête reçue par la fausse API. */
  async function clickAnalyze() {
    analyzeButton().click();
    await fixture.whenStable();
    return api.expectOne(AGENT_URL);
  }

  function analyzeButton(): HTMLButtonElement {
    return page.querySelector('app-board button.primary')!;
  }

  it("affiche l'échiquier sans appeler l'agent", () => {
    expect(page.querySelector('ngx-chess-board')).not.toBeNull();
    api.expectNone(AGENT_URL);
  });

  it('bloque le bouton et prévient pendant le chargement', async () => {
    await clickAnalyze();
    expect(analyzeButton().disabled).toBe(true);
    expect(page.textContent).toContain('Analyse en cours');
  });

  it('affiche les nombres de Lichess et de Stockfish', async () => {
    (await clickAnalyze()).flush(agentResponse());
    await fixture.whenStable();

    const table = page.querySelector('app-moves-table')!.textContent!.replace(/\s/g, '');
    expect(table).toContain('1368125');
    expect(table).toContain('+0,35');
    expect(page.textContent).toContain('Position théorique');
    expect(analyzeButton().disabled).toBe(false);
  });

  it('garde les coups quand le LLM est en panne', async () => {
    (await clickAnalyze()).flush(agentResponse({ answer: null, unavailable: ['llm'] }));
    await fixture.whenStable();

    expect(page.textContent).toContain('Explication indisponible');
    expect(page.querySelectorAll('app-moves-table tbody tr').length).toBe(1);
  });

  it('ne dit pas « hors théorie » quand Lichess est en panne', async () => {
    (await clickAnalyze()).flush(agentResponse({ moves: [], unavailable: ['lichess'] }));
    await fixture.whenStable();
    expect(page.textContent).toContain('Théorie inconnue');
  });

  it('explique un refus de la position (422)', async () => {
    (await clickAnalyze()).flush(null, { status: 422, statusText: 'Unprocessable Content' });
    await fixture.whenStable();
    expect(page.querySelector('[role=alert]')?.textContent).toContain("n'est pas valide");
  });

  it('refuse une FEN illisible et garde la position', async () => {
    page.querySelector<HTMLInputElement>('#fen')!.value = 'bonjour';
    page.querySelector<HTMLButtonElement>('.fen button')!.click();
    await fixture.whenStable();

    expect(page.textContent).toContain('FEN illisible');
    await clickAnalyze(); // la requête part toujours avec START_FEN
  });

  it('efface les résultats quand on commence une nouvelle partie', async () => {
    (await clickAnalyze()).flush(agentResponse());
    await fixture.whenStable();
    page.querySelector<HTMLButtonElement>('.actions button:last-child')!.click();
    await fixture.whenStable();

    expect(page.querySelector('app-moves-table')).toBeNull();
    expect(page.querySelector<HTMLInputElement>('#fen')!.value).toBe(START_FEN);
  });

  it('montre en rouge un service en panne', async () => {
    api
      .expectOne('http://localhost:8000/api/v1/status')
      .flush({ services: [{ name: 'mongodb', state: 'down' }] });
    await fixture.whenStable();
    expect(page.querySelector('app-status-bar .down')?.textContent).toContain('MongoDB');
  });
});
