# Relatório do Projeto Final

**Universidade Federal de Goiás, Instituto de Informática**\
**Disciplina:** Implantação e Entrega de Software, 2026/2\
**Curso:** Engenharia de Software\
**Professora:** Sofia Costa Paiva\
**Integrantes:** Vinícius Soares, Amanda Souza e Ronald\
**Repositório:** <https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas>\
**Data:** 1º de dezembro de 2026

## 1. Introdução

O projeto escolhido foi o SIPRO, Sistema de Provas desenvolvido para a SEDUC-GO. O sistema permite cadastrar questões, montar avaliações, gerar a prova em PDF e corrigir cartões-resposta automaticamente a partir de uma foto. A versão de partida é composta por um frontend em React e duas APIs em Python com Flask, sendo uma delas responsável pela correção por visão computacional com OpenCV.

![Arquitetura do SIPRO](diagramas/01-arquitetura.png)

Este relatório resume os oito passos solicitados no enunciado. As evidências completas (prints, tabelas e gráficos) estão reunidas em [`docs/evidencias/`](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/blob/main/docs/evidencias/README.md), e cada passo tem também um documento próprio na pasta `docs/`.

## 2. Disponibilização do projeto e versão 1.0.0

O projeto foi publicado em repositório público no GitHub, com acesso para a professora. A tag `v1.0.0` marca o commit `2d082a5`, que corresponde à primeira versão em React e Flask, anterior a qualquer alteração feita na disciplina.

## 3. Leitura de código e dívida técnica

Aplicamos a técnica de Abstração Passo a Passo (*Stepwise Abstraction*, Linger, Mills e Witt) sobre a correção automática de gabaritos, escolhida por ser o ponto do sistema em que um erro afeta diretamente a nota do aluno. A técnica consiste em dividir o código em blocos pequenos, descrever o que cada bloco efetivamente faz, compor essas descrições até obter a função completa e compará-la com o comportamento esperado.

O fluxo analisado, desde a foto até a pontuação, é o seguinte:

![Fluxo da correção automática](diagramas/03-fluxo-correcao.png)

A leitura identificou 13 itens de dívida técnica. Os mais graves foram confirmados executando o código:

1. A pontuação comparava as respostas por posição em uma lista, e não por questão. Uma questão deixada em branco deslocava todas as seguintes, e o aluno recebia 1 acerto em vez de 4.
2. A correção pela interface web não funcionava na versão 1.0.0, por duas falhas independentes: o formato da imagem enviado pelo frontend era diferente do esperado pelo backend, e os arquivos de configuração eram procurados em um caminho que não existia quando o sistema era iniciado pelo script oficial.
3. Uma foto sem cartão-resposta provocava erro interno no servidor.
4. O algoritmo estava copiado em três arquivos, com números sem nome e tratamento de erros genérico.

Dos 13 itens, a análise estática apontou apenas um. Isso mostra que as duas técnicas se complementam: a análise estática cobre todo o código rapidamente, enquanto a leitura encontra erros de lógica e de integração que exigem entender a intenção do código. Detalhes em [`etapa2-leitura-de-codigo.md`](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/blob/main/docs/etapa2-leitura-de-codigo.md).

## 4. Análise estática do estado inicial

Utilizamos o SonarQube Cloud. Na versão 1.0.0, a ferramenta apontou 16 problemas: 9 de segurança (nota D), 7 de confiabilidade e 4 de manutenibilidade, além de 35 minutos de dívida técnica estimada. Os principais eram a proteção contra CSRF desativada, o CORS liberado para qualquer origem, o modo de depuração do Flask ativo e elementos de interface sem semântica de acessibilidade.

![SonarCloud na versão 1.0.0](evidencias/etapa3/01-sonar-resumo-antes-24-11.png)

## 5. Pipeline de CI/CD

O pipeline foi implementado no GitHub Actions e é executado a cada pull request e a cada commit na branch principal. A sequência é organizada em três estágios, cada um dependente do sucesso do anterior:

1. **Testes**, executados em paralelo por serem independentes: lint, verificação de tipos e testes do backend (em Python 3.10 e 3.12), do frontend e de ponta a ponta com navegador real. As verificações mais rápidas vêm primeiro em cada job, para que erros simples interrompam o processo cedo.
2. **Subida da aplicação**: os três serviços são construídos em imagens Docker e iniciados com Docker Compose, e um teste de fumaça confirma que a aplicação responde. Esse estágio detecta falhas que os testes não alcançam, como dependências ausentes na imagem ou servidor que não inicia.
3. **Publicação**: apenas em commits na branch principal e em tags de versão, as imagens são publicadas no GitHub Container Registry, identificadas pelo commit e pela versão.

![Pipeline de CI/CD](diagramas/04-pipeline.png)

O método adotado foi a Entrega Contínua. Toda mudança aprovada gera automaticamente uma versão pronta para produção, mas a decisão de colocá-la no ar é humana, com dois comandos (`docker compose pull` e `docker compose up -d`). Optamos por esse método por se tratar de um sistema usado em contexto escolar, em que a atualização durante um período de provas deve ser evitada, e porque a correção automática ainda tinha defeitos conhecidos no início do trabalho. A passagem para Implantação Contínua exige apenas um job adicional após a publicação. Detalhes em [`etapa4-pipeline-cicd.md`](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/blob/main/docs/etapa4-pipeline-cicd.md).

![Pipeline completo na branch principal](evidencias/etapa4/01-pipeline-main-completo.png)

## 6. Refatorações

Cada refatoração foi entregue em um pull request próprio, com a técnica identificada no título e uma comparação entre antes e depois na descrição. As técnicas seguem o catálogo de Martin Fowler.

| PR | Técnica | Resultado |
|---|---|---|
| #7 | Extract Function, Replace Magic Literal | Algoritmo de correção unificado em um único módulo, com constantes nomeadas |
| #8 | Substitute Algorithm | Pontuação calculada por questão; questão em branco não afeta mais as demais |
| #9 | Replace Exception with Precheck, Parameterize Function | Validação da entrada, erros do usuário tratados com mensagens claras e correção pela interface web funcionando |
| #10 | Remove Dead Code | Remoção do gerador de provas legado, que não era utilizado |
| #11 | Replace Element with Semantic Element | Menu e formulários acessíveis por teclado e leitores de tela |
| #13 | Replace Magic Literal, configuração por ambiente | CORS restrito, depuração desativada e limite de tamanho na API de questões |

Os testes existentes foram mantidos durante as refatorações. Os testes que documentavam defeitos conhecidos passaram a ser aprovados à medida que cada defeito foi corrigido.

## 7. Execução do pipeline a cada pull request

Todos os pull requests passaram pelo pipeline completo e pela análise do SonarCloud antes do merge. Em dois casos o pipeline impediu a integração de código com problema: no PR #3, a primeira execução falhou por dependências desatualizadas, testes quebrados e reprovação no critério de segurança do SonarCloud; no PR #5, a subida da aplicação falhou no teste de fumaça. Ambos foram corrigidos no próprio pull request antes do merge. Os prints de cada execução estão em [`evidencias/`](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/blob/main/docs/evidencias/README.md#6-pipeline-executado-a-cada-pr).

## 8. Comparação da análise estática

Após todas as alterações, a análise do SonarCloud foi executada novamente sobre o mesmo projeto e com a mesma configuração.

| Métrica | Versão 1.0.0 | Versão 2.0.0 |
|---|---:|---:|
| Problemas em aberto | 16 | 2 |
| Problemas de segurança | 9 | 2 |
| Problemas de confiabilidade | 7 | 0 |
| Problemas de manutenibilidade | 4 | 0 |
| Dívida técnica estimada | 35 min | 0 min |
| Complexidade cognitiva do código de produção | 195 | 176 |
| Testes automatizados do backend | 0 | 153 |
| Defeitos conhecidos documentados nos testes | 43 (na criação dos testes) | 26 |
| Critério de qualidade (quality gate) | não calculado | aprovado |

![Problemas no SonarCloud após cada merge](evidencias/etapa7/grafico-problemas-sonar.png)

![Testes do backend após cada merge](evidencias/etapa7/grafico-testes.png)

A nota de segurança permanece D em razão de dois avisos sobre proteção contra CSRF. Esse tipo de ataque depende de credenciais enviadas automaticamente pelo navegador, como cookies de sessão, e as APIs do SIPRO não utilizam cookies nem sessão. Os avisos não se aplicam ao estado atual do sistema e serão registrados como aceitos no SonarCloud, com essa justificativa. Detalhes em [`etapa7-comparacao-analise-estatica.md`](https://github.com/vinisoarescastro/SiPro-Sistema-de-Provas/blob/main/docs/etapa7-comparacao-analise-estatica.md).

## 9. Versão 2.0.0

A tag `v2.0.0` foi criada no commit `da5c6aa`, depois de o pipeline ser aprovado nesse commit. O envio da tag executou novamente o pipeline, que publicou as três imagens com a versão `2.0.0`.

![Tags do repositório](evidencias/etapa8/01-tags.png)

## 10. Considerações finais

O trabalho levou o SIPRO de uma versão sem testes e com a principal funcionalidade inoperante pela interface web a uma versão com 153 testes de backend, 86 de frontend e 10 de ponta a ponta, pipeline de entrega contínua e 14 dos 16 problemas da análise estática resolvidos. O resultado mais relevante foi a correção dos defeitos de lógica na correção automática, encontrados pela leitura de código e não pela ferramenta de análise estática.

Permanecem como trabalho futuro a substituição do formato `pickle` usado nas posições do cartão-resposta, o suporte a cartões com cinco alternativas, a integração do gabarito da avaliação cadastrada à correção automática e a implementação de autenticação no servidor, que tornará obrigatória a revisão da proteção contra CSRF.

## Referências

BASILI, V. R.; SELBY, R. W. Comparing the effectiveness of software testing strategies. *IEEE Transactions on Software Engineering*, v. SE-13, n. 12, p. 1278-1296, 1987.

FOWLER, M. *Refactoring: improving the design of existing code*. 2. ed. Boston: Addison-Wesley, 2018.

HUMBLE, J.; FARLEY, D. *Continuous Delivery: reliable software releases through build, test, and deployment automation*. Boston: Addison-Wesley, 2010.

LINGER, R. C.; MILLS, H. D.; WITT, B. I. *Structured programming: theory and practice*. Reading: Addison-Wesley, 1979.
