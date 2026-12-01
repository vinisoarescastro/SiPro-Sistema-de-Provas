"""Golden set da correção automática: imagens fixas + resultado esperado.

As imagens ficam em tests/golden/gabaritos/ e o esperado em tests/golden/gabaritos.json.
Para acrescentar um caso (por exemplo uma foto real que deu problema), copie a imagem para
a pasta e adicione um item no JSON. Casos com a chave "xfail" documentam bugs conhecidos:
quando o bug for corrigido o teste passa a falhar (strict) e basta remover a chave.
"""
import json
import os

import pytest

cv2 = pytest.importorskip("cv2")

from caminhos import GOLDEN_DIR, REPO_ROOT  # noqa: E402

PASTA_IMAGENS = os.path.join(GOLDEN_DIR, "gabaritos")
with open(os.path.join(GOLDEN_DIR, "gabaritos.json"), encoding="utf-8") as _f:
    CASOS = json.load(_f)


def _parametros():
    for caso in CASOS:
        marcas = []
        if "xfail" in caso:
            marcas.append(pytest.mark.xfail(strict=True, reason=caso["xfail"]))
        yield pytest.param(caso, id=caso["id"], marks=marcas)


@pytest.mark.parametrize("caso", list(_parametros()))
def test_golden_gabarito(correcao_module, monkeypatch, caso):
    monkeypatch.chdir(REPO_ROOT)
    campos, respostas = correcao_module.carregar_campos_respostas()
    imagem = cv2.imread(os.path.join(PASTA_IMAGENS, caso["arquivo"]))
    assert imagem is not None, f"imagem não encontrada: {caso['arquivo']}"

    resultado = correcao_module.processar_gabarito(
        imagem, campos, respostas, caso["respostas_corretas"])

    obtido = {k: resultado[k] for k in ("acertos", "erros", "pontuacao")}
    assert obtido == caso["esperado"], caso["descricao"]


def test_todas_as_imagens_da_pasta_estao_no_json_e_vice_versa():
    no_disco = {f for f in os.listdir(PASTA_IMAGENS) if f.lower().endswith((".png", ".jpg", ".jpeg"))}
    no_json = {c["arquivo"] for c in CASOS}
    assert no_disco == no_json
