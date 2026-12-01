# Ferramentas usadas para gerar as evidências

Rode os scripts `.mjs` a partir da pasta `sipro-app/`, porque eles usam o Playwright instalado ali.

| Script | O que faz | Uso |
|---|---|---|
| `capturar-prints.mjs` | Abre as páginas públicas do GitHub e do SonarCloud num navegador sem interface e salva os prints | `node ../docs/evidencias/ferramentas/capturar-prints.mjs ../docs/evidencias [filtro]` |
| `gerar-graficos.py` | Gera os gráficos SVG a partir dos números coletados da API do SonarCloud e dos logs do pipeline | `python docs/evidencias/ferramentas/gerar-graficos.py docs/evidencias/etapa7` |
| `svg-para-png.mjs` | Converte os SVG em PNG (para colar no relatório) | `node ../docs/evidencias/ferramentas/svg-para-png.mjs ../docs/evidencias/etapa7/*.svg` |
