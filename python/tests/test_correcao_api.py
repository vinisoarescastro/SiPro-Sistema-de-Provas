"""Integração da API de correção (mainWebcan-web.py, porta 5000) com o test_client."""
import base64

import pytest

cv2 = pytest.importorskip("cv2")

from caminhos import PYTHON_DIR, REPO_ROOT  # noqa: E402

ORIGEM_FRONT = "http://localhost:3000"


def _data_url(imagem_bgr):
    """Formato que o backend decodifica hoje: 'data:image/png;base64,<dados>'."""
    ok, buf = cv2.imencode(".png", imagem_bgr)
    assert ok
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode()


@pytest.fixture
def na_raiz_do_repo(monkeypatch):
    monkeypatch.chdir(REPO_ROOT)


def test_processar_gabarito_perfeito_retorna_200(correcao_client, na_raiz_do_repo, gerador_gabarito):
    corpo = {"imagem": _data_url(gerador_gabarito.desenhar(gerador_gabarito.CORRETAS))}

    resp = correcao_client.post("/processar", json=corpo)

    assert resp.status_code == 200
    dados = resp.get_json()
    assert (dados["acertos"], dados["erros"], dados["pontuacao"]) == (5, 0, 30)
    assert dados["respostas_lidas"] == gerador_gabarito.CORRETAS


def test_processar_gabarito_parcial(correcao_client, na_raiz_do_repo, gerador_gabarito):
    img = gerador_gabarito.desenhar(["1-C", "2-A", "3-D", "4-B", "5-C"])
    resp = correcao_client.post("/processar", json={"imagem": _data_url(img)})
    assert resp.status_code == 200
    assert resp.get_json()["acertos"] == 3


def test_imagem_corrompida_retorna_500_com_mensagem(correcao_client, na_raiz_do_repo):
    lixo = "data:image/png;base64," + base64.b64encode(b"isto nao e uma imagem").decode()
    resp = correcao_client.post("/processar", json={"imagem": lixo})
    assert resp.status_code == 500
    assert "erro" in resp.get_json()


@pytest.mark.xfail(strict=True, reason=(
    "BUG: com o servidor iniciado como no start.bat (cwd = python/) todas as chamadas "
    "retornam 500 'No such file or directory: python/campos.pkl'."))
def test_processar_funciona_quando_iniciado_de_dentro_de_python(
        correcao_client, monkeypatch, gerador_gabarito):
    monkeypatch.chdir(PYTHON_DIR)
    corpo = {"imagem": _data_url(gerador_gabarito.desenhar(gerador_gabarito.CORRETAS))}
    assert correcao_client.post("/processar", json=corpo).status_code == 200


@pytest.mark.xfail(strict=True, reason=(
    "BUG: request.json com JSON malformado levanta BadRequest, que o except genérico "
    "transforma em 500. O correto é 400."))
def test_json_malformado_retorna_400(correcao_client):
    resp = correcao_client.post("/processar", data="{nao e json", content_type="application/json")
    assert resp.status_code == 400


@pytest.mark.xfail(strict=True, reason=(
    "BUG: campo 'imagem' ausente gera AttributeError ('NoneType' ... 'split') e HTTP 500; "
    "o correto é 400/422."))
def test_sem_campo_imagem_retorna_erro_de_cliente(correcao_client):
    resp = correcao_client.post("/processar", json={})
    assert resp.status_code in (400, 422)


@pytest.mark.xfail(strict=True, reason=(
    "BUG: foto sem nenhum gabarito (parede, mesa vazia) gera ValueError em max() e HTTP 500. "
    "Deveria ser um erro de cliente com mensagem amigável."))
def test_imagem_sem_gabarito_retorna_erro_de_cliente(correcao_client, na_raiz_do_repo):
    import numpy as np
    branca = np.full((300, 300, 3), 255, np.uint8)
    resp = correcao_client.post("/processar", json={"imagem": _data_url(branca)})
    assert resp.status_code in (400, 422)


@pytest.mark.xfail(strict=True, reason=(
    "BUG: mainWebcan-web.py não usa flask-cors. O frontend (localhost:3000) chama a API em "
    "127.0.0.1:5000, então o navegador bloqueia a resposta por CORS."))
def test_cors_permite_a_origem_do_frontend(correcao_client):
    resp = correcao_client.post("/processar", json={}, headers={"Origin": ORIGEM_FRONT})
    assert resp.headers.get("Access-Control-Allow-Origin") in ("*", ORIGEM_FRONT)


@pytest.mark.xfail(strict=True, reason="BUG: sem CORS o preflight (OPTIONS) do POST JSON falha.")
def test_cors_preflight_do_post_json(correcao_client):
    resp = correcao_client.options("/processar", headers={
        "Origin": ORIGEM_FRONT,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert resp.headers.get("Access-Control-Allow-Origin") in ("*", ORIGEM_FRONT)
