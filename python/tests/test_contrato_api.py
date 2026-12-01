"""Contrato frontend <-> API.

Lê os tipos TypeScript do frontend (sipro-app/src/types/index.ts e a interface Resultado de
CorrecaoAutomatica.tsx) e confere que:
  * o JSON devolvido pelo Flask tem exatamente os campos/tipos/enums declarados no TS;
  * os payloads montados pelas telas são aceitos pela API.
Assim, mudar um lado sem o outro quebra a suíte (contrato dirigido pelo consumidor).
"""
import base64
import re

import pytest
from jsonschema import validate, ValidationError

from caminhos import CORRECAO_TSX, REPO_ROOT, TYPES_TS


# ── Parser mínimo de tipos TS ─────────────────────────────────

def _ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def ts_union(fonte, nome):
    m = re.search(rf"export type {nome}\s*=\s*([^;]+);", fonte)
    assert m, f"tipo {nome} não encontrado"
    return re.findall(r"'([^']+)'", m.group(1))


def ts_interface(fonte, nome):
    m = re.search(rf"(?:export )?interface {nome}\s*\{{(.*?)\n\}}", fonte, re.S)
    assert m, f"interface {nome} não encontrada"
    return {
        campo: tipo.strip()
        for campo, tipo in re.findall(r"^\s*(\w+)\s*:\s*([^;]+);", m.group(1), re.M)
    }


@pytest.fixture(scope="module")
def tipos_ts():
    return _ler(TYPES_TS)


@pytest.fixture(scope="module")
def schema_questao(tipos_ts):
    """JSON Schema da interface Questao, derivado do TypeScript."""
    campos = ts_interface(tipos_ts, "Questao")
    alternativa = ts_interface(tipos_ts, "Alternativa")
    unions = {n: ts_union(tipos_ts, n) for n in ("TipoQuestao", "NivelQuestao")}

    def _tipo(ts):
        if ts == "string":
            return {"type": "string"}
        if ts == "number | boolean":
            return {"type": ["number", "boolean"]}
        if ts in unions:
            return {"type": "string", "enum": unions[ts]}
        if ts == "Alternativa[]":
            return {"type": "array", "items": {
                "type": "object",
                "properties": {k: _tipo(v) for k, v in alternativa.items()},
                "required": list(alternativa),
                "additionalProperties": False,
            }}
        raise AssertionError(f"tipo TS sem mapeamento no teste de contrato: {ts}")

    return {
        "type": "object",
        "properties": {k: _tipo(v) for k, v in campos.items()},
        "required": list(campos),
        "additionalProperties": False,
    }


# ── Payloads exatamente como as telas os montam ───────────────

def payload_tela_me():
    """QuestoesCadastrar.tsx, tipo múltipla escolha (alternativas vazias já filtradas)."""
    return {
        "enunciado": "Quanto é 2 + 2?", "disciplina": "Matemática", "nivel": "medio",
        "tipo": "multipla_escolha",
        "alternativas": [{"texto": "3"}, {"texto": "4"}, {"texto": "5"}],
        "gabarito": 1,
    }


def payload_tela_vf():
    """QuestoesCadastrar.tsx, tipo verdadeiro/falso."""
    return {
        "enunciado": "A Terra é redonda.", "disciplina": "Geografia", "nivel": "facil",
        "tipo": "verdadeiro_falso",
        "alternativas": [{"texto": "Verdadeiro"}, {"texto": "Falso"}],
        "gabarito": True,
    }


# ── Questao: TS == JSON do Flask ──────────────────────────────

def test_interface_questao_tem_os_campos_esperados(tipos_ts):
    assert set(ts_interface(tipos_ts, "Questao")) == {
        "id", "enunciado", "tipo", "alternativas", "gabarito", "disciplina", "nivel"}


@pytest.mark.parametrize("payload", [payload_tela_me, payload_tela_vf], ids=["me", "vf"])
def test_post_retorna_json_no_formato_do_tipo_questao(client, schema_questao, payload):
    resp = client.post("/questoes", json=payload())
    assert resp.status_code == 201
    validate(resp.get_json(), schema_questao)


def test_get_put_e_listagem_seguem_o_mesmo_schema(client, schema_questao):
    criada = client.post("/questoes", json=payload_tela_me()).get_json()

    validate(client.get(f"/questoes/{criada['id']}").get_json(), schema_questao)
    editada = client.put(f"/questoes/{criada['id']}", json=payload_tela_vf()).get_json()
    validate(editada, schema_questao)
    for item in client.get("/questoes").get_json():
        validate(item, schema_questao)


def test_o_schema_realmente_detecta_divergencias(schema_questao):
    # sanidade do próprio teste de contrato: um objeto fora do contrato precisa ser rejeitado
    with pytest.raises(ValidationError):
        validate({"id": "1", "enunciado": "x", "tipo": "dissertativa", "alternativas": [],
                  "gabarito": 0, "disciplina": "d", "nivel": "medio"}, schema_questao)
    with pytest.raises(ValidationError):
        validate({"id": "1"}, schema_questao)


def test_todo_valor_de_tipoquestao_do_ts_e_aceito_pela_api(tipos_ts, questoes_module):
    validos = {
        "multipla_escolha": {"alternativas": [{"texto": "a"}, {"texto": "b"}], "gabarito": 0},
        "verdadeiro_falso": {"gabarito": True},
    }
    declarados = ts_union(tipos_ts, "TipoQuestao")
    assert set(declarados) == set(validos), "TipoQuestao mudou: atualize a API e este teste"
    for tipo in declarados:
        payload = dict(enunciado="e", disciplina="d", tipo=tipo, **validos[tipo])
        assert questoes_module._validate(payload) == [], tipo


@pytest.mark.xfail(strict=True, reason=(
    "BUG de contrato: o TS declara NivelQuestao = 'facil' | 'medio' | 'dificil', mas a API não "
    "valida 'nivel' e aceita qualquer texto, gravando dados que o frontend não sabe exibir."))
def test_nivel_fora_do_enum_do_ts_e_rejeitado(client):
    payload = payload_tela_me()
    payload["nivel"] = "impossivel"
    assert client.post("/questoes", json=payload).status_code == 422


def test_todo_nivel_do_ts_e_aceito_pela_api(client, tipos_ts):
    for nivel in ts_union(tipos_ts, "NivelQuestao"):
        payload = payload_tela_me()
        payload["nivel"] = nivel
        assert client.post("/questoes", json=payload).status_code == 201, nivel


# ── Avaliação: AvaliacoesCriar.tsx -> /gerar-prova ────────────

def test_payload_da_tela_de_avaliacao_gera_pdf(client, pdfs_temporarios):
    corpo = {  # chaves e valores exatamente como handleGerarPdf() monta
        "titulo": "Prova de Matemática", "data": "2026-12-01", "turno": "manha", "descricao": "",
        "questoes": [
            {"tipo": "multipla-escolha", "enunciado": "2+2?", "alternativas": ["3", "4"]},
            {"tipo": "verdadeiro-falso", "enunciado": "A Terra é redonda", "alternativas": []},
            {"tipo": "dissertativa", "enunciado": "Explique", "alternativas": []},
        ],
    }
    resp = client.post("/gerar-prova", json=corpo)
    assert resp.status_code == 200
    assert resp.mimetype == "application/pdf"


def test_tipos_de_questao_da_avaliacao_usam_hifen_e_os_do_banco_usam_underscore(tipos_ts):
    # Documenta a diferença de vocabulário entre os dois modelos; se alguém unificar,
    # este teste avisa para revisar as telas e a API.
    assert "multipla_escolha" in ts_union(tipos_ts, "TipoQuestao")
    fonte = _ler(REPO_ROOT + "/sipro-app/src/pages/avaliacoes/AvaliacoesCriar.tsx")
    assert "'multipla-escolha'" in fonte


@pytest.mark.xfail(strict=True, reason=(
    "BUG de contrato: uma questão do banco (tipo 'multipla_escolha', alternativas como objetos "
    "{texto}) enviada a /gerar-prova não é reconhecida (o PDF espera 'multipla-escolha' com "
    "alternativas em texto), e o PDF sai sem as alternativas."))
def test_questao_do_banco_vira_pdf_com_alternativas(client, pdfs_temporarios):
    import io
    pypdf = pytest.importorskip("pypdf")
    questao = dict(payload_tela_me(), id="1")
    resp = client.post("/gerar-prova", json={"titulo": "Do banco", "questoes": [questao]})
    assert resp.status_code == 200
    texto = " ".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(resp.data)).pages)
    assert "a) 3" in texto


# ── Correção: CorrecaoAutomatica.tsx -> /processar ────────────

def _base64_puro(imagem_bgr):
    import cv2
    ok, buf = cv2.imencode(".jpg", imagem_bgr)
    assert ok
    return base64.b64encode(buf.tobytes()).decode()


def test_resposta_do_processar_tem_os_campos_da_interface_resultado(
        correcao_client, monkeypatch, gerador_gabarito):
    monkeypatch.chdir(REPO_ROOT)
    campos_ts = ts_interface(_ler(CORRECAO_TSX), "Resultado")
    assert set(campos_ts) == {"acertos", "erros", "pontuacao"}

    imagem = "data:image/png;base64," + _base64_puro(gerador_gabarito.desenhar(["1-C"]))
    dados = correcao_client.post("/processar", json={"imagem": imagem}).get_json()

    for campo in campos_ts:
        assert isinstance(dados[campo], (int, float)), campo


@pytest.mark.xfail(strict=True, reason=(
    "BUG de contrato CRÍTICO: o frontend envia só o base64 (faz canvas.toDataURL(...).split(',')[1]), "
    "mas o backend faz imagem.split(',')[1] esperando o prefixo 'data:image/jpeg;base64,'. "
    "Resultado: 'list index out of range' e HTTP 500 em toda correção feita pela tela."))
def test_processar_aceita_o_base64_puro_que_o_frontend_envia(
        correcao_client, monkeypatch, gerador_gabarito):
    monkeypatch.chdir(REPO_ROOT)
    corpo = {"imagem": _base64_puro(gerador_gabarito.desenhar(gerador_gabarito.CORRETAS))}
    resp = correcao_client.post("/processar", json=corpo)
    assert resp.status_code == 200
    assert resp.get_json()["acertos"] == 5
