# Evidências do trabalho

Evidências de cada passo pedido no enunciado do Projeto Final (Implantação e Entrega de Software, 2026/2). Para cada item: o que foi feito, onde está e os prints que comprovam.

Os prints do GitHub e do SonarCloud foram capturados automaticamente das páginas públicas do projeto, em 01/12/2026. A exceção são os da etapa 3, tirados pelo grupo em 24/11/2026. Os gráficos foram gerados a partir dos dados da API do SonarCloud e dos logs do pipeline. As ferramentas usadas estão em [`ferramentas/`](ferramentas/).

| # | Item do enunciado | Situação | Documento principal |
|---|---|---|---|
| 1 | Projeto no GitHub + tag 1.0.0 | ✅ | este arquivo |
| 2 | Leitura de código e dívida técnica | ✅ | [etapa2-leitura-de-codigo.md](../etapa2-leitura-de-codigo.md) |
| 3 | Análise estática (antes) | ✅ | [etapa2](../etapa2-leitura-de-codigo.md), seção 5, e [etapa7](../etapa7-comparacao-analise-estatica.md), seção 1 |
| 4 | Pipeline de CI/CD com testes e subida | ✅ | [etapa4-pipeline-cicd.md](../etapa4-pipeline-cicd.md) |
| 5 | Refatorações em PRs identificando a técnica | ✅ | PRs #7, #8, #9, #10, #11 e #13 |
| 6 | Pipeline executado a cada PR | ✅ | este arquivo |
| 7 | Nova análise estática e comparação | ✅ | [etapa7-comparacao-analise-estatica.md](../etapa7-comparacao-analise-estatica.md) |
| 8 | Tag 2.0.0 | ✅ | este arquivo |

---

## 1. Projeto no GitHub e tag de versão 1.0.0

Repositório público: <https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas>. A tag `v1.0.0` aponta para o commit `2d082a5`, a primeira versão React + Flask, antes de qualquer trabalho da disciplina.

![Repositório](etapa1/01-repositorio.png)
![Tag v1.0.0](etapa1/02-tags.png)

## 2. Leitura de código e dívida técnica

Técnica **Abstração Passo a Passo** (*Stepwise Abstraction*) aplicada na correção automática de gabaritos. Foram encontrados **13 itens de dívida técnica**, quatro deles graves. Os achados foram confirmados executando o código. Documento completo: [etapa2-leitura-de-codigo.md](../etapa2-leitura-de-codigo.md) (PR #4).

![Documento da etapa 2](etapa2/01-documento-leitura-de-codigo.png)
![PR #4](etapa2/02-pr-4.png)

## 3. Análise estática do estado inicial

SonarQube Cloud no commit `2d082a5` (v1.0.0), em 24/11/2026: **16 problemas**, sendo 9 de segurança (nota D), 7 de confiabilidade e 4 de manutenibilidade, além de 35 min de dívida técnica. A tabela com cada problema está na [etapa 7, seção 2](../etapa7-comparacao-analise-estatica.md#2-problemas-corrigidos-14-de-16).

O painel em português mostra a nota A como "UM", por um erro de tradução do SonarCloud.

![SonarCloud antes: resumo](etapa3/01-sonar-resumo-antes-24-11.png)
![SonarCloud antes: visão geral](etapa3/02-sonar-visao-geral-antes-24-11.png)

## 4. Pipeline de CI/CD

GitHub Actions ([`ci.yml`](../../.github/workflows/ci.yml)) com três estágios: **testes** em paralelo (backend em Python 3.10 e 3.12, frontend e E2E), depois a **subida da aplicação** com Docker Compose mais um teste de fumaça, e por fim a **publicação** das 3 imagens no GitHub Container Registry. O método é **Entrega Contínua**. Sequência e justificativa: [etapa4-pipeline-cicd.md](../etapa4-pipeline-cicd.md) (PR #5).

Pipeline completo na `main`, com os 8 jobs aprovados:

![Pipeline completo](etapa4/01-pipeline-main-completo.png)

Primeira execução com publicação das imagens, no merge do PR #5:

![Primeira publicação](etapa4/02-pipeline-primeira-publicacao.png)
![PR #5](etapa4/03-pr-5.png)
![Workflow](etapa4/04-workflow-ci.png)

## 5. Refatorações em Pull Requests

Cada PR identifica a técnica no título e na descrição, com uma tabela de antes e depois.

| PR | Técnica (Fowler, *Refactoring*) | Dívida resolvida |
|---|---|---|
| [#7](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/7) | Extract Function, Replace Magic Literal, Remove Dead Code | DT-07, DT-08, DT-13 |
| [#8](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/8) | Substitute Algorithm | DT-01 (nota errada) |
| [#9](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/9) | Replace Exception with Precheck, Parameterize Function, Introduce Special Case | DT-02 a DT-05, DT-09, DT-10, DT-12 |
| [#10](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/10) | Remove Dead Code | código legado + 3 problemas do Sonar |
| [#11](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/11) | Replace Element with Semantic Element | 8 problemas do Sonar no frontend |
| [#13](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/pull/13) | Replace Magic Literal, Parameterize (configuração por ambiente) | DT-10 na API de questões |

![PRs mergeados](etapa5/00-lista-de-prs.png)
![PR #7](etapa5/01-pr-7-extract-function.png)
![PR #8](etapa5/02-pr-8-substitute-algorithm.png)
![PR #9](etapa5/03-pr-9-precheck.png)
![PR #10](etapa5/04-pr-10-remove-dead-code.png)
![PR #11](etapa5/05-pr-11-elementos-semanticos.png)
![PR #13](etapa5/06-pr-13-configuracao.png)

## 6. Pipeline executado a cada PR

O workflow dispara em todo `pull_request`, então cada commit enviado a um PR passa pelo pipeline inteiro. Também roda a análise do SonarCloud. O pipeline **barrou problemas de verdade** antes do merge:

- **PR #3:** a primeira execução falhou (`package-lock.json` desatualizado, testes quebrados e o quality gate do SonarCloud reprovado por segurança). A correção foi feita no próprio PR até tudo passar.
- **PR #5:** a subida com Docker falhou duas vezes no teste de fumaça, por causa de um erro do próprio script de teste. Corrigido no PR antes do merge.

![Execuções em PRs](etapa6/01-execucoes-em-prs.png)

| PR | Falhou | Passou |
|---|---|---|
| #3 | ![](etapa6/02-pr-3-falha-inicial.png) | ![](etapa6/03-pr-3-corrigido.png) |
| #5 | ![](etapa6/04-pr-5-subida-falhando.png) | ![](etapa6/05-pr-5-subida-corrigida.png) |

Execuções dos PRs de refatoração, todas aprovadas antes do merge:

![PR #7](etapa6/06-pr-7.png)
![PR #8](etapa6/07-pr-8.png)
![PR #9](etapa6/08-pr-9.png)
![PR #10](etapa6/09-pr-10.png)
![PR #11](etapa6/10-pr-11.png)
![PR #13](etapa6/11-pr-13.png)

## 7. Nova análise estática e comparação

| | Antes (v1.0.0) | Depois (`fd33ecd`) |
|---|---:|---:|
| Problemas em aberto | 16 | **2** (−88%) |
| Confiabilidade | 7 | **0** |
| Manutenibilidade | 4 | **0** |
| Dívida técnica | 35 min | **0** |
| Quality gate | não calculado | **aprovado** |

Os 2 problemas restantes são avisos de CSRF (S4502), que não se aplicam a APIs sem cookie de sessão; a explicação está no documento. Comparação completa: [etapa7-comparacao-analise-estatica.md](../etapa7-comparacao-analise-estatica.md).

![Gráfico: problemas no SonarCloud](etapa7/grafico-problemas-sonar.png)
![Gráfico: testes](etapa7/grafico-testes.png)
![SonarCloud depois: resumo](etapa7/01-sonar-resumo-depois.png)
![SonarCloud depois: visão geral](etapa7/02-sonar-visao-geral-depois.png)
![SonarCloud depois: problemas restantes](etapa7/03-sonar-problemas-abertos.png)

## 8. Tag 2.0.0

A tag anotada `v2.0.0` foi criada no commit `da5c6aa` (merge do PR #15) depois que o pipeline da `main` passou nesse commit. O envio da tag disparou o pipeline, que repetiu os testes e a subida e publicou as imagens `sipro-questoes`, `sipro-correcao` e `sipro-frontend` com as tags `2.0.0` e `2.0` no GitHub Container Registry.

![Tags v1.0.0 e v2.0.0](etapa8/01-tags.png)
![Pipeline disparado pela tag v2.0.0](etapa8/02-pipeline-da-tag-v2.png)
