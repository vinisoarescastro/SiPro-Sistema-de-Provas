# Etapa 7: Nova análise estática e comparação

**Ferramenta:** SonarQube Cloud (SonarCloud), a mesma da etapa 3, com a mesma configuração (*quality gate* "Sonar way")

| | Commit | Data | O que contém |
|---|---|---|---|
| **Antes** (etapa 3) | `2d082a5` | 25/11/2026 | Versão 1.0.0, antes de qualquer trabalho da disciplina |
| **Depois** | `0a8bfba` | 01/12/2026 | Testes (PRs #2 e #3), pipeline de CI/CD (#5) e as 5 refatorações (#7 a #11) |

---

## 1. Resumo

| Métrica | Antes | Depois | Variação |
|---|---:|---:|---|
| **Problemas (issues) em aberto** | **16** | **4** | **−75%** |
| Segurança: problemas | 9 | 4 | −5 |
| Segurança: nota | D | D | = (ver seção 4) |
| Confiabilidade: problemas | 7 | **0** | −7 |
| Confiabilidade: nota | A | A | = |
| Manutenibilidade: problemas (*code smells*) | 4 | **0** | −4 |
| Manutenibilidade: nota | A | A | = |
| Dívida técnica (tempo estimado de correção dos *code smells*) | 35 min | **0 min** | −100% |
| Duplicação de código | 1,0% | 1,0% | = |
| Linhas de código | 3.770 | 6.446 | +71% (testes, Docker, pipeline) |
| *Quality gate* | não calculado | **aprovado** | |

Gráfico dos problemas em aberto, por qualidade de software:

```text
               Antes (v1.0.0)                       Depois
Segurança      █████████  9                         ████  4
Confiabilidade ███████  7                           0
Manutenção     ████  4                              0
               ─────────────────                    ─────────
Total          16                                   4
```

## 2. Problemas corrigidos (12 de 16)

| Regra | Problema | Onde | Corrigido por |
|---|---|---|---|
| S6848 (×3) | `<div>` clicável em vez de botão | `Sidebar.tsx` | #11, refatoração de marcação (HTML semântico) |
| S6853 (×3) | `<label>` sem campo associado | `AvaliacoesCriar.tsx` | #11 |
| S9379 | `autoFocus` prejudica a acessibilidade | `Login.tsx` | #11 |
| S5725 | CSS de CDN sem verificação de integridade | `index.html` | #11 (SRI) |
| S4507 | `debug=True` | `mainWebcan-web.py` | #9, Parameterize Function (configuração por ambiente) |
| S4502, S5122, S4507 | CSRF desativado, CORS aberto, `debug=True` | `gerarProvas/app.py` | #10, Remove Dead Code |

Por qualidade de software:

| | Antes | Depois |
|---|---|---|
| Segurança | 9 (3 alta, 2 média, 4 baixa) | 4 (2 alta, 1 média, 1 baixa) |
| Confiabilidade | 7 (7 média) | 0 |
| Manutenibilidade | 4 (4 baixa) | 0 |

## 3. Problemas que continuam abertos (4)

| Regra | Problema | Onde | Situação |
|---|---|---|---|
| S5122 | CORS aberto para qualquer origem | `questoes/app.py:11` | Corrigido no **PR #13** (já mergeado); ainda não reanalisado no Sonar |
| S4507 | `debug=True` | `questoes/app.py:224` | Corrigido no **PR #13** (já mergeado); ainda não reanalisado no Sonar |
| S4502 | "Proteção CSRF desativada" | `questoes/app.py:10` | Ver seção 4 |
| S4502 | "Proteção CSRF desativada" | `mainWebcan-web.py:27` | Ver seção 4 |

## 4. Por que a nota de segurança continua D

A nota de segurança do Sonar é definida pelo problema **mais grave** em aberto, não pela quantidade. Os dois avisos S4502 têm gravidade alta, então a nota continua D mesmo com 5 dos 9 problemas resolvidos.

O S4502 avisa que a aplicação Flask não usa proteção contra CSRF (*Cross-Site Request Forgery*). Esse ataque depende de o navegador enviar **automaticamente** uma credencial, normalmente um cookie de sessão, numa requisição forjada por outro site. As APIs do SIPRO:

- não usam cookies nem sessão (o login atual é só visual, no frontend: uma falha já documentada nos testes de segurança);
- recebem apenas JSON (`Content-Type: application/json`), o que o navegador não permite enviar de outro site sem uma consulta prévia de CORS;
- e, depois do #9 e do #13, só aceitam pedidos CORS da origem do frontend.

Ou seja, hoje **não há credencial que um site malicioso possa reaproveitar**, e o aviso não se aplica. Ativar o `CSRFProtect` do Flask-WTF exigiria um token em todo POST e quebraria o frontend sem ganho real. O encaminhamento correto é:

1. Marcar os dois S4502 no SonarCloud como **"Accepted"** (*Aceito*), com a justificativa acima. Isso tira a nota de D. O registro fica no histórico do Sonar, então é uma decisão documentada, não um problema escondido.
2. Quando o sistema ganhar autenticação de verdade no servidor, reavaliar: se ela usar cookie de sessão, a proteção CSRF passa a ser obrigatória.

(No SonarCloud, se o item aparecer como *Security Hotspot* em vez de *Issue*, o status equivalente é *Safe*. Vale conferir na tela da análise qual dos dois é.)

O PR #13 já foi mergeado. Falta reanalisar a `main` no SonarCloud e tratar os dois avisos; com isso, a projeção é **0 problemas em aberto e nota A nas três qualidades**. Esta seção é uma projeção, não uma medição: os números da seção 1 são do commit `0a8bfba`, anterior ao #13.

## 5. Além do Sonar: testes e dívida técnica da etapa 2

O Sonar mede só uma parte da qualidade. Os defeitos mais graves encontrados na leitura de código (etapa 2) eram de **lógica e de integração**, invisíveis para a análise estática. A evolução deles aparece nos testes:

| | v1.0.0 | Após os testes (#3) | Depois das refatorações |
|---|---:|---:|---:|
| Testes automatizados (backend) | **0** | 130 (129 passam, 1 ignorado no Windows) | **153** passam |
| Testes de frontend + E2E | **0** | 86 + 10 | 86 + 10 |
| Bugs conhecidos documentados (backend `xfail` / frontend `it.fails`) | — | 46 / 5 | **28 / 4** (19 corrigidos) |
| Cobertura de testes (backend / frontend) | — | 98% / 99,6% | **99,7% / 99,6%** |
| Correção pela tela web funciona? | **Não** (DT-03, DT-04) | Não | **Parcial**: a API aceita o que o frontend envia, mas o `<video>` da tela ainda não recebe o stream da câmera |
| Nota com questão em branco (Q2) | **1 acerto** em vez de 4 (DT-01) | 1 acerto | **4 acertos** |

Os números de testes e `xfail` desta tabela foram medidos rodando a suíte no commit do PR #3 (`5e64bfd`) e na `main` depois do PR #14 (`fd33ecd`); os de cobertura da coluna "Depois" são dessa mesma execução. Um `xfail` parametrizado conta uma vez por caso.

Situação das 13 dívidas técnicas da etapa 2:

| Dívida | Situação | Onde |
|---|---|---|
| DT-01 comparação por posição | ✅ Resolvida | #8 |
| DT-02 foto sem cartão → erro 500 | ✅ Resolvida (422 com mensagem) | #9 |
| DT-03 contrato base64 quebrado | ✅ Resolvida | #9 |
| DT-04 caminho relativo ao diretório atual | ✅ Resolvida | #9 |
| DT-05 gabarito fixo no código | 🟡 Parcial: pode vir na requisição, mas a tela ainda não envia | #9 |
| DT-06 cartão fixo com 4 alternativas | ⏳ Aberta | — |
| DT-07 algoritmo copiado em 3 arquivos | ✅ Resolvida | #7 |
| DT-08 números mágicos | ✅ Resolvida | #7 |
| DT-09 `except` genérico vazando mensagem | ✅ Resolvida | #9 |
| DT-10 `debug=True`, CORS, limite de upload | ✅ Resolvida nas duas APIs | #9 (correção), #13 (questões) |
| DT-11 posições em `pickle` | ⏳ Aberta | — |
| DT-12 RGB tratado como BGR | ✅ Resolvida | #9 |
| DT-13 comentários redundantes, variáveis sem uso | ✅ Resolvida | #7 |

## 6. Observações sobre as métricas

- **Linhas de código e complexidade total cresceram** (3.770 → 6.446 linhas; complexidade cognitiva 195 → 237). Não é piora: o Sonar conta também os arquivos de teste, que não existiam na v1.0.0. Separando por tipo de arquivo, no estado "depois":

  | | Linhas de código | Complexidade cognitiva |
  |---|---:|---:|
  | Código de produção | 4.031 | **175** (era 195 na v1.0.0: **−10%**) |
  | Testes | 2.415 | 62 |

  A queda na complexidade do código de produção vem da remoção do código legado (#10) e da divisão da correção em funções pequenas (#7).
- **Duplicação estável em 1,0%**: as mesmas 45 linhas duplicadas do `Sidebar.tsx` que já existiam na v1.0.0 (a montagem repetida dos itens de menu), mais 38 linhas num arquivo de teste (`App.test.tsx`). É uma candidata natural a uma próxima refatoração (*Extract Function* no menu). A cópia do algoritmo de correção em três arquivos, resolvida no #7, não aparecia nessa métrica porque os trechos eram parecidos, mas não idênticos.
- **Cobertura no Sonar** continua "não configurada": a análise automática do SonarCloud não importa relatórios de cobertura. Por isso os números de cobertura vêm do pipeline (artefatos `cobertura-backend` e `cobertura-frontend` de cada execução).
