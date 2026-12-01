"""python/gerarProvas/app.py (versão antiga do gerador de PDF, não usada pelo start.bat).

Se esse módulo for removido do projeto, apague este arquivo junto.
"""
import os
import sys

import pytest

DADOS = {
    "titulo": "Matemática",
    "descricao": "Leia com atenção",
    "data": "2026-12-01",
    "turno": "manhã",
    "questoes": [
        {"titulo": "Quanto é 2 + 2?", "tipo": "multipla-escolha", "alternativas": ["3", "4", "5"]},
        {"titulo": "Explique", "tipo": "dissertativa"},
    ],
}


@pytest.fixture
def sem_logo(gerar_provas_module, monkeypatch):
    """O cabeçalho do módulo legado usa um caminho absoluto de outra máquina; neutraliza a imagem."""
    monkeypatch.setattr(gerar_provas_module.PDF, "image", lambda self, *a, **k: None)


def test_criar_pdf_gera_arquivo_pdf(gerar_provas_module, sem_logo):
    caminho = gerar_provas_module.criar_pdf(DADOS)
    try:
        with open(caminho, "rb") as f:
            assert f.read(4) == b"%PDF"
    finally:
        os.remove(caminho)


@pytest.mark.xfail(strict=True, reason=(
    "BUG: PDF.header() carrega o logo de C:\\Users\\70555119173\\Documents\\GitHub\\sipro\\... "
    "(caminho absoluto da máquina de outra pessoa). Em qualquer outro computador criar_pdf "
    "levanta erro de arquivo inexistente."))
def test_criar_pdf_nao_depende_de_caminho_absoluto_do_logo(gerar_provas_module):
    caminho = gerar_provas_module.criar_pdf(DADOS)
    os.remove(caminho)


def test_criar_pdf_com_chave_ausente_levanta_keyerror(gerar_provas_module, sem_logo):
    # comportamento atual: sem 'descricao' a função quebra (a rota responde 500)
    dados = {k: v for k, v in DADOS.items() if k != "descricao"}
    with pytest.raises(KeyError):
        gerar_provas_module.criar_pdf(dados)


@pytest.mark.skipif(sys.platform == "win32", reason="no Windows o arquivo aberto não pode ser removido")
def test_rota_remove_o_arquivo_temporario_apos_o_envio(gerar_provas_module, sem_logo, monkeypatch):
    criados = []
    original = gerar_provas_module.criar_pdf

    def _espiao(dados):
        caminho = original(dados)
        criados.append(caminho)
        return caminho

    monkeypatch.setattr(gerar_provas_module, "criar_pdf", _espiao)
    resp = gerar_provas_module.app.test_client().post("/gerar-prova", json=DADOS)

    assert resp.status_code == 200
    assert resp.data.startswith(b"%PDF")
    assert criados and not os.path.exists(criados[0])
