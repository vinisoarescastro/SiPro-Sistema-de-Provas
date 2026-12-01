"""Leitura e pontuação do cartão-resposta.

Algoritmo único usado pela API (mainWebcan-web.py) e pelos scripts de webcam
(mainWebcan.py e mainWebcan-stop.py), que antes tinham cada um a sua cópia.
"""

from collections import defaultdict

import cv2

import extrairGabarito as exG

# Pixel com intensidade abaixo deste valor (0 a 255) conta como tinta.
LIMIAR_PIXEL_ESCURO = 70
# Percentual mínimo de tinta para uma bolha contar como marcada.
PREENCHIMENTO_MINIMO_PCT = 15
PONTOS_POR_ACERTO = 6


def binarizar(gabarito):
    """Imagem preto e branco em que a tinta fica branca (255) e o papel, preto."""
    cinza = cv2.cvtColor(gabarito, cv2.COLOR_BGR2GRAY)
    _, binaria = cv2.threshold(cinza, LIMIAR_PIXEL_ESCURO, 255, cv2.THRESH_BINARY_INV)
    return binaria


def percentual_preenchido(binaria, campo):
    """Percentual de pixels com tinta dentro do retângulo (x, y, largura, altura)."""
    x, y, w, h = map(int, campo)
    recorte = binaria[y:y + h, x:x + w]
    return round(cv2.countNonZero(recorte) / recorte.size * 100, 2)


def indices_marcados(binaria, campos):
    """Índices dos campos com preenchimento suficiente para contar como marcados."""
    return [
        i for i, campo in enumerate(campos)
        if percentual_preenchido(binaria, campo) >= PREENCHIMENTO_MINIMO_PCT
    ]


def questao_do_rotulo(rotulo):
    """Número da questão de um rótulo de bolha: "2-B" -> "2"."""
    return rotulo.split("-", 1)[0]


def pontuar(respostas_lidas, respostas_corretas):
    """Devolve (acertos, erros, pontuacao) comparando questão a questão.

    Uma questão só é acerto quando a única bolha marcada nela é a correta.
    Questão em branco ou com mais de uma marcação conta como erro, sem
    afetar a correção das outras questões.
    """
    marcadas_por_questao = defaultdict(list)
    for rotulo in respostas_lidas:
        marcadas_por_questao[questao_do_rotulo(rotulo)].append(rotulo)

    acertos = sum(1 for correta in respostas_corretas
                  if marcadas_por_questao[questao_do_rotulo(correta)] == [correta])
    erros = len(respostas_corretas) - acertos
    return acertos, erros, acertos * PONTOS_POR_ACERTO


def corrigir(imagem, campos, rotulos, respostas_corretas):
    """Corrige a foto de um cartão-resposta e devolve o resultado para a API."""
    gabarito, _ = exG.extrairMaiorCtn(imagem)
    binaria = binarizar(gabarito)
    respostas_lidas = [rotulos[i] for i in indices_marcados(binaria, campos)]
    acertos, erros, pontuacao = pontuar(respostas_lidas, respostas_corretas)
    return {
        "respostas_lidas": respostas_lidas,
        "acertos": acertos,
        "erros": erros,
        "pontuacao": pontuacao,
    }
