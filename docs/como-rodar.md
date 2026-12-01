# Como Rodar o SIPRO

## Pré-requisitos

| Ferramenta | Versão mínima |
|---|---|
| Python | 3.8 ou superior |
| Node.js | 18 ou superior |
| npm | 9 ou superior |

Instale as dependências uma única vez antes de rodar pela primeira vez:

```bash
# Dependências Python
pip install flask flask-cors fpdf opencv-python numpy pillow qrcode

# Dependências do frontend
cd sipro-app
npm install
```

---

## Iniciar tudo com um comando

Na raiz do projeto, dê um duplo clique em **`start.bat`** ou execute no terminal:

```bat
start.bat
```

Aguarde alguns segundos e acesse:

**http://localhost:3000**

> Credenciais: CPF `12345678900` / Senha `12345678`

O script abre as duas APIs Python em janelas minimizadas e inicia o frontend no terminal atual. Para encerrar, feche as janelas das APIs e pressione `Ctrl+C` no terminal do frontend.

---

## Iniciar com Docker

Requer apenas o Docker. Sobe os três serviços nas mesmas portas do `start.bat`:

```bash
docker compose up --build        # constrói a partir do código
docker compose pull && docker compose up -d   # ou usa as imagens publicadas pelo pipeline
```

Detalhes em [etapa4-pipeline-cicd.md](etapa4-pipeline-cicd.md).

---

## Iniciar manualmente (alternativa)

Caso prefira controle individual, abra três terminais separados:

**Terminal 1 — API de Questões e Avaliações (porta 5001)**
```bash
cd python/questoes
python app.py
```

**Terminal 2 — API de Correção Automática (porta 5000)**
```bash
cd python
python mainWebcan-web.py
```

**Terminal 3 — Frontend React**
```bash
cd sipro-app
npm run dev
```

---

## Funcionalidades disponíveis

| Módulo | Tela | Status | Depende de |
|---|---|---|---|
| Questões | Cadastrar Questão | Implementado | API porta 5001 |
| Avaliações | Criar Avaliação + Gerar PDF | Implementado | API porta 5001 |
| Correções | Correção Automática (câmera) | Implementado | API porta 5000 |
| Questões | Consultar / Editar / Excluir / Importar | Em desenvolvimento | — |
| Avaliações | Consultar / Editar / Desempenho | Em desenvolvimento | — |
| Correções | Manual / Ajustar / Revisão / Histórico | Em desenvolvimento | — |
| Relatórios | Todos | Em desenvolvimento | — |

---

## Testes automatizados

O projeto tem testes em quatro camadas. Todos rodam sem tocar nos dados reais
(`questoes.json` é substituído por um arquivo temporário).

| Camada | Ferramenta | Onde ficam | Comando |
|---|---|---|---|
| Backend (unidade, integração, contrato, segurança, desempenho, regressão) | pytest + Flask `test_client` | `python/tests/` | `cd python && pytest` |
| Frontend (serviços, telas, fluxo de login, acessibilidade) | Vitest + React Testing Library + axe-core | `sipro-app/tests/` | `cd sipro-app && npm test` |
| E2E no navegador | Playwright (Chromium) | `sipro-app/e2e/` | `cd sipro-app && npm run e2e` |
| Análise estática | ruff, mypy, ESLint, tsc | `python/ruff.toml`, `sipro-app/eslint.config.js` | veja abaixo |

### Backend (pytest)

```bash
cd python
pip install -r requirements-dev.txt
pytest                              # tudo
pytest -m "not performance"         # pula os testes de desempenho
pytest -m seguranca                 # só os de segurança
pytest --cov --cov-report=term-missing   # com cobertura (meta: 80%, definida em .coveragerc)
```

Arquivos principais:

| Arquivo | O que cobre |
|---|---|
| `test_validate.py`, `test_persistencia.py` | `_validate`, `_load`, `_save` |
| `test_api_questoes.py` | CRUD completo, filtros, 400/404/422 |
| `test_gerar_prova.py`, `test_pdf_conteudo.py` | `/gerar-prova`, texto do PDF (golden file), acentos, texto longo, quebra de página |
| `test_api_infra.py` | CORS, concorrência de escrita, gravação atômica, arquivo temporário, payloads malformados |
| `test_extrair_gabarito.py`, `test_correcao_automatica.py`, `test_correcao_api.py` | visão computacional e API `/processar` |
| `test_regressao_correcao.py` | golden set: imagens fixas em `tests/golden/gabaritos/` com resultado esperado em `gabaritos.json` |
| `test_contrato_api.py` | `types/index.ts` e payloads das telas contra o JSON real do Flask (JSON Schema) |
| `test_seguranca.py` | autenticação, CORS, limite de corpo, nome de arquivo, injeção |
| `test_desempenho.py` | PDF com 300 questões, JSON com 5 mil questões |

### Frontend (Vitest)

```bash
cd sipro-app
npm install
npm test                # uma execução
npm run test:watch      # modo interativo
npm run test:coverage   # com cobertura (meta: 60%, definida em vite.config.ts)
npm run typecheck       # tsc incluindo os testes
npm run lint            # ESLint
```

### E2E (Playwright)

```bash
cd sipro-app
npm run e2e:install     # só na primeira vez (baixa o Chromium)
npm run e2e
```

O Playwright sobe o frontend sozinho (`npm run dev`) e simula as duas APIs com
`page.route()`, então não precisa do Python em execução. A câmera é a câmera falsa do Chromium.

### Análise estática

```bash
cd python && ruff check . && mypy --ignore-missing-imports questoes extrairGabarito.py
cd sipro-app && npm run lint && npm run typecheck
```

### Integração contínua

`.github/workflows/ci.yml` roda a cada pull request e a cada push: lint, testes com cobertura e build
(backend em Python 3.10 e 3.12, frontend em Node 20), os testes E2E, a subida da aplicação com
Docker Compose e um teste de fumaça. Em push na `main` e em tags `v*`, publica as imagens no
GitHub Container Registry. Ver [etapa4-pipeline-cicd.md](etapa4-pipeline-cicd.md).

### Bugs conhecidos documentados nos testes

Quando o teste descreve o comportamento **correto** mas o código atual ainda falha, ele é marcado como
falha esperada: `@pytest.mark.xfail(strict=True)` no Python e `it.fails` no Vitest. A suíte fica verde e,
ao corrigir o bug, o teste passa a "falhar por passar", lembrando de remover a marcação.

| Área | Problema | Teste |
|---|---|---|
| Correção | O frontend envia só o base64, o backend espera o prefixo `data:image/...;base64,` (HTTP 500 em toda correção pela tela) | `test_contrato_api.py` |
| Correção | `start.bat` inicia a API dentro de `python/`, mas os `.pkl` são lidos de `python/campos.pkl` | `test_correcao_api.py` |
| Correção | `mainWebcan-web.py` não usa CORS | `test_correcao_api.py` |
| Correção | Questão em branco ou marcação dupla desloca as demais respostas | golden set |
| Correção | JSON malformado, campo ausente ou foto sem gabarito retornam 500 | `test_correcao_api.py` |
| API de questões | `/gerar-prova` não apaga o PDF temporário | `test_api_infra.py` |
| API de questões | Escritas simultâneas perdem dados; `_save` não é atômico | `test_api_infra.py` |
| API de questões | Tipos errados no JSON geram 500; gabarito booleano/inteiro e `nivel` inválido são aceitos | `test_api_infra.py`, `test_contrato_api.py` |
| PDF | Caracteres fora do Latin-1 (como o travessão) e mais de 5 alternativas geram 500 | `test_pdf_conteudo.py` |
| PDF | Questão do banco enviada ao `/gerar-prova` sai sem alternativas | `test_contrato_api.py` |
| Segurança | Sem autenticação, credenciais fixas no frontend, CORS aberto, sem limite de corpo, `debug=True`, título sem sanitizar no nome do arquivo | `test_seguranca.py` |
| Frontend | A mensagem de sucesso do cadastro nunca aparece | `QuestoesCadastrar.test.tsx` |
| Frontend | Gabarito fica desalinhado quando há alternativa vazia antes da correta | `QuestoesCadastrar.test.tsx` |
| Frontend | O `<video>` nunca recebe o stream da câmera | `CorrecaoAutomatica.test.tsx` |
| Acessibilidade | Rótulos sem `htmlFor`, `select` sem rótulo, botão só com ícone | `acessibilidade.test.tsx` |

### Escrevendo novos testes

- **Bug corrigido**: adicione `test_regressao_<descricao>` com `@pytest.mark.regressao` (Python) ou
  `describe('regressão: ...')` (Vitest), reproduzindo o cenário que falhava.
- **Novo cenário de correção automática**: copie a imagem para `python/tests/golden/gabaritos/` e
  acrescente o resultado esperado em `python/tests/golden/gabaritos.json`.
- **PDF**: se o layout mudar de propósito, atualize `python/tests/golden/pdf/prova_completa.esperado.txt`.
