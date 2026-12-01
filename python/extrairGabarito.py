"""Localiza o cartão-resposta na foto."""

import cv2
import numpy as np

# Limiar adaptativo: tamanho da vizinhança (ímpar) e constante subtraída da média.
VIZINHANCA_LIMIAR = 11
CONSTANTE_LIMIAR = 12
# Tamanho padrão do recorte, o mesmo usado para medir as posições em campos.pkl.
TAMANHO_RECORTE = (400, 500)


class GabaritoNaoEncontrado(ValueError):
    """A foto não tem nenhum objeto que possa ser o cartão-resposta."""


def extrairMaiorCtn(img):
    """Recorta o maior objeto da foto, que se supõe ser o cartão-resposta.

    Devolve o recorte redimensionado para TAMANHO_RECORTE e o retângulo
    [x, y, largura, altura] onde ele estava na foto original.
    """
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bordas = cv2.adaptiveThreshold(cinza, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY_INV, VIZINHANCA_LIMIAR, CONSTANTE_LIMIAR)
    # Engrossa os traços para fechar pequenas falhas no contorno do cartão.
    bordas = cv2.dilate(bordas, np.ones((2, 2), np.uint8))
    contornos, _ = cv2.findContours(bordas, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contornos:
        raise GabaritoNaoEncontrado("nenhum contorno encontrado na imagem")

    maior = max(contornos, key=cv2.contourArea)
    x, y, w, h = cv2.boundingRect(maior)
    recorte = cv2.resize(img[y:y + h, x:x + w], TAMANHO_RECORTE)
    return recorte, [x, y, w, h]
