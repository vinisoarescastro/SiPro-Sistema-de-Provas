"""Correção ao vivo pela webcam: mostra a leitura e a nota continuamente."""

import pickle

import cv2

import correcao
import extrairGabarito as exG

VERDE, VERMELHO, AZUL, BRANCO = (0, 255, 0), (0, 0, 255), (255, 0, 0), (255, 255, 255)
TAMANHO_FOTO = (600, 700)

with open('campos.pkl', 'rb') as arquivo:
    campos = pickle.load(arquivo)
with open('resp.pkl', 'rb') as arquivo:
    resp = pickle.load(arquivo)

respostasCorretas = ["1-C", "2-B", "3-D", "4-A", "5-C"]

video = cv2.VideoCapture(0)

while True:
    _, imagem = video.read()
    imagem = cv2.resize(imagem, TAMANHO_FOTO)
    gabarito, (bx, by, bw, bh) = exG.extrairMaiorCtn(imagem)
    imgTh = correcao.binarizar(gabarito)
    cv2.rectangle(imagem, (bx, by), (bx + bw, by + bh), VERDE, 3)

    marcados = correcao.indices_marcados(imgTh, campos)
    for i, campo in enumerate(campos):
        x, y, w, h = map(int, campo)
        cv2.rectangle(gabarito, (x, y), (x + w, y + h), AZUL if i in marcados else VERMELHO, 2)
        cv2.rectangle(imgTh, (x, y), (x + w, y + h), BRANCO, 1)
    respostas = [resp[i] for i in marcados]

    # Só mostra a nota quando todas as questões foram lidas
    if len(respostas) == len(respostasCorretas):
        acertos, _, pontuacao = correcao.pontuar(respostas, respostasCorretas)
        cv2.putText(imagem, f'ACERTOS: {acertos}, PONTOS: {pontuacao}', (30, 140),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, VERMELHO, 3)

    cv2.imshow('img', imagem)
    cv2.imshow('Gabarito', gabarito)
    cv2.imshow('IMG TH', imgTh)
    cv2.waitKey(1)
