"""Gera os diagramas do sistema em SVG, sem dependências externas.

Uso: python gerar-diagramas.py   (grava os .svg nesta pasta)
Para converter em PNG: node ../evidencias/ferramentas/svg-para-png.mjs <arquivos .svg>
"""
from pathlib import Path

PASTA = Path(__file__).resolve().parent
FONTE = "font-family='Segoe UI, Helvetica, Arial, sans-serif'"
TINTA, CINZA, LINHA = "#1f2328", "#59636e", "#59636e"
AZUL, AZUL_F = "#2f6fdb", "#e8f1fd"
ROXO, ROXO_F = "#7d4fc4", "#f3ecfb"
VERDE, VERDE_F = "#1a7f37", "#e6f4ea"
VERM, VERM_F = "#cf222e", "#fdecee"
LARANJA, LARANJA_F = "#d1681c", "#fff1e5"
GRUPO_F, GRUPO_B = "#f6f8fa", "#d0d7de"

MARCADOR = (
    "<defs><marker id='seta' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='8' markerHeight='8' "
    f"orient='auto-start-reverse'><path d='M0,0 L10,5 L0,10 z' fill='{LINHA}'/></marker></defs>"
)


def svg(largura, altura, partes):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{largura}' height='{altura}' "
            f"viewBox='0 0 {largura} {altura}'>{MARCADOR}<rect width='100%' height='100%' fill='#ffffff'/>"
            + "".join(partes) + "</svg>\n")


def texto(x, y, linhas, tam=14, cor=TINTA, peso="normal", ancora="middle"):
    """Texto centralizado verticalmente em y, uma <tspan> por linha."""
    if isinstance(linhas, str):
        linhas = [linhas]
    passo = tam * 1.3
    topo = y - passo * (len(linhas) - 1) / 2
    spans = "".join(f"<tspan x='{x}' y='{topo + i * passo + tam * 0.35}'>{l}</tspan>"
                    for i, l in enumerate(linhas))
    return f"<text {FONTE} font-size='{tam}' fill='{cor}' font-weight='{peso}' text-anchor='{ancora}'>{spans}</text>"


def caixa(x, y, w, h, linhas, cor=AZUL, fundo=AZUL_F, tam=14, peso="normal"):
    return (f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='8' fill='{fundo}' stroke='{cor}' stroke-width='1.6'/>"
            + texto(x + w / 2, y + h / 2, linhas, tam, TINTA, peso))


def grupo(x, y, w, h, titulo):
    return (f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='10' fill='{GRUPO_F}' stroke='{GRUPO_B}' stroke-width='1.6'/>"
            + texto(x + 14, y + 22, titulo, 13, CINZA, "600", "start"))


def banco(x, y, w, h, linhas, cor=LARANJA, fundo=LARANJA_F):
    e = 9
    return (f"<path d='M{x},{y + e} a{w / 2},{e} 0 0 1 {w},0 v{h - 2 * e} a{w / 2},{e} 0 0 1 -{w},0 z' "
            f"fill='{fundo}' stroke='{cor}' stroke-width='1.6'/>"
            f"<path d='M{x},{y + e} a{w / 2},{e} 0 0 0 {w},0' fill='none' stroke='{cor}' stroke-width='1.6'/>"
            + texto(x + w / 2, y + h / 2 + 4, linhas, 13, TINTA))


def losango(cx, cy, w, h, linhas, cor=ROXO, fundo=ROXO_F):
    pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
    return (f"<polygon points='{pts}' fill='{fundo}' stroke='{cor}' stroke-width='1.6'/>"
            + texto(cx, cy, linhas, 13, TINTA))


def seta(x1, y1, x2, y2, rotulo=None, lx=None, ly=None, tracejada=False):
    traco = " stroke-dasharray='6 4'" if tracejada else ""
    partes = [f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{LINHA}' stroke-width='1.6'{traco} "
              "marker-end='url(#seta)'/>"]
    if rotulo:
        mx = lx if lx is not None else (x1 + x2) / 2
        my = ly if ly is not None else (y1 + y2) / 2
        larg = len(rotulo) * 6.6 + 10
        partes.append(f"<rect x='{mx - larg / 2}' y='{my - 10}' width='{larg}' height='20' rx='4' fill='#ffffff'/>")
        partes.append(texto(mx, my, rotulo, 12, CINZA))
    return "".join(partes)


def titulo(largura, s):
    return texto(largura / 2, 26, s, 18, TINTA, "600")


# ── 1. Arquitetura ────────────────────────────────────────────────────
def arquitetura():
    W, H = 1060, 540
    p = [titulo(W, "Arquitetura do SIPRO")]
    p.append(caixa(30, 245, 150, 70, ["Professor", "(navegador)"], VERDE, VERDE_F, 14, "600"))
    p.append(grupo(235, 215, 245, 130, "Frontend, porta 3000"))
    p.append(caixa(250, 255, 215, 70, ["React 18 e TypeScript", "servido por nginx"]))
    p.append(grupo(540, 55, 490, 230, "API de Questões, porta 5001"))
    p.append(caixa(555, 95, 215, 66, ["Flask e gunicorn", "questões, avaliações e PDF"]))
    p.append(caixa(830, 95, 185, 66, ["FPDF", "geração do PDF"], ROXO, ROXO_F))
    p.append(banco(620, 200, 150, 60, ["questoes.json", "banco de questões"]))
    p.append(grupo(540, 305, 490, 215, "API de Correção, porta 5000"))
    p.append(caixa(555, 345, 215, 66, ["Flask e gunicorn", "rota /processar"]))
    p.append(caixa(830, 345, 185, 66, ["OpenCV e NumPy", "leitura do cartão"], ROXO, ROXO_F))
    p.append(banco(815, 440, 200, 60, ["campos.pkl e resp.pkl", "posição de cada bolha"]))
    p.append(seta(180, 280, 235, 280, "HTTP"))
    p.append(seta(465, 270, 555, 135, "JSON", 515, 190))
    p.append(seta(465, 310, 555, 380, "foto em base64", 505, 352))
    p.append(seta(770, 128, 830, 128))
    p.append(seta(690, 161, 695, 200))
    p.append(seta(770, 378, 830, 378))
    p.append(seta(922, 411, 915, 440))
    return svg(W, H, p)


# ── 2. Fluxo da prova (diagrama de sequência) ────────────────────────
def fluxo_prova():
    W, H = 1000, 660
    xs = {"P": 110, "F": 370, "A": 630, "J": 890}
    nomes = {"P": "Professor", "F": "Frontend", "A": "API de Questões", "J": "questoes.json"}
    p = [titulo(W, "Fluxo de cadastro de questão e geração da prova")]
    for k, x in xs.items():
        cor, fundo = (VERDE, VERDE_F) if k == "P" else ((LARANJA, LARANJA_F) if k == "J" else (AZUL, AZUL_F))
        p.append(f"<line x1='{x}' y1='92' x2='{x}' y2='640' stroke='#b6bcc4' stroke-width='1.4' stroke-dasharray='5 5'/>")
        p.append(caixa(x - 80, 48, 160, 44, nomes[k], cor, fundo, 14, "600"))

    def msg(de, para, y, rotulo, tracejada=False):
        x1, x2 = xs[de], xs[para]
        sentido = 1 if x2 > x1 else -1
        meio = (x1 + x2) / 2
        return seta(x1, y, x2 - 2 * sentido, y, None, tracejada=tracejada) + texto(meio, y - 11, rotulo, 12.5, TINTA)

    p.append(msg("P", "F", 130, "Preenche e salva a questão"))
    p.append(msg("F", "A", 175, "POST /questoes"))
    # chamada da API para ela mesma
    xa = xs["A"]
    p.append(f"<path d='M{xa},205 h60 v26 h-58' fill='none' stroke='{LINHA}' stroke-width='1.6' marker-end='url(#seta)'/>")
    p.append(texto(xa + 70, 218, "Valida os campos", 12.5, TINTA, "normal", "start"))
    # bloco alternativo
    p.append(f"<rect x='250' y='255' width='700' height='120' rx='6' fill='none' stroke='#8c959f' stroke-width='1.4'/>")
    p.append(f"<rect x='250' y='255' width='80' height='22' rx='4' fill='#eaeef2' stroke='#8c959f'/>")
    p.append(texto(290, 266, "alternativa", 12, CINZA))
    p.append(texto(262, 292, "[dados inválidos]", 12, CINZA, "normal", "start"))
    p.append(msg("A", "F", 316, "422 com a lista de erros", True))
    p.append(f"<line x1='250' y1='328' x2='950' y2='328' stroke='#8c959f' stroke-dasharray='5 4'/>")
    p.append(texto(262, 342, "[dados válidos]", 12, CINZA, "normal", "start"))
    p.append(seta(xs["A"], 362, xs["J"] - 2, 362))
    p.append(texto((xs["A"] + xs["J"]) / 2, 351, "Grava a questão", 12.5, TINTA))
    p.append(msg("A", "F", 397, "201 questão criada", True))
    p.append(msg("P", "F", 445, "Monta a avaliação e gera a prova"))
    p.append(msg("F", "A", 490, "POST /gerar-prova"))
    p.append(f"<path d='M{xa},520 h60 v26 h-58' fill='none' stroke='{LINHA}' stroke-width='1.6' marker-end='url(#seta)'/>")
    p.append(texto(xa + 70, 533, "Monta o PDF da prova", 12.5, TINTA, "normal", "start"))
    p.append(msg("A", "F", 585, "Arquivo PDF", True))
    p.append(msg("F", "P", 625, "Download da prova", True))
    return svg(W, H, p)


# ── 3. Fluxo da correção automática ───────────────────────────────────
def fluxo_correcao():
    W, H = 780, 1140
    cx, w = 250, 340
    p = [titulo(W, "Fluxo da correção automática")]

    def passo(y, h, linhas, **kw):
        return caixa(cx - w / 2, y, w, h, linhas, **kw)

    p.append(passo(50, 56, ["Foto do cartão-resposta", "tirada pela câmera"], cor=VERDE, fundo=VERDE_F))
    p.append(passo(130, 56, ["POST /processar", "imagem em base64"]))
    p.append(losango(cx, 250, 230, 84, ["JSON e imagem", "válidos?"]))
    p.append(caixa(520, 222, 220, 56, ["Erro 400", "mensagem para o usuário"], VERM, VERM_F))
    p.append(passo(334, 56, ["Localiza o cartão", "maior contorno da foto"]))
    p.append(losango(cx, 470, 230, 84, ["Encontrou", "o cartão?"]))
    p.append(caixa(520, 442, 220, 56, ["Erro 422", "enquadre a folha inteira"], VERM, VERM_F))
    p.append(passo(554, 56, ["Recorta e redimensiona", "para 400 por 500 pixels"]))
    p.append(passo(640, 56, ["Binariza a imagem", "a tinta vira branco"]))
    p.append(passo(726, 64, ["Mede a tinta de cada bolha", "15% ou mais conta como marcada"]))
    p.append(passo(820, 56, ["Agrupa as marcações", "por questão"]))
    p.append(passo(906, 84, ["Compara questão a questão", "acerto: só a alternativa correta", "em branco ou dupla: erro"],
                   cor=ROXO, fundo=ROXO_F))
    p.append(passo(1020, 84, ["Resposta em JSON", "acertos, erros e pontuação", "6 pontos por acerto"],
                   cor=VERDE, fundo=VERDE_F))
    ys = [(106, 130), (186, 208), (292, 334, "sim"), (390, 428), (512, 554, "sim"), (610, 640),
          (696, 726), (790, 820), (876, 906), (990, 1020)]
    for item in ys:
        p.append(seta(cx, item[0], cx, item[1], item[2] if len(item) > 2 else None, cx + 24, (item[0] + item[1]) / 2))
    p.append(seta(365, 250, 520, 250, "não"))
    p.append(seta(365, 470, 520, 470, "não"))
    return svg(W, H, p)


# ── 4. Pipeline de CI/CD ──────────────────────────────────────────────
def pipeline():
    W, H = 1180, 440
    p = [titulo(W, "Pipeline de CI/CD")]
    p.append(caixa(20, 190, 140, 64, ["Commit ou", "pull request"], VERDE, VERDE_F, 14, "600"))
    p.append(caixa(20, 320, 140, 64, ["SonarCloud", "análise estática"], ROXO, ROXO_F))
    p.append(seta(90, 254, 90, 320))
    p.append(grupo(195, 50, 255, 345, "Estágio 1: testes, em paralelo"))
    for i, (a, b) in enumerate([("Backend", "Python 3.10"), ("Backend", "Python 3.12"),
                                ("Frontend", "lint, tipos, testes e build"), ("Ponta a ponta", "Playwright")]):
        p.append(caixa(210, 90 + i * 74, 225, 62, [a, b]))
    p.append(seta(160, 222, 195, 222))
    p.append(caixa(490, 187, 160, 80, ["Estágio 2: subida", "Docker Compose", "e teste de fumaça"], LARANJA, LARANJA_F))
    p.append(seta(450, 227, 490, 227))
    p.append(losango(760, 227, 170, 100, ["Push na main", "ou tag v*?"]))
    p.append(seta(650, 227, 675, 227))
    p.append(caixa(620, 330, 180, 62, ["Resultado aparece", "no pull request"], "#8c959f", "#f6f8fa"))
    p.append(seta(760, 277, 760, 330, "não, é um PR", 760, 304))
    p.append(caixa(880, 70, 275, 70, ["Estágio 3: publica 3 imagens", "no GitHub Container Registry"], VERDE, VERDE_F))
    p.append(seta(822, 205, 880, 118, "sim", 842, 148))
    p.append(caixa(880, 230, 275, 96, ["Decisão humana no servidor", "docker compose pull", "docker compose up -d"],
                   AZUL, AZUL_F))
    p.append(seta(1017, 140, 1017, 230))
    return svg(W, H, p)


if __name__ == "__main__":
    for nome, fn in [("01-arquitetura", arquitetura), ("02-fluxo-prova", fluxo_prova),
                     ("03-fluxo-correcao", fluxo_correcao), ("04-pipeline", pipeline)]:
        (PASTA / f"{nome}.svg").write_text(fn(), encoding="utf-8")
        print("ok", nome)
