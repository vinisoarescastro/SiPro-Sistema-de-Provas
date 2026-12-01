// Converte o HTML do relatório (renderizado pelo GitHub) em PDF A4.
// Uso: node pdf.mjs <corpo.html> <pasta-docs> <saida.pdf>
import { chromium } from '@playwright/test';
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';

const [corpo, docsDir, saida] = process.argv.slice(2);
const base = pathToFileURL(docsDir.endsWith('/') ? docsDir : docsDir + '/').href;
const html = `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><base href="${base}">
<style>
  body { font-family: Arial, Helvetica, sans-serif; font-size: 12pt; line-height: 1.45; color: #000; }
  h1 { font-size: 20pt; font-weight: bold; text-align: center; margin: 0 0 16pt; }
  h2 { font-size: 15pt; font-weight: bold; margin: 20pt 0 8pt; break-after: avoid; }
  h3 { font-size: 13pt; font-weight: bold; margin: 14pt 0 6pt; break-after: avoid; }
  p { text-align: left; margin: 0 0 9pt; }
  ol, ul { margin: 0 0 9pt; padding-left: 22pt; }
  li { margin-bottom: 4pt; text-align: left; }
  img { max-width: 100%; max-height: 105mm; display: block; margin: 10pt auto; break-inside: avoid; }
  img[src*="03-fluxo"] { max-height: 215mm; }
  table { border-collapse: collapse; width: 100%; margin: 8pt 0 12pt; font-size: 10.5pt; break-inside: avoid; }
  th, td { border: 1px solid #000; padding: 3pt 6pt; text-align: left; vertical-align: top; }
  th { font-weight: bold; background: #efefef; }
  code { font-family: "Courier New", monospace; font-size: 10.5pt; }
  a { color: #000; text-decoration: none; }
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
  footerTemplate: '<div style="font-family:Arial,sans-serif;font-size:9pt;width:100%;text-align:center;color:#000"><span class="pageNumber"></span></div>',
  margin: { top: '20mm', bottom: '20mm', left: '20mm', right: '20mm' },
});
await navegador.close();
