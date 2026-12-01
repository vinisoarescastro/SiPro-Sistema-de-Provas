"""API de questões: CORS, concorrência, persistência atômica, arquivo temporário e robustez."""
import json
import os
import threading

import pytest

ORIGEM_FRONT = "http://localhost:3000"


# ── CORS ──────────────────────────────────────────────────────

def test_cors_resposta_inclui_cabecalho_para_o_frontend(client):
    resp = client.get("/questoes", headers={"Origin": ORIGEM_FRONT})
    assert resp.headers.get("Access-Control-Allow-Origin") in ("*", ORIGEM_FRONT)


def test_cors_preflight_do_post_json(client):
    resp = client.options("/questoes", headers={
        "Origin": ORIGEM_FRONT,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert resp.status_code in (200, 204)
    assert resp.headers.get("Access-Control-Allow-Origin") in ("*", ORIGEM_FRONT)
    assert "POST" in resp.headers.get("Access-Control-Allow-Methods", "")
    assert "content-type" in resp.headers.get("Access-Control-Allow-Headers", "").lower()


def test_cors_preflight_do_delete(client):
    resp = client.options("/questoes/abc", headers={
        "Origin": ORIGEM_FRONT,
        "Access-Control-Request-Method": "DELETE",
    })
    assert resp.status_code in (200, 204)
    assert "DELETE" in resp.headers.get("Access-Control-Allow-Methods", "")


def test_cors_tambem_vale_para_gerar_prova(client):
    resp = client.options("/gerar-prova", headers={
        "Origin": ORIGEM_FRONT,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert resp.headers.get("Access-Control-Allow-Origin") in ("*", ORIGEM_FRONT)


# ── Concorrência e persistência ───────────────────────────────

def test_cadastros_sequenciais_persistem_todos_com_ids_unicos(client, data_file, payload_me):
    ids = {client.post("/questoes", json=payload_me).get_json()["id"] for _ in range(25)}
    assert len(ids) == 25
    assert len(json.loads(data_file.read_text(encoding="utf-8"))) == 25


@pytest.mark.xfail(strict=True, reason=(
    "BUG (condição de corrida): cadastrar() faz ler-modificar-gravar em questoes.json sem "
    "trava. Duas requisições simultâneas leem a mesma lista e a última gravação apaga a "
    "primeira (lost update). Correção sugerida: threading.Lock em torno de _load/_save, ou "
    "gravação atômica + banco de dados."))
def test_cadastros_simultaneos_nao_perdem_dados(questoes_module, client, data_file, payload_me,
                                                monkeypatch):
    # Força o entrelaçamento: as duas threads só seguem depois que ambas leram o arquivo.
    barreira = threading.Barrier(2, timeout=2)
    original = questoes_module._load

    def _load_sincronizado():
        dados = original()
        try:
            barreira.wait()
        except threading.BrokenBarrierError:
            pass  # com uma trava, a 2ª thread só lê depois da 1ª: a barreira estoura e segue
        return dados

    monkeypatch.setattr(questoes_module, "_load", _load_sincronizado)
    status = []

    def _cadastrar(i):
        cliente = questoes_module.app.test_client()
        resp = cliente.post("/questoes", json=dict(payload_me, enunciado=f"Questão {i}"))
        status.append(resp.status_code)

    threads = [threading.Thread(target=_cadastrar, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=15)

    assert sorted(status) == [201, 201]
    assert len(json.loads(data_file.read_text(encoding="utf-8"))) == 2


@pytest.mark.xfail(strict=True, reason=(
    "BUG: _save abre o arquivo com 'w' (trunca) e escreve em seguida. Se a serialização "
    "falhar no meio, questoes.json fica corrompido e TODAS as questões são perdidas. "
    "Correção sugerida: escrever em arquivo temporário e os.replace()."))
def test_save_com_falha_nao_corrompe_o_arquivo_existente(questoes_module, data_file, seed):
    originais = [{"id": "1", "enunciado": "Questão original"}]
    seed(originais)

    with pytest.raises(TypeError):
        questoes_module._save([{"id": "2", "invalido": object()}])

    assert questoes_module._load() == originais


# ── Arquivo temporário do /gerar-prova ────────────────────────

@pytest.mark.xfail(strict=True, reason=(
    "BUG: _gerar_pdf cria o PDF com NamedTemporaryFile(delete=False) e nada o remove depois "
    "do envio. Cada chamada a /gerar-prova deixa um arquivo no diretório temporário. "
    "Correção sugerida: response.call_on_close(lambda: os.remove(arquivo))."))
def test_gerar_prova_remove_o_arquivo_temporario(client, pdfs_temporarios, prova_completa):
    resp = client.post("/gerar-prova", json=prova_completa)

    assert resp.status_code == 200
    assert resp.mimetype == "application/pdf"
    assert resp.data.startswith(b"%PDF")
    resp.close()  # termina a resposta (dispara os callbacks de fechamento)

    assert len(pdfs_temporarios) == 1
    assert not os.path.exists(pdfs_temporarios[0])


# ── Robustez: payloads de tipo errado não podem virar HTTP 500 ─

PAYLOADS_COM_TIPO_ERRADO = [
    pytest.param([{"enunciado": "x"}], id="corpo-e-uma-lista"),
    pytest.param("texto solto", id="corpo-e-uma-string"),
    pytest.param(
        {"enunciado": 123, "tipo": "verdadeiro_falso", "gabarito": True, "disciplina": "X"},
        id="enunciado-numerico"),
    pytest.param(
        {"enunciado": "x", "tipo": "verdadeiro_falso", "gabarito": True, "disciplina": ["X"]},
        id="disciplina-lista"),
    pytest.param(
        {"enunciado": "x", "tipo": "multipla_escolha", "alternativas": None, "gabarito": 0,
         "disciplina": "d"}, id="alternativas-nulas"),
    pytest.param(
        {"enunciado": "x", "tipo": "multipla_escolha", "alternativas": "abc", "gabarito": 0,
         "disciplina": "d"}, id="alternativas-string"),
    pytest.param(
        {"enunciado": "x", "tipo": "multipla_escolha", "alternativas": [None, {"texto": "b"}],
         "gabarito": 0, "disciplina": "d"}, id="alternativa-nula"),
]


@pytest.mark.xfail(strict=True, reason=(
    "BUG: _validate assume os tipos corretos; entradas malformadas levantam "
    "AttributeError/TypeError e a API responde 500 em vez de 400/422."))
@pytest.mark.parametrize("corpo", PAYLOADS_COM_TIPO_ERRADO)
def test_cadastrar_com_tipos_errados_retorna_erro_de_cliente(client, data_file, corpo):
    resp = client.post("/questoes", json=corpo)
    assert resp.status_code in (400, 422)
    assert not data_file.exists()


@pytest.mark.xfail(strict=True, reason=(
    "BUG: 'gabarito' booleano é aceito como índice em múltipla escolha (True == 1) e "
    "inteiros 0/1 são aceitos em verdadeiro/falso (1 == True)."))
@pytest.mark.parametrize("corpo", [
    pytest.param({"enunciado": "x", "tipo": "multipla_escolha", "gabarito": True,
                  "alternativas": [{"texto": "a"}, {"texto": "b"}, {"texto": "c"}],
                  "disciplina": "d"}, id="me-com-gabarito-booleano"),
    pytest.param({"enunciado": "x", "tipo": "verdadeiro_falso", "gabarito": 1,
                  "disciplina": "d"}, id="vf-com-gabarito-inteiro"),
])
def test_gabarito_com_tipo_incorreto_e_rejeitado(client, corpo):
    assert client.post("/questoes", json=corpo).status_code == 422


@pytest.mark.xfail(strict=True, reason=(
    "BUG: /gerar-prova captura qualquer exceção e responde 500, inclusive para corpo JSON "
    "de tipo errado (lista). O correto é 400/422."))
def test_gerar_prova_com_corpo_de_tipo_errado_retorna_erro_de_cliente(client):
    resp = client.post("/gerar-prova", json=[1, 2, 3])
    assert resp.status_code in (400, 422)


def test_metodo_nao_permitido_retorna_405(client):
    assert client.patch("/questoes").status_code == 405


def test_listagem_responde_json(client):
    resp = client.get("/questoes")
    assert resp.mimetype == "application/json"
