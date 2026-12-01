"""Testes unitários do módulo compartilhado python/correcao.py."""

import numpy as np
import pytest

correcao = pytest.importorskip("correcao")


def test_percentual_preenchido_conta_os_pixels_de_tinta():
    binaria = np.zeros((10, 10), np.uint8)
    binaria[0:5, 0:10] = 255  # metade de cima com tinta
    assert correcao.percentual_preenchido(binaria, (0, 0, 10, 10)) == 50.0
    assert correcao.percentual_preenchido(binaria, (0, 5, 10, 5)) == 0.0


def test_indices_marcados_respeita_o_preenchimento_minimo():
    binaria = np.zeros((10, 30), np.uint8)
    binaria[0:10, 0:10] = 255   # campo 0: 100%
    binaria[0:1, 10:20] = 255   # campo 1: 10%, abaixo do mínimo
    binaria[0:2, 20:30] = 255   # campo 2: 20%, acima do mínimo
    campos = [(0, 0, 10, 10), (10, 0, 10, 10), (20, 0, 10, 10)]
    assert correcao.indices_marcados(binaria, campos) == [0, 2]


def test_pontuar_vale_pontos_por_acerto():
    acertos, erros, pontuacao = correcao.pontuar(["1-C", "2-A"], ["1-C", "2-B"])
    assert (acertos, erros, pontuacao) == (1, 1, correcao.PONTOS_POR_ACERTO)


CORRETAS = ["1-C", "2-B", "3-D", "4-A", "5-C"]


def test_questao_em_branco_nao_desloca_as_seguintes():
    # Q2 em branco: antes o zip comparava "3-D" com "2-B" e dava 1 acerto
    assert correcao.pontuar(["1-C", "3-D", "4-A", "5-C"], CORRETAS)[:2] == (4, 1)


def test_marcacao_dupla_anula_so_a_propria_questao():
    lidas = ["1-A", "1-C", "2-B", "3-D", "4-A", "5-C"]
    assert correcao.pontuar(lidas, CORRETAS)[:2] == (4, 1)


def test_ordem_das_respostas_lidas_nao_importa():
    assert correcao.pontuar(list(reversed(CORRETAS)), CORRETAS)[:2] == (5, 0)
