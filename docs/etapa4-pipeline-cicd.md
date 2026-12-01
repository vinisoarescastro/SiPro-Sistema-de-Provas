# Etapa 4: Pipeline de CI/CD

**Arquivo do pipeline:** [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)
**Ferramenta:** GitHub Actions
**Método escolhido:** Integração Contínua + **Entrega Contínua** (*Continuous Delivery*)

---

## 1. Quando o pipeline roda

| Evento | O que roda |
|---|---|
| Todo **pull request** (cada commit enviado ao PR) | Testes + subida da aplicação |
| Todo **push na `main`** (inclui o merge de um PR) | Testes + subida + **publicação das imagens** com as tags `latest` e `sha-<commit>` |
| Toda **tag de versão** `v*` (ex.: `v2.0.0`) | Testes + subida + **publicação das imagens** com as tags `2.0.0` e `2.0` |

Assim o pipeline roda a cada commit, como pede o enunciado: nos PRs, para validar a mudança antes do merge, e na `main`, para entregar o que foi aprovado.

## 2. Sequência dos jobs

```text
          ┌─────────────────────────┐
          │ backend (Python 3.10)   │
          │ backend (Python 3.12)   │──┐
          └─────────────────────────┘  │
          ┌─────────────────────────┐  │   ┌──────────────────────┐   ┌──────────────────────────┐
          │ frontend                │──┼──▶│ subida               │──▶│ publicar (3 imagens)     │
          └─────────────────────────┘  │   │ Docker Compose +     │   │ GHCR                     │
          ┌─────────────────────────┐  │   │ teste de fumaça      │   │ só em push na main / tag │
          │ e2e (Playwright)        │──┘   └──────────────────────┘   └──────────────────────────┘
          └─────────────────────────┘
          Estágio 1: testes (em paralelo)  Estágio 2: subida             Estágio 3: entrega
```

### Estágio 1: testes (em paralelo)

Os três jobs são independentes entre si, então rodam ao mesmo tempo e o resultado sai mais rápido.

**`backend`**, executado em Python 3.10 e 3.12 (o projeto precisa funcionar nas duas versões):

| Comando | Por que está aqui e nesta ordem |
|---|---|
| `pip install --require-hashes --only-binary :all: --no-binary fpdf -r requirements-dev.txt` | Instala exatamente as versões travadas, conferindo o hash de cada pacote. Instalar só pacotes pré-compilados (*wheels*) impede que um pacote execute código durante a instalação. Exigência de segurança do SonarCloud. |
| `ruff check .` | Lint: é a verificação mais rápida, então vem primeiro e falha logo em erros simples, antes de gastar tempo com testes. |
| `mypy` (informativo) | Verificação de tipos. Ainda não bloqueia o pipeline, porque o código legado não tem anotações de tipo; serve para acompanhar a evolução. |
| `pytest --cov` | Testes unitários, de integração, de contrato, de segurança e de regressão, com cobertura mínima de 80%. |

**`frontend`**:

| Comando | Por que está aqui e nesta ordem |
|---|---|
| `npm ci --ignore-scripts` | `ci` instala exatamente o que está no `package-lock.json` (instalação reprodutível); `--ignore-scripts` impede scripts de instalação de pacotes. |
| `npm run lint` → `npm run typecheck` | Da verificação mais barata para a mais cara: estilo, depois tipos. |
| `npm run test:coverage` | Testes de componentes, com cobertura mínima de 60%. |
| `npm run build` | Confirma que a aplicação compila para produção. |

**`e2e`**: instala o Chromium e executa os fluxos de ponta a ponta (login, navegação e geração de prova) num navegador real.

### Estágio 2: subida da aplicação (`subida`)

Só começa se **todos** os testes passarem (`needs: [backend, frontend, e2e]`). Não faz sentido gastar tempo empacotando um código que já falhou nos testes.

| Comando | Por que |
|---|---|
| `docker compose up --build --detach` | Constrói as três imagens (API de questões, API de correção e frontend) e sobe a aplicação inteira, do mesmo jeito que ela roda em produção. |
| `bash scripts/smoke-test.sh` | **Teste de fumaça**: confirma que a aplicação subiu de verdade. O frontend entrega a página; a API de questões cria, busca e apaga uma questão e gera um PDF; a API de correção está no ar. |
| `docker compose logs` (só em falha) | Deixa no log do job o motivo da falha de um serviço. |
| `docker compose down` (sempre) | Limpa o ambiente. |

Esse estágio pega erros que os testes não pegam: dependência faltando na imagem, porta errada, arquivo não copiado, permissão de escrita, servidor que não inicia.

### Estágio 3: entrega (`publicar`)

Só roda em **push** (merge na `main` ou tag de versão), nunca em PR: código que ainda não foi revisado não deve virar artefato de entrega. Também depende da `subida`, então só se publica código que acabou de construir e subir com sucesso. As imagens são reconstruídas neste job a partir do mesmo commit e das mesmas dependências travadas; não se reaproveita a imagem exata que foi testada.

As três imagens são construídas e publicadas em paralelo no **GitHub Container Registry** (`ghcr.io/vinisoarescastro/sipro-questoes`, `sipro-correcao` e `sipro-frontend`):

| Tag da imagem | Quando | Para que serve |
|---|---|---|
| `latest` | push na `main` | Última versão aprovada |
| `sha-<commit>` | todo push | Rastreabilidade: cada imagem aponta para o commit exato; permite voltar a qualquer versão (*rollback*) |
| `2.0.0`, `2.0` | tag `v2.0.0` | Versões oficiais (etapas 1 e 8 do trabalho) |

A autenticação usa o `GITHUB_TOKEN` que o próprio GitHub Actions fornece, com permissão `packages: write` concedida **apenas** a esse job. Nenhum segredo precisa ser cadastrado.

## 3. Por que Entrega Contínua, e não Implantação Contínua

| | Entrega Contínua (*Continuous Delivery*) | Implantação Contínua (*Continuous Deployment*) |
|---|---|---|
| O que é automático | Teste, empacotamento e publicação de uma versão **pronta para produção** a cada mudança aprovada | Tudo isso **e** a colocação em produção, sem intervenção humana |
| Decisão de ir para produção | Humana: uma pessoa decide quando atualizar | Automática |

Escolhemos **Entrega Contínua** porque:

1. **O SIPRO é usado em contexto escolar.** Trocar a versão no meio de uma aplicação de provas ou de uma correção pode atrapalhar professores. Faz sentido que alguém escolha o momento (por exemplo, fora do período de provas).
2. **O sistema teve defeitos graves e ainda tem limitações conhecidas.** Na etapa 2 a correção automática apresentou DT-01 a DT-04 (corrigidos na etapa 5), e a seção 6 lista o que continua em aberto. Um deploy automático em produção espalharia esses problemas sem filtro; com entrega contínua, a versão fica pronta e a equipe decide se ela é boa o bastante.
3. **Não há servidor de produção da escola à disposição do grupo.** Com as imagens publicadas, uma máquina com Docker coloca o sistema no ar com dois comandos, sem depender de um provedor de nuvem específico. Hoje o navegador precisa estar na mesma máquina dos containers (ver seção 6).
4. **Passar para implantação contínua depois é simples**: basta acrescentar um job após `publicar` que acesse o servidor e execute os comandos da seção 4.

## 4. Como colocar em produção (o passo manual da entrega contínua)

Na máquina que vai rodar o sistema, com Docker instalado e o arquivo `docker-compose.yml` do repositório:

> **Atenção: atualizar apaga as questões cadastradas.** O banco de questões (`questoes.json`) fica dentro da imagem. Quando o `docker compose up -d` recria o container depois de um `pull` com imagem nova, o banco volta ao conteúdo original. Antes de atualizar, guarde uma cópia:
>
> ```bash
> docker compose cp questoes:/app/python/questoes/questoes.json ./backup-questoes.json
> ```
>
> A restauração é manual; não há comando pronto para ela.

```bash
docker compose pull          # baixa as imagens publicadas pelo pipeline
docker compose up -d         # sobe (ou atualiza) os três serviços
```

Os pacotes do GitHub Container Registry podem ser criados como **privados**. Nesse caso, o `pull` exige `docker login ghcr.io` (com um token que tenha a permissão `read:packages`) ou que os pacotes sejam tornados públicos nas configurações de cada um.

Para fixar uma versão específica, ou voltar para uma anterior:

```bash
SIPRO_TAG=2.0.0 docker compose up -d
SIPRO_TAG=sha-<commit> docker compose up -d   # <commit> são os 7 primeiros caracteres do commit
```

Só existem imagens para os commits que chegaram ao job `publicar`: merges feitos em sequência rápida podem ter o pipeline cancelado pela fila (`concurrency`), e então só o último commit é publicado.

A aplicação fica em `http://localhost:3000`, na máquina que roda os containers. O frontend chama as APIs em `127.0.0.1` (portas 5000 e 5001), então abrir a página a partir de outro computador, por exemplo uma VPS, ainda não é suportado (ver seção 6).

## 5. Decisões de segurança nas imagens

- As APIs rodam com **gunicorn** (servidor de produção), e não com `app.run(debug=True)`, que abriria o depurador interativo do Flask.
- Os containers rodam **sem root**: usuário `sipro` nas APIs e a imagem `nginx-unprivileged` no frontend.
- Dependências de produção separadas das de teste ([`python/requirements.txt`](../python/requirements.txt)), também travadas com hash.
- Os Dockerfiles copiam arquivos específicos, em vez da pasta inteira, para que testes e arquivos locais não entrem nas imagens.

## 6. Limitações conhecidas (estado após a etapa 5)

- **Banco de questões dentro do container:** é um arquivo JSON, e recriar o container volta ao conteúdo original (ver o aviso da seção 4). Tornar o caminho configurável por variável de ambiente e montar um volume só no diretório de dados resolveria.
- **URLs das APIs fixas no frontend** (`127.0.0.1:5000` e `127.0.0.1:5001`): o sistema só funciona quando o navegador roda na mesma máquina dos containers. Para acesso remoto, por exemplo numa VPS, uma refatoração possível é usar caminhos relativos com um proxy reverso no nginx, o que também dispensaria o CORS. A câmera, por sua vez, só funciona em HTTPS ou em `localhost`.
- **Portas publicadas em todas as interfaces e APIs sem autenticação:** o `docker-compose.yml` expõe as portas 5000 e 5001 no host inteiro, e nenhuma das duas APIs exige login (o login do frontend é só visual). O CORS restrito não protege contra quem chama a API fora do navegador. Restringir as portas a `127.0.0.1` seria uma mitigação enquanto não houver autenticação.
- **Correção pela tela ainda não funciona de ponta a ponta:** a API de correção passou a aceitar o que o frontend envia (etapa 5, PR #9), mas o `<video>` da tela não recebe o stream da câmera (bug conhecido, documentado em `CorrecaoAutomatica.test.tsx`).
- **O teste de fumaça só confere que a API de correção está no ar** (`GET /processar` devolve 405). Ele não envia uma imagem, então não prova que a leitura dos arquivos `.pkl` e o OpenCV funcionam dentro da imagem. Um `POST /processar` com uma imagem de `python/tests/golden/gabaritos/` fecharia essa lacuna.
- **Ponto de entrada próprio da correção:** `wsgi_correcao.py` existe porque `mainWebcan-web.py` tem hífen no nome e o gunicorn importa módulos por nome. A DT-04 (caminho dos `.pkl` relativo ao diretório atual) foi corrigida no PR #9, e o `WORKDIR /app` do Dockerfile deixou de ser necessário, embora seja inofensivo.
- **CORS das duas APIs** é restrito ao frontend (`http://localhost:3000` e `http://127.0.0.1:3000`) e configurável com `SIPRO_CORS_ORIGINS`, que o `docker-compose.yml` repassa aos dois serviços (PRs #9 e #13; ver `como-rodar.md`). Isso só vale para chamadas feitas pelo navegador.
