"""Caminhos do repositório usados pelos testes."""
import os

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
PYTHON_DIR = os.path.abspath(os.path.join(TESTS_DIR, ".."))
REPO_ROOT = os.path.abspath(os.path.join(PYTHON_DIR, ".."))
GOLDEN_DIR = os.path.join(TESTS_DIR, "golden")

QUESTOES_APP = os.path.join(PYTHON_DIR, "questoes", "app.py")
CORRECAO_APP = os.path.join(PYTHON_DIR, "mainWebcan-web.py")
GERAR_PROVAS_APP = os.path.join(PYTHON_DIR, "gerarProvas", "app.py")

FRONT_SRC = os.path.join(REPO_ROOT, "sipro-app", "src")
TYPES_TS = os.path.join(FRONT_SRC, "types", "index.ts")
LOGIN_TSX = os.path.join(FRONT_SRC, "pages", "Login.tsx")
CORRECAO_TSX = os.path.join(FRONT_SRC, "pages", "correcoes", "CorrecaoAutomatica.tsx")
