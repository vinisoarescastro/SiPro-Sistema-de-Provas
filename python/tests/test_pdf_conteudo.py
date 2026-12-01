"""Conteúdo do PDF gerado: golden file, acentos/Unicode, texto longo e quebra de página."""
import io
import os
import re

import pytest

from caminhos import GOLDEN_DIR

pypdf = pytest.importorskip("pypdf")

CABECALHO = "SIPRO - Sistema de Provas - SEDUC-GO"
GOLDEN = os.path.join(GOLDEN_DIR, "pdf", "prova_completa.esperado.txt")


def _paginas(pdf_bytes):
    leitor = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    return [re.sub(r"\s+", " ", p.extract_text()).strip() for p in leitor.pages]


def _gerar(client, corpo):
    resp = client.post("/gerar-prova", json=corpo)
    assert resp.status_code == 200, resp.get_data(as_text=True)
    assert resp.data.startswith(b"%PDF")
    return resp.data


@pytest.fixture(autouse=True)
def _limpar_temporarios(pdfs_temporarios):
    """Garante que nenhum PDF temporário fique no disco depois do teste."""


def _trechos_do_golden():
    with open(GOLDEN, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


# ── Golden file ───────────────────────────────────────────────

def test_pdf_segue_o_golden_file(client, prova_completa):
    texto = " ".join(_paginas(_gerar(client, prova_completa)))

    posicao = 0
    for trecho in _trechos_do_golden():
        achado = texto.find(trecho, posicao)
        assert achado >= 0, f"trecho ausente ou fora de ordem: {trecho!r}\n\nTEXTO:\n{texto}"
        posicao = achado + len(trecho)


def test_alternativa_vazia_e_omitida_mas_mantem_a_letra_original(client, prova_completa):
    # alternativas ["3", "4", "", "5"] → a, b, (pula c), d
    texto = " ".join(_paginas(_gerar(client, prova_completa)))
    assert "c) " not in texto
    assert "d) 5" in texto


# ── Acentos e Unicode ─────────────────────────────────────────

def test_acentos_do_portugues_sao_preservados(client):
    titulo = "Educação Física: avaliação de ângulos e êxodo"
    texto = " ".join(_paginas(_gerar(client, {"titulo": titulo, "questoes": []})))
    assert titulo in texto


@pytest.mark.xfail(strict=True, reason=(
    "BUG: a fonte padrão (Arial/Helvetica) só aceita Latin-1. Caracteres como o travessão "
    "(—, que o próprio placeholder do formulário sugere), aspas curvas e emojis fazem o "
    "fpdf levantar UnicodeEncodeError e a API responde 500. "
    "Correção sugerida: fpdf2 com fonte TrueType (DejaVu) ou normalizar o texto."))
@pytest.mark.parametrize("titulo", [
    "Avaliação de Matemática — 1º Bimestre",
    "Prova “bimestral” de História",
    "Prova de Redação 🙂",
    "日本語の試験",
])
def test_titulo_com_caracteres_fora_do_latin1_gera_pdf(client, titulo):
    resp = client.post("/gerar-prova", json={"titulo": titulo, "questoes": []})
    assert resp.status_code == 200


# ── Texto longo e quebra de página ────────────────────────────

def test_enunciado_longo_quebra_linhas_e_nao_perde_o_final(client):
    enunciado = ("Leia o texto de apoio com atenção. " * 120) + "FIM-DO-ENUNCIADO"
    paginas = _paginas(_gerar(client, {
        "titulo": "Texto longo",
        "questoes": [{"enunciado": enunciado, "tipo": "dissertativa"}],
    }))
    assert "FIM-DO-ENUNCIADO" in " ".join(paginas)
    assert len(paginas) >= 2  # ~4 mil caracteres não cabem em uma página


def test_palavra_gigante_sem_espacos_nao_derruba_o_pdf(client):
    enunciado = "X" * 800 + "FIM"
    _gerar(client, {"titulo": "Palavra gigante",
                    "questoes": [{"enunciado": enunciado, "tipo": "dissertativa"}]})


def test_muitas_questoes_geram_varias_paginas_com_cabecalho_e_rodape(client):
    questoes = [{"enunciado": f"Questão número {i}", "tipo": "dissertativa"} for i in range(1, 41)]
    paginas = _paginas(_gerar(client, {"titulo": "Longa", "questoes": questoes}))

    assert len(paginas) > 1
    for numero, texto in enumerate(paginas, start=1):
        assert CABECALHO in texto, f"cabeçalho ausente na página {numero}"
        assert f"Página {numero}" in texto, f"rodapé ausente na página {numero}"
    assert "40. Questão número 40" in " ".join(paginas)


def test_prova_sem_questoes_tem_uma_pagina_com_titulo(client):
    paginas = _paginas(_gerar(client, {"titulo": "Vazia", "questoes": []}))
    assert len(paginas) == 1
    assert "Vazia" in paginas[0]


def test_sem_titulo_usa_avaliacao_como_padrao(client):
    paginas = _paginas(_gerar(client, {"questoes": []}))
    assert "Avaliação" in paginas[0]


def test_questao_usa_titulo_quando_nao_tem_enunciado(client):
    # _gerar_pdf aceita 'titulo' como alternativa a 'enunciado' (compatibilidade legada)
    paginas = _paginas(_gerar(client, {"titulo": "T", "questoes": [
        {"titulo": "Pergunta pelo campo titulo", "tipo": "dissertativa"}]}))
    assert "1. Pergunta pelo campo titulo" in " ".join(paginas)


@pytest.mark.xfail(strict=True, reason=(
    "BUG: o PDF usa a lista fixa de letras a–e. Uma questão com mais de 5 alternativas causa "
    "IndexError e HTTP 500; o correto seria rejeitar com 422 (a API de questões já limita a 5)."))
def test_mais_de_cinco_alternativas_nao_derruba_o_servidor(client):
    resp = client.post("/gerar-prova", json={"titulo": "x", "questoes": [{
        "enunciado": "q", "tipo": "multipla-escolha", "alternativas": list("abcdef")}]})
    assert resp.status_code in (200, 400, 422)
