"""Testes de desempenho. Os limites são generosos para não gerar falso positivo no CI.

Rode só estes com:     pytest -m performance
Pule-os com:           pytest -m "not performance"
"""
import json
import time

import pytest

pytestmark = pytest.mark.performance


def _questao(i):
    return {
        "id": f"id-{i}",
        "enunciado": f"Enunciado número {i} " + "texto de apoio " * 20,
        "tipo": "multipla_escolha",
        "alternativas": [{"texto": f"alternativa {n}"} for n in range(4)],
        "gabarito": i % 4,
        "disciplina": ["Matemática", "Português", "História"][i % 3],
        "nivel": "medio",
    }


def test_pdf_com_300_questoes_em_ate_30_segundos(client, pdfs_temporarios):
    questoes = [
        {"enunciado": f"Questão {i}: " + "enunciado longo " * 15, "tipo": "multipla-escolha",
         "alternativas": ["a", "b", "c", "d", "e"]}
        for i in range(300)
    ]
    inicio = time.perf_counter()
    resp = client.post("/gerar-prova", json={"titulo": "Prova gigante", "questoes": questoes})
    duracao = time.perf_counter() - inicio

    assert resp.status_code == 200
    assert resp.data.startswith(b"%PDF")
    assert duracao < 30, f"gerar PDF com 300 questões levou {duracao:.1f}s"


def test_load_e_save_com_5000_questoes_em_ate_3_segundos(questoes_module, data_file):
    dados = [_questao(i) for i in range(5000)]

    inicio = time.perf_counter()
    questoes_module._save(dados)
    carregadas = questoes_module._load()
    duracao = time.perf_counter() - inicio

    assert len(carregadas) == 5000
    assert duracao < 3, f"_save + _load com 5000 questões levou {duracao:.2f}s"


def test_listagem_com_5000_questoes_e_filtro_em_ate_2_segundos(client, seed):
    seed([_questao(i) for i in range(5000)])

    inicio = time.perf_counter()
    resp = client.get("/questoes", query_string={"disciplina": "matemática"})
    duracao = time.perf_counter() - inicio

    assert resp.status_code == 200
    assert len(resp.get_json()) == len(range(0, 5000, 3))
    assert duracao < 2, f"GET /questoes levou {duracao:.2f}s"


def test_cadastro_com_5000_questoes_existentes_em_ate_2_segundos(client, data_file, payload_me):
    data_file.write_text(json.dumps([_questao(i) for i in range(5000)]), encoding="utf-8")

    inicio = time.perf_counter()
    resp = client.post("/questoes", json=payload_me)
    duracao = time.perf_counter() - inicio

    assert resp.status_code == 201
    assert duracao < 2, f"POST /questoes levou {duracao:.2f}s (ler-modificar-gravar é O(n))"
