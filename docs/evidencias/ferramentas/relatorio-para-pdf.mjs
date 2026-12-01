// Converte o HTML do relatório (renderizado pelo GitHub) em PDF A4.
// Uso: node pdf.mjs <corpo.html> <pasta-docs> <saida.pdf>
import { chromium } from '@playwright/test';
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';

const [corpo, docsDir, saida] = process.argv.slice(2);
const base = pathToFileURL(docsDir.endsWith('/') ? docsDir : docsDir + '/').href;
const html = `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><base href="${base}">
<style>
  body { font-family: "Times New Roman", Georgia, serif; font-size: 11.5pt; line-height: 1.5; color: #111; }
  h1 { font-size: 20pt; text-align: center; margin: 0 0 14pt; }
  h2 { font-size: 13.5pt; margin: 18pt 0 6pt; border-bottom: 1px solid #999; padding-bottom: 2pt; break-after: avoid; }
  p { text-align: justify; margin: 0 0 8pt; }
  img { max-width: 100%; max-height: 105mm; display: block; margin: 8pt auto; border: 1px solid #ccc; break-inside: avoid; }
  img[src*="03-fluxo"] { max-height: 215mm; }
  table { border-collapse: collapse; width: 100%; margin: 8pt 0 10pt; font-size: 10pt; break-inside: avoid; }
  th, td { border: 1px solid #888; padding: 3pt 6pt; text-align: left; }
  th { background: #eee; }
  code { font-family: Consolas, monospace; font-size: 9.5pt; }
  a { color: #0645ad; text-decoration: none; }
  ol { margin: 0 0 8pt; }
  li { margin-bottom: 3pt; text-align: justify; }
  .anchor, .octicon { display: none; }
</style></head><body>${fs.readFileSync(corpo, 'utf8')}</body></html>`;

const navegador = await chromium.launch();
const pagina = await navegador.newPage();
// Abre a partir de um arquivo: só assim o navegador pode ler as imagens locais (file://)
const arquivoHtml = saida.replace(/\.pdf$/, '.html');
fs.writeFileSync(arquivoHtml, html);
await pagina.goto(pathToFileURL(arquivoHtml).href, { waitUntil: 'load' });
const quebradas = await pagina.evaluate(() =>
  [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.getAttribute('src')));
if (quebradas.length) { console.error('Imagens que não carregaram:', quebradas); process.exit(1); }
console.log('imagens carregadas:', await pagina.evaluate(() => document.images.length));
await pagina.pdf({
  path: saida,
  format: 'A4',
  printBackground: true,
  displayHeaderFooter: true,
  headerTemplate: '<span></span>',
  footerTemplate: '<div style="font-size:8pt;width:100%;text-align:center;color:#666"><span class="pageNumber"></span></div>',
  margin: { top: '20mm', bottom: '20mm', left: '20mm', right: '20mm' },
});
await navegador.close();
