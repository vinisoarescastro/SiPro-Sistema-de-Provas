# Etapa 2: Leitura de código e dívida técnica

**Trecho analisado:** correção automática de gabaritos
**Técnica:** Abstração Passo a Passo (*Stepwise Abstraction*)
**Versão analisada:** `main` no commit `6cc2eb1` (tag `v1.0.0` + testes da API de questões)

---

## 1. Por que este trecho

A correção automática é a funcionalidade que diferencia o SIPRO de um simples editor de provas: o professor fotografa o cartão-resposta e o sistema devolve acertos e nota. Um erro aqui afeta diretamente a nota do aluno, sem que ninguém perceba. Por isso escolhemos esse fluxo como ponto crucial.

Arquivos lidos:

| Arquivo | Papel |
|---|---|
| [`python/extrairGabarito.py`](../python/extrairGabarito.py) | Localiza o cartão-resposta na foto e recorta a região (`extrairMaiorCtn`) |
| [`python/mainWebcan-web.py`](../python/mainWebcan-web.py) | API `POST /processar` usada pelo frontend: lê as marcações e calcula a nota |
| [`python/mainWebcan.py`](../python/mainWebcan.py) e [`python/mainWebcan-stop.py`](../python/mainWebcan-stop.py) | Versões de linha de comando (webcam) do mesmo algoritmo |
| [`python/campos.pkl`](../python/campos.pkl) e [`python/resp.pkl`](../python/resp.pkl) | Posição de cada bolha e o rótulo dela (`"1-A"`, `"1-B"`, …) |
| [`sipro-app/src/pages/correcoes/CorrecaoAutomatica.tsx`](../sipro-app/src/pages/correcoes/CorrecaoAutomatica.tsx) | Tela que captura a foto e chama a API |
| [`start.bat`](../start.bat) | Script que sobe as APIs e o frontend |

## 2. A técnica: Abstração Passo a Passo

A Abstração Passo a Passo (Linger, Mills e Witt, 1979; avaliada por Basili e Selby, 1987) é uma técnica de leitura **de baixo para cima**:

1. Dividir o código em **blocos primos**: trechos pequenos com uma única entrada e uma única saída (uma atribuição, um `if`, um laço).
2. Escrever, para cada bloco, uma **abstração**: uma frase que diz *o que* o bloco faz, sem repetir *como*.
3. Juntar as abstrações dos blocos internos para obter a abstração dos blocos maiores, até chegar à **função inteira**.
4. Comparar a abstração final com a **especificação** (o que a função *deveria* fazer). Cada diferença é um defeito ou uma dívida técnica.

A técnica força o leitor a descrever o que o código realmente faz, e não o que o autor pretendia. Isso é útil aqui, porque os comentários do código descrevem a intenção, e é justamente na diferença entre intenção e comportamento que os erros aparecem.

Como o projeto não tem especificação formal da correção, usamos como especificação o comportamento esperado de uma correção de prova:

> **Especificação esperada:** dada a foto de um cartão-resposta preenchido, para cada questão *q*, contar acerto se a alternativa marcada em *q* é a alternativa correta de *q*; questão em branco ou com mais de uma marcação conta como erro. Devolver acertos, erros e nota. Se a foto não contém um cartão-resposta, informar o usuário.

## 3. Aplicação

### 3.1 `extrairMaiorCtn(img)`, em `extrairGabarito.py`

| Bloco | Linhas | Abstração |
|---|---|---|
| E1 | 7 | `imgGray` = foto em tons de cinza |
| E2 | 11–12 | `imgTh` = imagem binária onde bordas e traços escuros viram branco (limiar adaptativo, vizinhança 11, constante 12) |
| E3 | 20–24 | `imgDil` = `imgTh` com traços engrossados em 1 pixel |
| E4 | 29 | `contours` = contornos externos de `imgDil` |
| E5 | 33 | `maiorCtn` = contorno de maior área; **lança `ValueError` se a lista estiver vazia** |
| E6 | 37–47 | recorte do retângulo envolvente de `maiorCtn`, redimensionado para 400×500 sem manter a proporção |

**Abstração da função:** *"Devolve o recorte, esticado para 400×500, do objeto de maior área da foto. Falha com exceção se não houver objeto."*

**Comparação com a especificação:** a especificação pede o *cartão-resposta*, mas a função devolve o *maior objeto*, seja ele qual for (a mesa, uma folha de caderno, a mão do professor). Não há verificação de formato, proporção ou marcas de referência. Quando não há objeto, a exceção não é tratada.

### 3.2 `processar_gabarito(imagem, campos, respostas, respostasCorretas)`, em `mainWebcan-web.py`

| Bloco | Linhas | Abstração |
|---|---|---|
| P1 | 25 | `gabarito` = recorte 400×500 do maior objeto da foto (abstração da seção 3.1) |
| P2 | 26–27 | `imgTh` = pixels mais escuros que 70 (de 255) viram brancos; o resto, preto |
| P3 | 31–35 | `percentual` = % de pixels escuros dentro do retângulo `campos[id]` |
| P4 | 36–37 | se `percentual ≥ 15`, acrescenta o rótulo `respostas[id]` (ex.: `"2-B"`) a `respostas_lidas` |
| P5 (laço) | 29–37 | `respostas_lidas` = **lista dos rótulos de todas as bolhas com 15% ou mais de preenchimento**, na ordem do arquivo `campos.pkl`. Uma questão pode contribuir com 0, 1 ou várias entradas. |
| P6 | 39 | `acertos` = número de **posições** *i* em que `respostas_lidas[i] == respostasCorretas[i]` |
| P7 | 40–41 | `erros` = 5 − `acertos`; `pontuacao` = 6 × `acertos` |

**Abstração da função:** *"Lista as bolhas preenchidas do maior objeto da foto e conta em quantas **posições da lista** o rótulo coincide com o gabarito fixo; nota = 6 por coincidência."*

**Comparação com a especificação:** a especificação compara **questão com questão**, e o código compara **posição da lista com posição da lista**. As duas coisas só coincidem quando *todas* as questões têm *exatamente uma* marcação. Basta uma questão em branco ou com marcação dupla para a lista "deslizar" e todas as questões seguintes serem corrigidas contra o gabarito da questão errada (defeito **DT-01**).

### 3.3 `receber_imagem()`, rota `POST /processar`, em `mainWebcan-web.py`

| Bloco | Linhas | Abstração |
|---|---|---|
| R1 | 54–57 | decodifica `dados["imagem"]` **esperando o formato `data:image/...;base64,<conteúdo>`** (pega o que vem depois da vírgula) |
| R2 | 60 | carrega posições e rótulos de `python/campos.pkl` e `python/resp.pkl`, **relativos ao diretório onde o processo foi iniciado** |
| R3 | 61 | gabarito oficial fixo no código: `["1-C", "2-B", "3-D", "4-A", "5-C"]` |
| R4 | 64–65 | devolve o resultado de `processar_gabarito` |
| R5 | 67–68 | qualquer exceção vira HTTP 500 com a mensagem interna do Python |

**Abstração da função:** *"Recebe uma imagem em data URL, corrige contra um gabarito fixo de 5 questões e devolve o resultado; qualquer falha vira erro 500."*

**Comparação com o resto do sistema:**

- O frontend envia **só o base64, sem o prefixo `data:`** (`canvas.toDataURL(...).split(',')[1]`, em `CorrecaoAutomatica.tsx:73`). Em R1, `split(",")[1]` gera `IndexError`, e toda correção feita pela tela termina em erro 500 (**DT-03**).
- O `start.bat` inicia a API com `cd python && python mainWebcan-web.py`, então o diretório atual já é `python/`, e o caminho `python/campos.pkl` de R2 não existe. Toda chamada termina em erro 500 (**DT-04**).
- O gabarito oficial (R3) não vem das avaliações cadastradas no sistema: a correção automática não conversa com o resto do SIPRO (**DT-05**).

Conclusão da leitura: **na versão 1.0.0, a correção automática não funciona de ponta a ponta pela interface web**, por dois motivos independentes (DT-03 e DT-04). E, mesmo depois de consertados, a nota sai errada sempre que o aluno deixar uma questão em branco ou marcar duas alternativas (DT-01).

## 4. Confirmação dos achados

Executamos os trechos lidos com entradas controladas para confirmar que os defeitos são reais, e não apenas suspeitas da leitura. Saída da execução, com o resultado no formato `(acertos, erros, pontuação)`:

```text
A1 tudo certo           -> (5, 0, 30)
A1 questão 2 em branco  -> (1, 4, 6) (esperado: 4 acertos)
A1 questão 2 marca dupla-> (1, 4, 6) (esperado: 4 acertos)
A2 foto sem gabarito (imagem preta) -> ValueError max() iterable argument is empty
A4 base64 sem prefixo, como o frontend envia -> IndexError: list index out of range
```

Uma suspeita da leitura **não** se confirmou e foi descartada: imagens com canal alfa (RGBA) não quebram a conversão para tons de cinza, porque o OpenCV aceita 4 canais em `COLOR_BGR2GRAY`.

Os testes automatizados adicionados no PR #3 também registram DT-01 a DT-04 como `xfail` (falha esperada), o que dá uma segunda confirmação, independente desta leitura.

## 5. Dívida técnica identificada

Gravidade: **Alta** = produz resultado errado ou impede o uso; **Média** = risco ou custo de manutenção relevante; **Baixa** = qualidade de código.

| ID | Dívida técnica | Onde | Tipo | Gravidade |
|---|---|---|---|---|
| DT-01 | Respostas comparadas por posição da lista (`zip`), não por questão: questão em branco ou com marcação dupla desloca a correção de todas as seguintes | `mainWebcan-web.py:39`; `mainWebcan.py:45-52` | Defeito de lógica | **Alta** |
| DT-02 | Foto sem cartão-resposta gera `ValueError` não tratado (HTTP 500), e qualquer objeto grande é aceito como cartão | `extrairGabarito.py:33` | Defeito / robustez | **Alta** |
| DT-03 | Contrato quebrado entre frontend e backend: o frontend envia base64 puro e o backend exige o prefixo `data:` | `mainWebcan-web.py:56`; `CorrecaoAutomatica.tsx:73` | Defeito de integração | **Alta** |
| DT-04 | Caminho `python/campos.pkl` relativo ao diretório atual, incompatível com o `start.bat` | `mainWebcan-web.py:15-17`; `start.bat` | Defeito de configuração | **Alta** |
| DT-05 | Gabarito oficial fixo no código (`["1-C", …]`), repetido em 3 arquivos e desligado das avaliações cadastradas | `mainWebcan-web.py:61`; `mainWebcan.py:14`; `mainWebcan-stop.py` | Dívida de design | **Alta** |
| DT-06 | Layout do cartão fixo em 5 questões × 4 alternativas (A–D), enquanto o cadastro aceita até 5 alternativas (A–E) | `campos.pkl`, `resp.pkl`; `questoes/app.py:37` | Dívida de design | Média |
| DT-07 | Algoritmo de leitura copiado em 3 arquivos (`mainWebcan.py`, `mainWebcan-stop.py`, `mainWebcan-web.py`): uma correção precisa ser feita três vezes | `python/mainWebcan*.py` | Código duplicado | Média |
| DT-08 | Números mágicos sem nome: limiar `70`, preenchimento `15`%, `6` pontos por acerto, `400×500`, `600×700`, `11`/`12` | `extrairGabarito.py`; `mainWebcan*.py` | Code smell | Média |
| DT-09 | `except Exception` genérico: erros do cliente (JSON inválido, campo ausente, foto sem cartão) viram HTTP 500 e expõem a mensagem interna | `mainWebcan-web.py:67-68` | Tratamento de erros | Média |
| DT-10 | API com `debug=True`, sem CORS para o frontend e sem limite de tamanho de upload | `mainWebcan-web.py:10, 71` | Segurança / configuração | Média |
| DT-11 | Posições das bolhas guardadas em `pickle` (formato binário opaco; `pickle.load` executa código se o arquivo for adulterado) | `mainWebcan-web.py:16-18` | Segurança / manutenibilidade | Média |
| DT-12 | A imagem chega do PIL em RGB, mas o código a trata como BGR (canais vermelho e azul trocados na conversão para cinza) | `mainWebcan-web.py:57`; `extrairGabarito.py:7` | Defeito sutil | Baixa |
| DT-13 | Comentário em toda linha repetindo o código; variáveis sem uso (`hi`, `ret`, `bbox`, `erros`); `id` sobrescreve uma função nativa; mistura de `camelCase` e `snake_case` | `extrairGabarito.py`; `mainWebcan*.py` | Code smell | Baixa |

### O que a análise estática não viu

Dos 13 itens, o SonarCloud (etapa 3) apontou apenas o `debug=True` e a proteção CSRF desativada (parte de DT-10). Os defeitos mais graves (DT-01 a DT-05) são erros de **lógica e de integração entre partes do sistema**, que uma ferramenta de análise estática não tem como saber que estão errados, porque o código é sintaticamente válido e "parece" correto. Isso mostra que as duas técnicas se complementam: a análise estática cobre o código inteiro rapidamente, e a leitura de código encontra o que exige entender a intenção.

## 6. Encaminhamento para a etapa 5 (refatoração)

| Dívida | Refatoração proposta | Técnica (catálogo de Fowler) |
|---|---|---|
| DT-07, DT-08, DT-13 | Unificar o algoritmo num único módulo `correcao.py` usado pelos três scripts, com constantes nomeadas | *Extract Function*, *Replace Magic Literal*, *Remove Dead Code* |
| DT-01 | Agrupar as bolhas lidas por questão antes de comparar com o gabarito | *Substitute Algorithm* |
| DT-02, DT-09 | Validar a entrada e devolver erros 400/422 com mensagem amigável | *Introduce Special Case*, *Replace Exception with Precheck* |
| DT-03, DT-04 | Aceitar base64 com ou sem prefixo; montar caminhos a partir de `__file__` | *Substitute Algorithm*, *Parameterize Function* |
| DT-05 | Receber o gabarito na requisição | *Parameterize Function* |
