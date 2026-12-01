"""Testes unitários de mainWebcan-web.py: leitura de campos e processar_gabarito."""
import pickle

import pytest

from caminhos import PYTHON_DIR, REPO_ROOT

CORRETAS = ["1-C", "2-B", "3-D", "4-A", "5-C"]


@pytest.fixture
def campos_e_respostas(correcao_module, monkeypatch):
    monkeypatch.chdir(REPO_ROOT)  # o módulo lê 'python/campos.pkl' relativo ao diretório atual
    return correcao_module.carregar_campos_respostas()


# ── carregar_campos_respostas ─────────────────────────────────

def test_campos_e_respostas_tem_vinte_posicoes_alinhadas(campos_e_respostas):
    campos, respostas = campos_e_respostas
    assert len(campos) == len(respostas) == 20  # 5 questões x 4 alternativas
    assert all(len(c) == 4 for c in campos)  # (x, y, largura, altura)
    assert respostas[0] == "1-A" and respostas[-1] == "5-D"


def test_arquivo_ausente_levanta_erro_descritivo(correcao_module, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(Exception, match="Erro ao carregar arquivos"):
        correcao_module.carregar_campos_respostas()


@pytest.mark.xfail(strict=True, reason=(
    "BUG: o caminho 'python/campos.pkl' é relativo ao diretório atual, mas o start.bat "
    "executa 'cd python && python mainWebcan-web.py'. Resultado: toda correção retorna 500."
))
def test_carrega_pickles_quando_executado_de_dentro_de_python(correcao_module, monkeypatch):
    monkeypatch.chdir(PYTHON_DIR)
    campos, respostas = correcao_module.carregar_campos_respostas()
    assert len(campos) == len(respostas) == 20


# ── processar_gabarito ────────────────────────────────────────

def test_resultado_tem_as_chaves_esperadas_pelo_frontend(correcao_module, campos_e_respostas,
                                                         gerador_gabarito):
    campos, respostas = campos_e_respostas
    resultado = correcao_module.processar_gabarito(
        gerador_gabarito.desenhar(CORRETAS), campos, respostas, CORRETAS)
    assert set(resultado) == {"respostas_lidas", "acertos", "erros", "pontuacao"}


def test_gabarito_perfeito(correcao_module, campos_e_respostas, gerador_gabarito):
    campos, respostas = campos_e_respostas
    r = correcao_module.processar_gabarito(
        gerador_gabarito.desenhar(CORRETAS), campos, respostas, CORRETAS)
    assert r["respostas_lidas"] == CORRETAS
    assert (r["acertos"], r["erros"], r["pontuacao"]) == (5, 0, 30)


@pytest.mark.parametrize("acertos", [0, 1, 2, 3, 4, 5])
def test_pontuacao_vale_seis_por_acerto(correcao_module, campos_e_respostas, gerador_gabarito,
                                        acertos):
    campos, respostas = campos_e_respostas
    # acerta as primeiras `acertos` questões e erra o resto escolhendo a alternativa errada
    errada = {"1": "1-A", "2": "2-A", "3": "3-A", "4": "4-B", "5": "5-A"}
    marcadas = [CORRETAS[i] if i < acertos else errada[str(i + 1)] for i in range(5)]
    r = correcao_module.processar_gabarito(
        gerador_gabarito.desenhar(marcadas), campos, respostas, CORRETAS)
    assert r["acertos"] == acertos
    assert r["erros"] == 5 - acertos
    assert r["pontuacao"] == acertos * 6


def test_marca_fraca_demais_nao_e_lida(correcao_module, campos_e_respostas, gerador_gabarito):
    # limiar do código: bolha precisa ter >= 15% de pixels escuros
    campos, respostas = campos_e_respostas
    img = gerador_gabarito.desenhar(["1-C"], preenchimento=0.05)
    r = correcao_module.processar_gabarito(img, campos, respostas, CORRETAS)
    assert r["respostas_lidas"] == []


def test_marca_acima_do_limiar_e_lida(correcao_module, campos_e_respostas, gerador_gabarito):
    campos, respostas = campos_e_respostas
    img = gerador_gabarito.desenhar(["1-C"], preenchimento=0.30)
    r = correcao_module.processar_gabarito(img, campos, respostas, CORRETAS)
    assert r["respostas_lidas"] == ["1-C"]


def test_sem_gabarito_oficial_nao_conta_acertos(correcao_module, campos_e_respostas,
                                                gerador_gabarito):
    campos, respostas = campos_e_respostas
    r = correcao_module.processar_gabarito(gerador_gabarito.desenhar(CORRETAS), campos,
                                           respostas, [])
    assert (r["acertos"], r["erros"], r["pontuacao"]) == (0, 0, 0)


def test_pickles_do_repositorio_sao_listas_simples():
    # protege contra regravar os .pkl com outro formato sem querer
    for nome in ("campos.pkl", "resp.pkl"):
        with open(f"{PYTHON_DIR}/{nome}", "rb") as f:
            assert isinstance(pickle.load(f), list)
