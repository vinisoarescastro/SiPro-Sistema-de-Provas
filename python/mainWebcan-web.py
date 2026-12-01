"""API de correção automática: POST /processar (porta 5000)."""

import base64
import binascii
import logging
import os
import pickle
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, jsonify, request
from flask_cors import CORS
from PIL import Image, UnidentifiedImageError

import correcao
import extrairGabarito as exG

# Os arquivos de layout ficam ao lado deste script, qualquer que seja o
# diretório de onde o servidor foi iniciado.
PASTA_DADOS = Path(__file__).resolve().parent
RESPOSTAS_CORRETAS_PADRAO = ["1-C", "2-B", "3-D", "4-A", "5-C"]
TAMANHO_MAXIMO_CORPO = 10 * 1024 * 1024  # 10 MB
ORIGENS_PADRAO = "http://localhost:3000,http://127.0.0.1:3000"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = TAMANHO_MAXIMO_CORPO
CORS(app, origins=os.environ.get("SIPRO_CORS_ORIGINS", ORIGENS_PADRAO).split(","))
log = logging.getLogger(__name__)


class ErroDeEntrada(ValueError):
    """Problema na requisição que o cliente precisa corrigir."""

    def __init__(self, mensagem, status=400):
        super().__init__(mensagem)
        self.status = status


def carregar_campos_respostas(pasta=PASTA_DADOS):
    """Posições das bolhas (campos.pkl) e o rótulo de cada uma (resp.pkl)."""
    pasta = Path(pasta)
    try:
        with open(pasta / "campos.pkl", "rb") as arquivo:
            campos = pickle.load(arquivo)
        with open(pasta / "resp.pkl", "rb") as arquivo:
            respostas = pickle.load(arquivo)
    except FileNotFoundError as e:
        raise FileNotFoundError(f"Erro ao carregar arquivos: {e}") from e
    return campos, respostas


def decodificar_imagem(texto):
    """Converte o base64 recebido numa imagem BGR do OpenCV.

    Aceita tanto a data URL completa ("data:image/jpeg;base64,...") quanto
    só o conteúdo base64, que é o que o frontend envia.
    """
    if not isinstance(texto, str) or not texto.strip():
        raise ErroDeEntrada("Envie a foto do cartão-resposta no campo 'imagem', em base64.")
    _, _, conteudo = texto.rpartition(",")
    try:
        bruto = base64.b64decode(conteudo, validate=True)
        rgb = Image.open(BytesIO(bruto)).convert("RGB")
    except (binascii.Error, UnidentifiedImageError, OSError) as e:
        raise ErroDeEntrada("A imagem enviada não pôde ser lida.") from e
    # O PIL entrega RGB; o OpenCV trabalha em BGR.
    return cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)


def validar_respostas_corretas(valor):
    """Gabarito oficial enviado na requisição, ou o padrão se não vier nenhum."""
    if valor is None:
        return RESPOSTAS_CORRETAS_PADRAO
    if not isinstance(valor, list) or not all(isinstance(r, str) for r in valor):
        raise ErroDeEntrada("'respostas_corretas' deve ser uma lista como [\"1-C\", \"2-B\"].",
                            status=422)
    return valor


def processar_gabarito(imagem, campos, respostas, respostasCorretas):
    return correcao.corrigir(imagem, campos, respostas, respostasCorretas)


def _erro(mensagem, status):
    return jsonify({"erro": mensagem}), status


@app.post("/processar")
def receber_imagem():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return _erro("Envie um JSON com o campo 'imagem'.", 400)
    try:
        imagem = decodificar_imagem(dados.get("imagem"))
        respostas_corretas = validar_respostas_corretas(dados.get("respostas_corretas"))
        campos, rotulos = carregar_campos_respostas()
        return jsonify(processar_gabarito(imagem, campos, rotulos, respostas_corretas))
    except ErroDeEntrada as e:
        return _erro(str(e), e.status)
    except exG.GabaritoNaoEncontrado:
        return _erro("Não foi possível encontrar o cartão-resposta na foto. "
                     "Enquadre a folha inteira, com boa iluminação, e tente de novo.", 422)
    except Exception:
        # Detalhes só no log do servidor; o cliente recebe uma mensagem genérica.
        log.exception("Falha ao processar o gabarito")
        return _erro("Erro interno ao processar a imagem.", 500)


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
