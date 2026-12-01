"""Testes unitários de extrairGabarito.extrairMaiorCtn (visão computacional)."""
import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

import extrairGabarito  # noqa: E402  (python/ entra no sys.path via conftest)


@pytest.fixture
def folha(gerador_gabarito):
    return gerador_gabarito.desenhar(["1-C", "2-B", "3-D", "4-A", "5-C"])


def test_recorte_tem_tamanho_fixo_400x500(folha):
    recorte, _ = extrairGabarito.extrairMaiorCtn(folha)
    assert recorte.shape == (500, 400, 3)
    assert recorte.dtype == np.uint8


def test_bbox_localiza_a_moldura_da_folha(folha):
    _, (x, y, w, h) = extrairGabarito.extrairMaiorCtn(folha)
    # moldura desenhada em (100, 100) com 400x500; a dilatação acrescenta alguns pixels
    assert abs(x - 100) <= 5 and abs(y - 100) <= 5
    assert 400 <= w <= 415
    assert 500 <= h <= 515


def test_bbox_acompanha_o_deslocamento_da_folha(gerador_gabarito):
    img = gerador_gabarito.desenhar([], margem=(150, 120))
    _, (x, y, _, _) = extrairGabarito.extrairMaiorCtn(img)
    assert abs(x - 150) <= 5 and abs(y - 120) <= 5


def test_escolhe_o_maior_contorno_e_ignora_objetos_menores(gerador_gabarito):
    img = gerador_gabarito.desenhar([], margem=(100, 100))
    # quadrado preto pequeno fora da moldura (ruído na foto)
    cv2.rectangle(img, (5, 5), (40, 40), (0, 0, 0), 2)
    _, (x, y, w, h) = extrairGabarito.extrairMaiorCtn(img)
    assert (w, h) != (35, 35)
    assert w > 300 and h > 400


def test_bolha_marcada_fica_escura_e_a_vazia_fica_clara_no_recorte(gerador_gabarito):
    campos, rotulos = gerador_gabarito._carregar_campos()
    img = gerador_gabarito.desenhar(["1-C"])
    recorte, _ = extrairGabarito.extrairMaiorCtn(img)
    cinza = cv2.cvtColor(recorte, cv2.COLOR_BGR2GRAY)

    def centro(rotulo):
        x, y, w, h = campos[rotulos.index(rotulo)]
        return int(cinza[y + h // 2, x + w // 2])

    assert centro("1-C") < 60  # marcada
    assert centro("1-A") > 200  # vazia


def test_imagem_sem_contorno_levanta_valueerror():
    # Comportamento atual: max() de lista vazia. A API converte isso em HTTP 500
    # (veja test_correcao_api.py). Se passar a ser tratado, ajuste este teste.
    branca = np.full((300, 300, 3), 255, np.uint8)
    with pytest.raises(ValueError):
        extrairGabarito.extrairMaiorCtn(branca)
