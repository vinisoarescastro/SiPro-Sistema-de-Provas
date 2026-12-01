import { expect, test as base, type Page, type Route } from '@playwright/test';

export const CPF = '12345678900';
export const SENHA = '12345678';

export interface QuestaoApi {
  id: string;
  enunciado: string;
  tipo: string;
  alternativas: { texto: string }[];
  gabarito: number | boolean;
  disciplina: string;
  nivel: string;
}

const CORS = {
  'access-control-allow-origin': '*',
  'access-control-allow-methods': 'GET,POST,PUT,DELETE,OPTIONS',
  'access-control-allow-headers': '*',
};

// PDF mínimo válido (uma página em branco)
export const PDF_FALSO = Buffer.from(
  '%PDF-1.1\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n' +
    '2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n' +
    '3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\n' +
    'trailer<</Root 1 0 R>>\n%%EOF',
);

export interface ApiFalsa {
  questoes: QuestaoApi[];
  /** corpos recebidos em POST /gerar-prova */
  provasGeradas: unknown[];
  /** corpos recebidos em POST /processar */
  correcoes: unknown[];
}

/** API em memória no lugar do Flask: nada toca no questoes.json real. */
export async function instalarApiFalsa(page: Page): Promise<ApiFalsa> {
  const estado: ApiFalsa = { questoes: [], provasGeradas: [], correcoes: [] };
  let contador = 0;

  const json = (route: Route, corpo: unknown, status = 200) =>
    route.fulfill({ status, contentType: 'application/json', headers: CORS, body: JSON.stringify(corpo) });

  await page.route(/127\.0\.0\.1:5001\//, async route => {
    const req = route.request();
    const url = new URL(req.url());
    if (req.method() === 'OPTIONS') return route.fulfill({ status: 204, headers: CORS });

    if (url.pathname === '/questoes' && req.method() === 'GET') {
      const disciplina = url.searchParams.get('disciplina')?.toLowerCase();
      const tipo = url.searchParams.get('tipo');
      return json(
        route,
        estado.questoes.filter(
          q => (!disciplina || q.disciplina.toLowerCase() === disciplina) && (!tipo || q.tipo === tipo),
        ),
      );
    }
    if (url.pathname === '/questoes' && req.method() === 'POST') {
      const corpo = req.postDataJSON();
      const nova: QuestaoApi = { id: `q-${++contador}`, ...corpo };
      estado.questoes.push(nova);
      return json(route, nova, 201);
    }
    if (url.pathname.startsWith('/questoes/') && req.method() === 'DELETE') {
      const id = url.pathname.split('/').pop();
      estado.questoes = estado.questoes.filter(q => q.id !== id);
      return json(route, { mensagem: 'Questão excluída com sucesso.' });
    }
    if (url.pathname === '/gerar-prova' && req.method() === 'POST') {
      estado.provasGeradas.push(req.postDataJSON());
      return route.fulfill({
        status: 200,
        headers: { ...CORS, 'content-disposition': 'attachment; filename=prova.pdf' },
        contentType: 'application/pdf',
        body: PDF_FALSO,
      });
    }
    return json(route, { erro: 'rota não simulada' }, 404);
  });

  await page.route(/127\.0\.0\.1:5000\//, async route => {
    const req = route.request();
    if (req.method() === 'OPTIONS') return route.fulfill({ status: 204, headers: CORS });
    estado.correcoes.push(req.postDataJSON());
    return json(route, { respostas_lidas: [], acertos: 4, erros: 1, pontuacao: 24 });
  });

  return estado;
}

export async function fazerLogin(page: Page, cpf = CPF, senha = SENHA) {
  await page.goto('/');
  await page.getByLabel(/CPF ou E-mail/i).fill(cpf);
  await page.getByLabel(/senha/i).fill(senha);
  await page.getByRole('button', { name: /entrar/i }).click();
}

export const test = base.extend<{ api: ApiFalsa }>({
  api: async ({ page }, use) => {
    await use(await instalarApiFalsa(page));
  },
});

export { expect };
