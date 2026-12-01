// Tira prints das páginas públicas do GitHub e do SonarCloud usadas como evidência.
// Uso: node evidencias.mjs <pasta-de-saida>
import { chromium } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';

const OUT = process.argv[2];
const GH = 'https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas';
const SQ = 'https://sonarcloud.io';
const K = 'vinisoarescastro_SiPro-Sistema-de-Provas';

// [arquivo, url, opções]  full: página inteira; h: altura da janela; espera: texto a aguardar
const alvos = [
  ['etapa1/01-repositorio.png', GH, {}],
  ['etapa1/02-tags.png', `${GH}/tags`, {}],
  ['etapa2/01-documento-leitura-de-codigo.png', `${GH}/blob/main/docs/etapa2-leitura-de-codigo.md`, { h: 1400 }],
  ['etapa2/02-pr-4.png', `${GH}/pull/4`, { h: 1100 }],
  ['etapa4/01-pipeline-main-completo.png', `${GH}/actions/runs/46713163399`, { h: 1000 }],
  ['etapa4/02-pipeline-primeira-publicacao.png', `${GH}/actions/runs/46703726373`, { h: 1000 }],
  ['etapa4/03-pr-5.png', `${GH}/pull/5`, { h: 1300 }],
  ['etapa4/04-workflow-ci.png', `${GH}/blob/main/.github/workflows/ci.yml`, { h: 1400 }],
  ['etapa5/00-lista-de-prs.png', `${GH}/pulls?q=is%3Apr+is%3Amerged`, { h: 1300 }],
  ['etapa5/01-pr-7-extract-function.png', `${GH}/pull/7`, { h: 1300 }],
  ['etapa5/02-pr-8-substitute-algorithm.png', `${GH}/pull/8`, { h: 1300 }],
  ['etapa5/03-pr-9-precheck.png', `${GH}/pull/9`, { h: 1400 }],
  ['etapa5/04-pr-10-remove-dead-code.png', `${GH}/pull/10`, { h: 1300 }],
  ['etapa5/05-pr-11-elementos-semanticos.png', `${GH}/pull/11`, { h: 1300 }],
  ['etapa5/06-pr-13-configuracao.png', `${GH}/pull/13`, { h: 1300 }],
  ['etapa6/01-execucoes-em-prs.png', `${GH}/actions?query=event%3Apull_request`, { h: 1300 }],
  ['etapa6/02-pr-3-falha-inicial.png', `${GH}/actions/runs/46610764656`, { h: 1000 }],
  ['etapa6/03-pr-3-corrigido.png', `${GH}/actions/runs/46684787510`, { h: 1000 }],
  ['etapa6/04-pr-5-subida-falhando.png', `${GH}/actions/runs/46690594218`, { h: 1000 }],
  ['etapa6/05-pr-5-subida-corrigida.png', `${GH}/actions/runs/46703296646`, { h: 1000 }],
  ['etapa6/06-pr-7.png', `${GH}/actions/runs/46704901557`, { h: 1000 }],
  ['etapa6/07-pr-8.png', `${GH}/actions/runs/46705082760`, { h: 1000 }],
  ['etapa6/08-pr-9.png', `${GH}/actions/runs/46705740222`, { h: 1000 }],
  ['etapa6/09-pr-10.png', `${GH}/actions/runs/46705843720`, { h: 1000 }],
  ['etapa6/10-pr-11.png', `${GH}/actions/runs/46707017312`, { h: 1000 }],
  ['etapa6/11-pr-13.png', `${GH}/actions/runs/46710800237`, { h: 1000 }],
  ['etapa7/01-sonar-resumo-depois.png', `${SQ}/summary/overall?id=${K}&branch=main`, { h: 1100, espera: 8000 }],
  ['etapa7/02-sonar-visao-geral-depois.png', `${SQ}/project/overview?id=${K}`, { h: 1300, espera: 8000 }],
  ['etapa7/03-sonar-problemas-abertos.png', `${SQ}/project/issues?id=${K}&issueStatuses=OPEN%2CCONFIRMED`, { h: 1000, espera: 8000 }],
  ['etapa8/01-tags.png', `${GH}/tags`, {}],
  ['etapa8/02-pipeline-da-tag-v2.png', `${GH}/actions/runs/46718995807`, { h: 1000 }],
];

const so = process.argv[3]; // opcional: só os arquivos que contêm este texto
const navegador = await chromium.launch();
const ctx = await navegador.newContext({ locale: 'pt-BR', viewport: { width: 1440, height: 1000 } });
for (const [arquivo, url, op] of alvos) {
  if (so && !arquivo.includes(so)) continue;
  const destino = path.join(OUT, arquivo);
  fs.mkdirSync(path.dirname(destino), { recursive: true });
  const pagina = await ctx.newPage();
  await pagina.setViewportSize({ width: 1440, height: op.h ?? 1000 });
  try {
    await pagina.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
  } catch { /* páginas com polling nunca ficam ociosas */ }
  await pagina.waitForTimeout(op.espera ?? 2500);
  // remove o banner de cookies do SonarCloud, que cobre a parte de baixo da tela
  await pagina.evaluate(() => {
    for (const el of document.querySelectorAll('body *')) {
      if (/Cookie Policy/.test(el.textContent ?? '') && getComputedStyle(el).position === 'fixed') el.remove();
    }
  }).catch(() => {});
  // fecha banners de cookies, se houver
  for (const t of ['Accept', 'Aceitar', 'Accept all', 'Aceitar todos']) {
    const b = pagina.getByRole('button', { name: t, exact: true });
    if (await b.count()) { await b.first().click().catch(() => {}); }
  }
  await pagina.screenshot({ path: destino, fullPage: !!op.full });
  console.log('ok', arquivo);
  await pagina.close();
}
await navegador.close();
