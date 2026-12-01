"""Gera as imagens sintéticas do golden set de correção automática.

Uso (a partir de python/):
    python tests/golden/gerar_imagens.py

As imagens são determinísticas (sem aleatoriedade fora da semente fixa) e já ficam
versionadas em tests/golden/gabaritos/. Só rode este script se mudar a planilha de
posições (campos.pkl / resp.pkl) ou quiser acrescentar cenários novos.

Para acrescentar uma FOTO REAL, basta copiar o arquivo para tests/golden/gabaritos/
e registrar o resultado esperado em tests/golden/gabaritos.json.
"""
import json
import os
import pickle
import shutil

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
PYTHON_DIR = os.path.abspath(os.path.join(AQUI, "..", ".."))
DESTINO = os.path.join(AQUI, "gabaritos")

LARGURA, ALTURA = 400, 500  # tamanho fixo do recorte em extrairGabarito.extrairMaiorCtn
CORRETAS = ["1-C", "2-B", "3-D", "4-A", "5-C"]
PONTOS_POR_ACERTO = 6


def _carregar_campos():
    with open(os.path.join(PYTHON_DIR, "campos.pkl"), "rb") as f:
        campos = pickle.load(f)
    with open(os.path.join(PYTHON_DIR, "resp.pkl"), "rb") as f:
        rotulos = pickle.load(f)
    return campos, rotulos


def desenhar(marcadas, margem=(100, 100), canvas=(600, 700), espessura=4,
             preenchimento=0.6, fundo=255, ruido=0.0, semente=0):
    """Folha branca com moldura preta (o 'maior contorno') e bolhas preenchidas."""
    campos, rotulos = _carregar_campos()
    folha = np.full((canvas[1], canvas[0], 3), fundo, np.uint8)
    ox, oy = margem
    cv2.rectangle(folha, (ox, oy), (ox + LARGURA, oy + ALTURA), (0, 0, 0), espessura)
    for rotulo in marcadas:
        x, y, w, h = campos[rotulos.index(rotulo)]
        pw = int(w * preenchimento ** 0.5 + 0.5)
        ph = int(h * preenchimento ** 0.5 + 0.5)
        cx, cy = ox + x + w // 2, oy + y + h // 2
        cv2.rectangle(folha, (cx - pw // 2, cy - ph // 2), (cx + pw // 2, cy + ph // 2),
                      (0, 0, 0), -1)
    if ruido:
        rng = np.random.default_rng(semente)
        folha = np.clip(folha + rng.normal(0, ruido, folha.shape), 0, 255).astype(np.uint8)
    return folha


def _pontuacao(lidas):
    acertos = sum(1 for r, c in zip(lidas, CORRETAS) if r == c)
    return acertos, len(CORRETAS) - acertos, acertos * PONTOS_POR_ACERTO


# nome -> (marcadas, kwargs do desenho, descrição, comportamento correto esperado, xfail)
# "esperado" descreve o comportamento CORRETO; "xfail" (quando presente) documenta um bug
# conhecido do pipeline atual e é marcado como xfail(strict=True) nos testes.
CENARIOS = {
    "perfeito": (["1-C", "2-B", "3-D", "4-A", "5-C"], {}, "todas corretas", None),
    "tres_acertos": (["1-C", "2-A", "3-D", "4-B", "5-C"], {}, "3 de 5 corretas", None),
    "todos_errados": (["1-A", "2-A", "3-A", "4-B", "5-A"], {}, "nenhuma correta", None),
    "sem_marcas": ([], {}, "folha sem nenhuma marcação", None),
    "margem_pequena": (["1-C", "2-B", "3-D", "4-A", "5-C"],
                       {"margem": (10, 10)}, "folha rente à borda da imagem", None),
    "margem_grande": (["1-C", "2-B", "3-D", "4-A", "5-C"],
                      {"margem": (150, 120)}, "folha deslocada na imagem", None),
    "ruido_leve": (["1-C", "2-B", "3-D", "4-A", "5-C"],
                   {"ruido": 6.0, "semente": 7}, "ruído gaussiano leve", None),
    "fundo_cinza": (["1-C", "2-B", "3-D", "4-A", "5-C"],
                    {"fundo": 235}, "papel levemente acinzentado", None),
    "preenchimento_fraco": (["1-C", "2-B", "3-D", "4-A", "5-C"],
                            {"preenchimento": 0.3}, "marcas com 30% da bolha", None),
    "questao_em_branco": (["1-C", "3-D", "4-A", "5-C"], {},
                          "Q2 em branco: as demais corretas não podem ser deslocadas",
                          "BUG: respostas lidas são comparadas por posição (zip), então uma "
                          "questão em branco desloca todas as seguintes"),
    "dupla_marcacao": (["1-C", "1-D", "2-B", "3-D", "4-A", "5-C"], {},
                       "Q1 com duas marcas: Q1 anulada e Q2 a Q5 corretas",
                       "BUG: marca dupla gera uma resposta a mais e desloca as seguintes"),
}


def _esperado_correto(nome, marcadas):
    """Resultado que o sistema DEVERIA devolver (independe do bug atual)."""
    por_questao = {}
    for rotulo in marcadas:
        por_questao.setdefault(rotulo.split("-")[0], []).append(rotulo)
    lidas, acertos = [], 0
    for q in ("1", "2", "3", "4", "5"):
        marcas = por_questao.get(q, [])
        if len(marcas) == 1:  # em branco ou dupla marcação não pontuam
            lidas.append(marcas[0])
    for rotulo in lidas:
        if rotulo in CORRETAS:
            acertos += 1
    return {
        "acertos": acertos,
        "erros": len(CORRETAS) - acertos,
        "pontuacao": acertos * PONTOS_POR_ACERTO,
    }


def main():
    os.makedirs(DESTINO, exist_ok=True)
    casos = []
    for nome, (marcadas, kwargs, descricao, bug) in CENARIOS.items():
        arquivo = f"{nome}.png"
        cv2.imwrite(os.path.join(DESTINO, arquivo), desenhar(marcadas, **kwargs))
        caso = {
            "id": nome,
            "arquivo": arquivo,
            "descricao": descricao,
            "respostas_corretas": CORRETAS,
            "esperado": _esperado_correto(nome, marcadas),
        }
        if bug:
            caso["xfail"] = bug
        casos.append(caso)

    # Foto real do projeto (python/recorte.jpg), marcas lidas manualmente: A, C, B, A, D.
    foto = os.path.join(PYTHON_DIR, "recorte.jpg")
    if os.path.exists(foto):
        shutil.copyfile(foto, os.path.join(DESTINO, "real_recorte.jpg"))
        acertos, erros, pontos = _pontuacao(["1-A", "2-C", "3-B", "4-A", "5-D"])
        casos.append({
            "id": "real_recorte",
            "arquivo": "real_recorte.jpg",
            "descricao": "foto real do gabarito (marcas A, C, B, A, D) contra o gabarito oficial",
            "respostas_corretas": CORRETAS,
            "esperado": {"acertos": acertos, "erros": erros, "pontuacao": pontos},
        })

    with open(os.path.join(AQUI, "gabaritos.json"), "w", encoding="utf-8") as f:
        json.dump(casos, f, ensure_ascii=False, indent=2)
    print(f"{len(casos)} cenários gravados em {DESTINO}")


if __name__ == "__main__":
    main()
