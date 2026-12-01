# SIPRO: Sistema de Provas

### Secretaria de Educação do Estado de Goiás (SEDUC-GO)

[![CI/CD](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/actions/workflows/ci.yml/badge.svg)](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/actions/workflows/ci.yml)
[![Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=vinisoarescastro_SiPro-Sistema-de-Provas&metric=alert_status)](https://sonarcloud.io/summary/overall?id=vinisoarescastro_SiPro-Sistema-de-Provas)

Plataforma web para criação, aplicação e correção automatizada de provas educacionais, com geração de PDF e leitura do cartão-resposta por câmera.

Versão atual: **2.0.0**

---

## Sumário

* [Visão geral](#visão-geral)
* [Funcionalidades](#funcionalidades)
* [Tecnologias](#tecnologias)
* [Estrutura do projeto](#estrutura-do-projeto)
* [Arquitetura](#arquitetura)
* [Como rodar](#como-rodar)
* [Testes e qualidade](#testes-e-qualidade)
* [Pipeline de CI/CD](#pipeline-de-cicd)
* [Endpoints da API](#endpoints-da-api)
* [Fluxo de uso](#fluxo-de-uso)
* [Segurança](#segurança)
* [Projeto Final de Implantação e Entrega de Software](#projeto-final-de-implantação-e-entrega-de-software)
* [Melhorias futuras](#melhorias-futuras)
* [Documentação](#documentação)
* [Autores](#autores)

---

## Visão geral

O **SIPRO** é um sistema web para a gestão de avaliações educacionais da SEDUC-GO. Professores e coordenadores cadastram questões, montam provas, geram o PDF com o cabeçalho institucional e corrigem os cartões-resposta automaticamente, a partir de uma foto tirada pela câmera, com visão computacional.

O sistema é composto por três serviços:

* **Frontend** em React 18 e TypeScript (Vite), em `sipro-app/` (porta 3000)
* **API de Questões e Avaliações** em Python e Flask, em `python/questoes/` (porta 5001)
* **API de Correção Automática** em Python, Flask e OpenCV, em `python/` (porta 5000)

---

## Funcionalidades

### Implementadas

* Tela de login e painel inicial com atalhos
* Cadastro de questões de múltipla escolha e verdadeiro ou falso, com banco de questões, filtros e exclusão
* Criação de avaliações com título, data, turno, instruções e questões
* Geração da prova em PDF com o cabeçalho da SEDUC-GO
* Correção automática do cartão-resposta pela câmera, com pontuação calculada por questão: questão em branco ou com mais de uma marcação conta como erro, sem afetar as demais
* Mensagens de orientação quando a foto não contém um cartão-resposta ou a imagem não pode ser lida
* Navegação por teclado e compatibilidade com leitores de tela no menu e nos formulários
* Execução com um clique (`start.bat`) ou com Docker Compose

### Em desenvolvimento

* Consulta, edição e importação de questões
* Consulta, edição e análise de desempenho de avaliações
* Correção manual, ajuste de notas, revisão de respostas e histórico de correções
* Relatórios e gráficos de desempenho

---

## Tecnologias

| Camada | Tecnologias |
|---|---|
| Frontend | React 18, TypeScript, Vite 5, CSS Variables, Bootstrap Icons |
| Backend | Python 3.10 ou superior, Flask, Flask-CORS, FPDF, gunicorn (produção) |
| Visão computacional | OpenCV, NumPy, Pillow |
| Testes | pytest, Vitest, Testing Library, axe-core, Playwright |
| Qualidade | ruff, mypy, ESLint, SonarQube Cloud |
| Entrega | GitHub Actions, Docker, Docker Compose, GitHub Container Registry |

---

## Estrutura do projeto

```
SiPro-Sistema-de-Provas/
│
├── sipro-app/                    Frontend React + TypeScript
│   ├── src/
│   │   ├── App.tsx               Roteamento e controle de autenticação
│   │   ├── services/api.ts       Chamadas às APIs
│   │   ├── components/           Layout (menu lateral, cabeçalho) e componentes de interface
│   │   └── pages/                Login, início, questões, avaliações e correções
│   ├── tests/                    Testes de componentes (Vitest) e de acessibilidade (axe)
│   ├── e2e/                      Testes de ponta a ponta (Playwright)
│   ├── Dockerfile                Imagem do frontend (nginx)
│   └── nginx.conf
│
├── python/
│   ├── questoes/app.py           API de questões, avaliações e PDF (porta 5001)
│   ├── mainWebcan-web.py         API de correção automática (porta 5000)
│   ├── correcao.py               Algoritmo de leitura e pontuação do cartão-resposta
│   ├── extrairGabarito.py        Localização do cartão-resposta na foto
│   ├── campos.pkl, resp.pkl      Posição e rótulo de cada bolha do cartão-resposta
│   ├── mainWebcan.py             Correção ao vivo pela webcam (linha de comando)
│   ├── mainWebcan-stop.py        Correção pela webcam que para na primeira leitura completa
│   ├── wsgi_correcao.py          Ponto de entrada do gunicorn para a API de correção
│   ├── tests/                    Testes do backend (pytest), incluindo imagens de referência
│   ├── requirements.txt          Dependências de produção (versões travadas com hash)
│   ├── requirements-dev.txt      Dependências de desenvolvimento e testes
│   └── Dockerfile                Imagens das duas APIs
│
├── .github/workflows/ci.yml      Pipeline de CI/CD
├── docker-compose.yml            Sobe os três serviços
├── scripts/smoke-test.sh         Teste de fumaça da aplicação em execução
├── qr_codes/                     Gerador de QR Codes para identificação de alunos
├── img/                          Logos e imagens da interface
├── docs/                         Arquitetura, guias, documentos do Projeto Final e evidências
└── start.bat                     Inicia o sistema no Windows sem Docker
```

---

## Arquitetura

O SIPRO adota a arquitetura em camadas:

```
┌──────────────────────────────────────────┐
│          Camada de apresentação          │
│        React 18 + TypeScript (SPA)       │
│          http://localhost:3000           │
└─────────────────┬────────────────────────┘
                  │ HTTP/REST (JSON)
       ┌──────────┴──────────┐
       ▼                     ▼
┌─────────────┐       ┌─────────────┐
│ API Questões│       │ API Correção│
│ Flask 5001  │       │ Flask 5000  │
└──────┬──────┘       └──────┬──────┘
       │ FPDF / JSON          │ OpenCV
       ▼                     ▼
┌─────────────┐       ┌─────────────┐
│ questoes    │       │ Leitura do  │
│ .json       │       │ cartão      │
└─────────────┘       └─────────────┘
```

Detalhes em [`docs/arquitetura.md`](docs/arquitetura.md) e [`docs/c4-documentacao.md`](docs/c4-documentacao.md).

---

## Como rodar

### Com Docker (recomendado)

Requer apenas o Docker.

```bash
docker compose up --build                       # constrói a partir do código
docker compose pull && docker compose up -d     # ou usa as imagens publicadas pelo pipeline
SIPRO_TAG=2.0.0 docker compose up -d            # versão específica
```

### Sem Docker (Windows)

Pré-requisitos: Python 3.10 ou superior, Node.js 20 e npm.

```bash
pip install -r python/requirements-dev.txt
cd sipro-app && npm install
```

O arquivo `python/requirements-dev.txt` tem versões compatíveis com Python 3.10 a 3.12. O `python/requirements.txt` contém só as dependências de produção e é usado nas imagens Docker, com Python 3.12.

Em seguida, execute `start.bat` na raiz do projeto.

### Acesso

Abra **http://localhost:3000** e entre com o CPF `12345678900` e a senha `12345678`.

### Variáveis de ambiente

| Variável | Padrão | Uso |
|---|---|---|
| `SIPRO_CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Endereços de onde o navegador acessa o frontend |
| `FLASK_DEBUG` | desligado | `1` ativa o modo de depuração do Flask (somente em desenvolvimento) |
| `SIPRO_TAG` | `latest` | Versão das imagens usada pelo Docker Compose |

Guia completo em [`docs/como-rodar.md`](docs/como-rodar.md).

---

## Testes e qualidade

| Conjunto | Ferramenta | Quantidade | Cobertura |
|---|---|---:|---:|
| Backend: unidade, integração, contrato, segurança, desempenho e regressão | pytest | 153 | 99% |
| Frontend: componentes e acessibilidade | Vitest, Testing Library, axe-core | 86 | 99,6% |
| Ponta a ponta | Playwright | 10 | |

```bash
cd python && pip install -r requirements-dev.txt && pytest --cov
cd sipro-app && npm run test:coverage && npm run e2e
```

Os testes marcados como `xfail` documentam defeitos conhecidos que ainda não foram corrigidos. Quando um defeito é corrigido, o teste passa a ser aprovado e a marcação é removida.

A análise estática é feita pelo SonarQube Cloud a cada pull request e a cada commit na branch principal: <https://sonarcloud.io/summary/overall?id=vinisoarescastro_SiPro-Sistema-de-Provas>

---

## Pipeline de CI/CD

O pipeline ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) é executado a cada pull request e a cada commit na branch principal, em três estágios:

1. **Testes**, em paralelo: backend em Python 3.10 e 3.12, frontend e ponta a ponta.
2. **Subida da aplicação**: os três serviços são iniciados com Docker Compose e um teste de fumaça verifica que respondem.
3. **Publicação**: em commits na branch principal e em tags de versão, as imagens são publicadas no GitHub Container Registry (`ghcr.io/vinisoarescastro/sipro-questoes`, `sipro-correcao` e `sipro-frontend`).

O método adotado é a Entrega Contínua: toda mudança aprovada gera uma versão pronta para produção, e a atualização do servidor é feita por decisão humana. Justificativa em [`docs/etapa4-pipeline-cicd.md`](docs/etapa4-pipeline-cicd.md).

---

## Endpoints da API

### API de Questões e Avaliações (porta 5001)

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/questoes` | Lista questões (filtros `?disciplina=` e `?tipo=`) |
| `POST` | `/questoes` | Cadastra questão |
| `GET` | `/questoes/<id>` | Busca questão |
| `PUT` | `/questoes/<id>` | Edita questão |
| `DELETE` | `/questoes/<id>` | Exclui questão |
| `POST` | `/gerar-prova` | Gera o PDF da avaliação para download |

Exemplo de `POST /questoes`:

```json
{
  "enunciado": "Qual é a capital do Brasil?",
  "tipo": "multipla_escolha",
  "disciplina": "Geografia",
  "nivel": "facil",
  "alternativas": [{ "texto": "São Paulo" }, { "texto": "Brasília" }, { "texto": "Goiânia" }],
  "gabarito": 1
}
```

### API de Correção Automática (porta 5000)

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/processar` | Recebe a foto do cartão-resposta em base64 e devolve a pontuação |

Corpo da requisição: `imagem` (base64, com ou sem o prefixo `data:image/...;base64,`) e, opcionalmente, `respostas_corretas` (por exemplo `["1-C", "2-B", "3-D", "4-A", "5-C"]`). Sem esse campo, é usado o gabarito padrão.

Resposta:

```json
{
  "respostas_lidas": ["1-C", "2-B", "3-D", "4-A", "5-C"],
  "acertos": 5,
  "erros": 0,
  "pontuacao": 30
}
```

| Código | Situação |
|---|---|
| 200 | Correção realizada |
| 400 | Corpo inválido, campo `imagem` ausente ou arquivo que não é imagem |
| 422 | Foto sem cartão-resposta reconhecível ou gabarito em formato inválido |
| 500 | Erro interno, sem detalhes expostos ao cliente |

---

## Fluxo de uso

### Criar e gerar uma prova

1. Acesse http://localhost:3000 e faça login.
2. Em **Questões > Cadastrar**, cadastre as questões no banco.
3. Em **Avaliações > Criar Avaliação**, preencha título, data, turno e questões.
4. Clique em **Gerar Prova em PDF** e imprima o arquivo baixado.

### Corrigir um cartão-resposta

1. Em **Correções > Correção Automática**, permita o acesso à câmera.
2. Posicione o cartão-resposta preenchido inteiro na imagem.
3. Clique em **Processar Gabarito** para ver acertos, erros e pontuação.

---

## Segurança

Já implementado:

* CORS restrito à origem do frontend nas duas APIs
* Modo de depuração do Flask desligado por padrão
* Limite de tamanho das requisições
* Nome do PDF baixado sanitizado
* Erros internos sem exposição de detalhes ao cliente
* Containers executados sem privilégios de administrador
* Dependências com versões travadas e verificadas por hash

Pendente antes de qualquer uso em produção:

1. **Autenticação no servidor.** O login é validado apenas no frontend, com credenciais fixas no código, e as APIs não exigem autenticação.
2. **Proteção contra CSRF.** O SonarCloud aponta a ausência de proteção contra CSRF. Hoje o aviso não se aplica, porque as APIs não usam cookies nem sessão, mas a proteção passa a ser obrigatória quando a autenticação no servidor for implementada com cookies.

---

## Projeto Final de Implantação e Entrega de Software

Este repositório foi utilizado no Projeto Final da disciplina Implantação e Entrega de Software (UFG, 2026/2), sob orientação da professora Sofia Costa Paiva. A tag `v1.0.0` marca o estado inicial e a tag `v2.0.0`, o resultado do trabalho.

| Passo | Entrega |
|---|---|
| 1. Projeto no GitHub e tag 1.0.0 | Tag `v1.0.0` (commit `2d082a5`) |
| 2. Leitura de código e dívida técnica | [`docs/etapa2-leitura-de-codigo.md`](docs/etapa2-leitura-de-codigo.md) |
| 3. Análise estática inicial | SonarQube Cloud: 16 problemas na versão 1.0.0 |
| 4. Pipeline de CI/CD | [`docs/etapa4-pipeline-cicd.md`](docs/etapa4-pipeline-cicd.md) |
| 5. Refatorações em pull requests | PRs [#7](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/7), [#8](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/8), [#9](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/9), [#10](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/10), [#11](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/11) e [#13](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/13) |
| 6. Pipeline a cada pull request | [Execuções do pipeline](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/actions) |
| 7. Comparação da análise estática | [`docs/etapa7-comparacao-analise-estatica.md`](docs/etapa7-comparacao-analise-estatica.md) |
| 8. Tag 2.0.0 | Tag `v2.0.0` (commit `da5c6aa`) |

Principais resultados da versão 1.0.0 para a 2.0.0:

| | 1.0.0 | 2.0.0 |
|---|---:|---:|
| Problemas apontados pelo SonarCloud | 16 | 2 |
| Dívida técnica estimada | 35 min | 0 min |
| Testes automatizados | 0 | 249 |
| Correção automática pela interface web | não funcionava | funcionando |

Documentos da entrega:

* Relatório final: [`docs/relatorio-final.md`](docs/relatorio-final.md) ([PDF](docs/relatorio-final.pdf))
* Evidências de cada passo (prints, tabelas e gráficos): [`docs/evidencias/`](docs/evidencias/README.md)

---

## Melhorias futuras

* Autenticação no servidor (por exemplo, JWT) e revisão da proteção contra CSRF
* Banco de dados relacional no lugar do arquivo `questoes.json`
* Gabarito da correção vinculado à avaliação cadastrada, enviado pela interface
* Cartão-resposta com cinco alternativas e posições em formato legível no lugar de `pickle`
* Leitura de QR Code para identificar o aluno na correção
* Implementação das telas em desenvolvimento

---

## Documentação

| Documento | Descrição |
|---|---|
| [`docs/arquitetura.md`](docs/arquitetura.md) | Modelo arquitetural e decisões técnicas |
| [`docs/c4-documentacao.md`](docs/c4-documentacao.md) | Diagramas C4 (contexto, contêineres e componentes) |
| [`docs/historia-de-usuario.md`](docs/historia-de-usuario.md) | HU-01: Cadastrar Questão |
| [`docs/como-rodar.md`](docs/como-rodar.md) | Instalação, execução e testes |
| [`docs/relatorio-final.md`](docs/relatorio-final.md) | Relatório do Projeto Final de Implantação e Entrega de Software |

---

## Autores

**Vinícius Soares Castro**, autor original do sistema
Universidade Federal de Goiás, disciplina de Arquitetura de Software (2026/1)

**Vinícius Soares, Amanda Souza e  Marcello Ronald**
Universidade Federal de Goiás, disciplina de Implantação e Entrega de Software (2026/2)

SEDUC-GO, Secretaria de Educação do Estado de Goiás

Repositório: <https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas>
