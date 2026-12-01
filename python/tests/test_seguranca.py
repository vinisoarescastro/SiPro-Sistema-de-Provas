"""Testes de segurança do backend.

Vários testes aqui são xfail(strict=True): descrevem o comportamento SEGURO esperado e
falham hoje porque a falha existe. Quando a correção for feita o teste passa a "XPASS" e o
modo strict derruba a suíte, lembrando de remover o marcador xfail.
"""
import os
import tempfile

import pytest

from caminhos import CORRECAO_APP, LOGIN_TSX, QUESTOES_APP

pytestmark = pytest.mark.seguranca

ORIGEM_FRONT = "http://localhost:3000"
ORIGEM_ESTRANHA = "https://site-malicioso.example"


# ── Autenticação e autorização ────────────────────────────────

@pytest.mark.xfail(strict=True, reason=(
    "FALHA DE SEGURANÇA: nenhum endpoint exige autenticação. A tela de login do frontend é "
    "apenas visual: qualquer pessoa na rede pode listar, criar e apagar questões."))
@pytest.mark.parametrize("metodo, caminho, corpo", [
    pytest.param("get", "/questoes", None, id="listar"),
    pytest.param("post", "/questoes", {"enunciado": "x"}, id="cadastrar"),
    pytest.param("put", "/questoes/abc", {"enunciado": "x"}, id="editar"),
    pytest.param("delete", "/questoes/abc", None, id="excluir"),
    pytest.param("post", "/gerar-prova", {"titulo": "x", "questoes": []}, id="gerar-prova"),
])
def test_endpoints_exigem_autenticacao(client, pdfs_temporarios, metodo, caminho, corpo):
    resp = getattr(client, metodo)(caminho, json=corpo) if corpo else getattr(client, metodo)(caminho)
    assert resp.status_code in (401, 403)


@pytest.mark.xfail(strict=True, reason=(
    "FALHA DE SEGURANÇA: o login compara CPF e senha fixos dentro do código do frontend "
    "(visíveis a qualquer um no bundle JavaScript). A validação deve ser feita no servidor."))
def test_login_nao_tem_credenciais_fixas_no_codigo():
    with open(LOGIN_TSX, encoding="utf-8") as f:
        codigo = f.read()
    assert "12345678900" not in codigo
    assert "'12345678'" not in codigo


# ── CORS, limites e modo debug ────────────────────────────────

@pytest.mark.xfail(strict=True, reason=(
    "RISCO: CORS(app) sem configuração libera qualquer origem ('*'). "
    "Restrinja a origens conhecidas, por exemplo CORS(app, origins=['http://localhost:3000'])."))
def test_cors_nao_libera_origens_desconhecidas(client):
    resp = client.get("/questoes", headers={"Origin": ORIGEM_ESTRANHA})
    permitido = resp.headers.get("Access-Control-Allow-Origin")
    assert permitido not in ("*", ORIGEM_ESTRANHA)


def test_cors_continua_permitindo_o_frontend_legitimo(client):
    resp = client.get("/questoes", headers={"Origin": ORIGEM_FRONT})
    assert resp.headers.get("Access-Control-Allow-Origin") in ("*", ORIGEM_FRONT)


@pytest.mark.xfail(strict=True, reason=(
    "RISCO: sem MAX_CONTENT_LENGTH a API aceita corpos de qualquer tamanho (negação de "
    "serviço por memória/disco). Defina app.config['MAX_CONTENT_LENGTH']."))
def test_api_de_questoes_limita_tamanho_do_corpo(questoes_module):
    assert questoes_module.app.config.get("MAX_CONTENT_LENGTH")


@pytest.mark.xfail(strict=True, reason=(
    "RISCO: /processar decodifica imagens base64 sem limite de tamanho. "
    "Defina app.config['MAX_CONTENT_LENGTH']."))
def test_api_de_correcao_limita_tamanho_do_corpo(correcao_module):
    assert correcao_module.app.config.get("MAX_CONTENT_LENGTH")


@pytest.mark.xfail(strict=True, reason=(
    "RISCO: app.run(debug=True) habilita o depurador interativo do Werkzeug, que permite "
    "execução remota de código se o servidor for exposto. Use debug só via variável de ambiente."))
@pytest.mark.parametrize("caminho", [QUESTOES_APP, CORRECAO_APP], ids=["questoes", "correcao"])
def test_servidor_nao_inicia_com_debug_fixo(caminho):
    with open(caminho, encoding="utf-8") as f:
        assert "debug=True" not in f.read()


# ── Path traversal e nome de arquivo ──────────────────────────

@pytest.mark.xfail(strict=True, reason=(
    "FALHA: o título da prova vira o nome do arquivo no cabeçalho Content-Disposition sem "
    "sanitização ('../../etc/passwd.pdf'). Use werkzeug.utils.secure_filename."))
def test_titulo_com_path_traversal_nao_vaza_para_o_nome_do_arquivo(client, pdfs_temporarios):
    resp = client.post("/gerar-prova", json={"titulo": "../../etc/passwd", "questoes": []})
    assert resp.status_code == 200
    cabecalho = resp.headers["Content-Disposition"]
    assert "/" not in cabecalho and "\\" not in cabecalho and ".." not in cabecalho


def test_arquivo_enviado_e_sempre_o_pdf_gerado_pelo_servidor(client, pdfs_temporarios):
    # campos extras que tentam apontar para outro arquivo são ignorados
    corpo = {"titulo": "x", "questoes": [], "arquivo": "/etc/passwd", "caminho": "C:\\Windows\\win.ini"}
    resp = client.post("/gerar-prova", json=corpo)
    assert resp.status_code == 200
    assert resp.data.startswith(b"%PDF")
    assert b"root:" not in resp.data
    assert os.path.abspath(pdfs_temporarios[0]).startswith(os.path.abspath(tempfile.gettempdir()))


# ── Injeção e conteúdo malicioso ──────────────────────────────

def test_conteudo_html_e_armazenado_como_texto_e_servido_como_json(client, payload_vf):
    payload_vf["enunciado"] = "<script>alert('xss')</script>"

    criada = client.post("/questoes", json=payload_vf).get_json()
    resp = client.get(f"/questoes/{criada['id']}")

    # a API não sanitiza (isso é papel de quem renderiza), mas nunca serve como HTML
    assert resp.mimetype == "application/json"
    assert resp.get_json()["enunciado"] == "<script>alert('xss')</script>"


@pytest.mark.parametrize("filtro", ["' OR 1=1 --", "x'; DROP TABLE questoes; --", "../../../etc/passwd"])
def test_filtros_com_payload_de_injecao_apenas_nao_encontram_nada(client, payload_me, filtro):
    client.post("/questoes", json=payload_me)

    resp = client.get("/questoes", query_string={"disciplina": filtro})

    assert resp.status_code == 200
    assert resp.get_json() == []


def test_id_com_caracteres_de_path_nao_acessa_arquivos(client):
    assert client.get("/questoes/..%2F..%2Fetc%2Fpasswd").status_code in (404, 308)
    assert client.delete("/questoes/..%2F..%2Fetc%2Fpasswd").status_code in (404, 308)
