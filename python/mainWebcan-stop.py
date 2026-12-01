"""Correção pela webcam que para na primeira leitura completa e imprime o resultado."""

import pickle

import cv2

import correcao
import extrairGabarito as exG

TAMANHO_FOTO = (600, 700)
VERMELHO = (0, 0, 255)


def ler_gabarito():
    with open('python/campos.pkl', 'rb') as arquivo:
        campos = pickle.load(arquivo)
    with open('python/resp.pkl', 'rb') as arquivo:
        resp = pickle.load(arquivo)

    respostasCorretas = ["1-C", "2-B", "3-D", "4-A", "5-C"]

    video = cv2.VideoCapture(0)

    while True:
        _, imagem = video.read()
        imagem = cv2.resize(imagem, TAMANHO_FOTO)
        gabarito, _ = exG.extrairMaiorCtn(imagem)
        imgTh = correcao.binarizar(gabarito)
        respostas = [resp[i] for i in correcao.indices_marcados(imgTh, campos)]

        # Para assim que todas as questões forem lidas
        if len(respostas) == len(respostasCorretas):
            acertos, erros, pontuacao = correcao.pontuar(respostas, respostasCorretas)
            cv2.putText(imagem, f'ACERTOS: {acertos}, PONTOS: {pontuacao}', (30, 140),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, VERMELHO, 3)
            cv2.imshow('img', imagem)
            return respostas, acertos, erros, pontuacao

        cv2.imshow('img', imagem)

        # Tecla 'q' encerra sem resultado
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break


# Chama a função para ler o gabarito e processar as respostas
respostas_lidas, acertos, erros, pontuacao = ler_gabarito()
print(f"As respostas lidas foram: {respostas_lidas}")
print(f"Pontuação final: {pontuacao} pontos, {acertos} acertos, {erros} erros")
