import importlib.util
import json
import os
import sys

import pytest

from caminhos import (  # noqa: F401  (reexportados para os testes)
    CORRECAO_APP,
    GERAR_PROVAS_APP,
    GOLDEN_DIR,
    PYTHON_DIR,
    QUESTOES_APP,
    REPO_ROOT,
)

# mainWebcan-web.py faz `import extrairGabarito`, que fica em python/
if PYTHON_DIR not in sys.path:
    sys.path.insert(0, PYTHON_DIR)


def _carregar_modulo(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def questoes_module():
    """Carrega python/questoes/app.py por caminho (existem dois módulos `app`)."""
    return _carregar_modulo("sipro_questoes_app", QUESTOES_APP)


@pytest.fixture(scope="session")
def correcao_module():
    """Carrega python/mainWebcan-web.py (o nome tem hífen, então não dá para importar)."""
    pytest.importorskip("cv2")
    pytest.importorskip("PIL")
    return _carregar_modulo("sipro_correcao_web", CORRECAO_APP)


@pytest.fixture(scope="session")
def gerar_provas_module():
    """Carrega a versão legada python/gerarProvas/app.py."""
    return _carregar_modulo("sipro_gerar_provas_app", GERAR_PROVAS_APP)


@pytest.fixture(scope="session")
def gerador_gabarito():
    """Gerador de gabaritos sintéticos (tests/golden/gerar_imagens.py)."""
    pytest.importorskip("cv2")
    return _carregar_modulo("sipro_golden_gerador", os.path.join(GOLDEN_DIR, "gerar_imagens.py"))


@pytest.fixture
def data_file(questoes_module, tmp_path, monkeypatch):
    """Aponta DATA_FILE para um arquivo temporário: nunca toca em questoes.json real."""
    path = tmp_path / "questoes.json"
    monkeypatch.setattr(questoes_module, "DATA_FILE", str(path))
    return path


@pytest.fixture
def client(questoes_module, data_file):
    questoes_module.app.config["TESTING"] = True
    return questoes_module.app.test_client()


@pytest.fixture
def correcao_client(correcao_module):
    correcao_module.app.config["TESTING"] = False  # queremos ver o 500 como o navegador vê
    return correcao_module.app.test_client()


@pytest.fixture
def seed(data_file):
    def _seed(questoes):
        data_file.write_text(json.dumps(questoes), encoding="utf-8")

    return _seed


@pytest.fixture
def payload_me():
    return {
        "enunciado": "Quanto é 2 + 2?",
        "tipo": "multipla_escolha",
        "alternativas": [{"texto": "3"}, {"texto": "4"}, {"texto": "5"}],
        "gabarito": 1,
        "disciplina": "Matemática",
        "nivel": "facil",
    }


@pytest.fixture
def payload_vf():
    return {
        "enunciado": "A Terra é redonda.",
        "tipo": "verdadeiro_falso",
        "gabarito": True,
        "disciplina": "Geografia",
    }


@pytest.fixture
def prova_completa():
    """Payload no formato que AvaliacoesCriar.tsx envia para /gerar-prova."""
    return {
        "titulo": "Prova de Matemática",
        "data": "2026-12-01",
        "turno": "matutino",
        "descricao": "Leia com atenção.",
        "questoes": [
            {
                "enunciado": "Quanto é 2 + 2?",
                "tipo": "multipla-escolha",
                "alternativas": ["3", "4", "", "5"],
            },
            {"enunciado": "A Terra é redonda.", "tipo": "verdadeiro-falso", "alternativas": []},
            {"enunciado": "Explique a fotossíntese.", "tipo": "dissertativa", "alternativas": []},
        ],
    }


@pytest.fixture
def pdfs_temporarios(questoes_module, monkeypatch):
    """Espiona _gerar_pdf, devolve os caminhos criados e limpa o que sobrar no final."""
    criados = []
    original = questoes_module._gerar_pdf

    def _espiao(dados):
        caminho = original(dados)
        criados.append(caminho)
        return caminho

    monkeypatch.setattr(questoes_module, "_gerar_pdf", _espiao)
    yield criados
    for caminho in criados:
        if os.path.exists(caminho):
            os.remove(caminho)
