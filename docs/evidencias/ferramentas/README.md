# Ferramentas usadas para gerar as evidências

Rode os scripts `.mjs` a partir da pasta `sipro-app/`, porque eles usam o Playwright instalado ali.

| Script | O que faz | Uso |
|---|---|---|
| `capturar-prints.mjs` | Abre as páginas públicas do GitHub e do SonarCloud num navegador sem interface e salva os prints | `node ../docs/evidencias/ferramentas/capturar-prints.mjs ../docs/evidencias [filtro]` |
| `gerar-graficos.py` | Gera os gráficos SVG a partir dos números coletados da API do SonarCloud e dos logs do pipeline | `python docs/evidencias/ferramentas/gerar-graficos.py` |
| `svg-para-png.mjs` | Converte os SVG em PNG (para colar no relatório) | `node ../docs/evidencias/ferramentas/svg-para-png.mjs ../docs/evidencias/etapa7/*.svg` |
| `relatorio-para-pdf.mjs` | Gera `docs/relatorio-final.pdf` a partir do HTML do relatório renderizado pela API de Markdown do GitHub | `gh api -X POST markdown --input corpo.json > corpo.html` e depois `node ../docs/evidencias/ferramentas/relatorio-para-pdf.mjs corpo.html ../docs ../docs/relatorio-final.pdf` |
