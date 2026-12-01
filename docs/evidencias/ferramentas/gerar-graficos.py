"""Gera os gráficos de evolução (SVG) a partir dos dados do SonarCloud e do CI.

Uso: python gerar-graficos.py   (grava em docs/evidencias/etapa7/)
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "etapa7"
OUT.mkdir(parents=True, exist_ok=True)

FONTE = "font-family='Segoe UI, Helvetica, Arial, sans-serif'"
TINTA, CINZA, GRADE = "#1f2328", "#59636e", "#e6e8eb"


def texto(x, y, s, tam=13, cor=TINTA, ancora="middle", peso="normal"):
    return (f"<text x='{x}' y='{y}' {FONTE} font-size='{tam}' fill='{cor}' "
            f"text-anchor='{ancora}' font-weight='{peso}'>{s}</text>")


def eixo_y(x0, y0, altura, maximo, passo, largura):
    partes = []
    for v in range(0, maximo + 1, passo):
        y = y0 - altura * v / maximo
        partes.append(f"<line x1='{x0}' y1='{y}' x2='{x0 + largura}' y2='{y}' stroke='{GRADE}'/>")
        partes.append(texto(x0 - 8, y + 4, v, 12, CINZA, "end"))
    return partes


def legenda(x, y, itens):
    partes = []
    for nome, cor in itens:
        partes.append(f"<rect x='{x}' y='{y - 10}' width='12' height='12' rx='2' fill='{cor}'/>")
        partes.append(texto(x + 18, y, nome, 13, TINTA, "start"))
        x += 30 + len(nome) * 7.2
    return partes


def svg(largura, altura, partes):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{largura}' height='{altura}' "
            f"viewBox='0 0 {largura} {altura}'><rect width='100%' height='100%' fill='#ffffff'/>"
            + "".join(partes) + "</svg>\n")


# ── 1. Problemas em aberto no SonarCloud, por qualidade ───────────────
marcos = [  # (rótulo, legenda, (segurança, confiabilidade, manutenibilidade), problemas distintos)
    ("v1.0.0", "inicial", (9, 7, 4), 16),
    ("#3", "testes", (9, 7, 4), 16),
    ("#5", "CI/CD", (9, 7, 4), 16),
    ("#7", "Extract Fn", (9, 7, 4), 16),
    ("#8", "Subst. Alg.", (9, 7, 4), 16),
    ("#9", "Precheck", (8, 7, 4), 15),
    ("#11", "#10 + #11", (4, 0, 0), 4),
    ("#13", "config.", (2, 0, 0), 2),
]
series = [("Segurança", "#d1681c"), ("Confiabilidade", "#2f6fdb"), ("Manutenibilidade", "#7d4fc4")]
L, A = 900, 480
x0, y0, h, w = 70, 370, 260, 800
partes = [texto(L / 2, 34, "Problemas em aberto no SonarCloud após cada merge", 18, TINTA, "middle", "600")]
partes += legenda(250, 64, series)
partes += eixo_y(x0, y0, h, 10, 2, w)
passo = w / len(marcos)
barra = 18
for i, (rotulo, sub, valores, total) in enumerate(marcos):
    cx = x0 + passo * i + passo / 2
    for j, (v, (_, cor)) in enumerate(zip(valores, series)):
        bx = cx - 1.5 * barra + j * barra
        alt = h * v / 10
        partes.append(f"<rect x='{bx + 1}' y='{y0 - alt}' width='{barra - 2}' height='{alt}' fill='{cor}'/>")
        partes.append(texto(bx + barra / 2, y0 - alt - 5, v, 11, CINZA))
    partes.append(texto(cx, y0 + 20, rotulo, 13, TINTA, "middle", "600"))
    partes.append(texto(cx, y0 + 37, sub, 11, CINZA))
    partes.append(texto(cx, y0 + 58, f"{total} no total", 12, TINTA, "middle", "600"))
partes.append(texto(L / 2, A - 30, "Um mesmo problema pode afetar duas qualidades; o total conta cada problema uma vez.",
                    11, CINZA))
partes.append(texto(L / 2, A - 14, "Merges na main em ordem cronológica (o PR #10 não teve análise própria; "
                    "o Sonar analisou junto com o #11)", 11, CINZA))
(OUT / "grafico-problemas-sonar.svg").write_text(svg(L, A, partes), encoding="utf-8")

# ── 2. Testes passando e bugs conhecidos (xfail) ──────────────────────
pontos = [
    ("#3", 130, 43), ("#5", 131, 43), ("#7", 134, 43), ("#8", 139, 41),
    ("#9", 152, 31), ("#10", 149, 30), ("#11", 149, 30), ("#13", 153, 26),
]
L, A = 900, 440
x0, y0, h, w = 70, 350, 260, 800
partes = [texto(L / 2, 34, "Testes do backend no CI após cada merge", 18, TINTA, "middle", "600")]
cores = [("Testes passando", "#1a7f37"), ("Bugs conhecidos documentados (xfail)", "#cf222e")]
partes += legenda(230, 64, cores)
partes += eixo_y(x0, y0, h, 160, 40, w)
passo = w / len(pontos)
for indice, (_, cor) in enumerate(cores):
    coords = []
    for i, ponto in enumerate(pontos):
        cx = x0 + passo * i + passo / 2
        v = ponto[1 + indice]
        cy = y0 - h * v / 160
        coords.append((cx, cy, v))
    caminho = " ".join(f"{'M' if j == 0 else 'L'}{x:.1f},{y:.1f}" for j, (x, y, _) in enumerate(coords))
    partes.append(f"<path d='{caminho}' fill='none' stroke='{cor}' stroke-width='3'/>")
    for x, y, v in coords:
        partes.append(f"<circle cx='{x}' cy='{y}' r='5' fill='{cor}'/>")
        partes.append(texto(x, y - 12 if indice == 0 else y + 22, v, 12, cor, "middle", "600"))
for i, (rotulo, _, _) in enumerate(pontos):
    partes.append(texto(x0 + passo * i + passo / 2, y0 + 22, rotulo, 13, TINTA, "middle", "600"))
partes.append(texto(L / 2, A - 16, "v1.0.0 não tinha nenhum teste automatizado. Cada xfail a menos é um bug "
                    "conhecido que foi corrigido.", 11, CINZA))
(OUT / "grafico-testes.svg").write_text(svg(L, A, partes), encoding="utf-8")
print("ok")
