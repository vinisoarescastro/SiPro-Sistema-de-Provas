"""Ponto de entrada WSGI da API de correção automática.

O gunicorn importa a aplicação por nome de módulo, e "mainWebcan-web" não é
um nome válido de módulo Python por causa do hífen. Este arquivo carrega o
script pelo caminho e expõe o objeto Flask como "app".

Uso: gunicorn --pythonpath python wsgi_correcao:app
"""

import importlib.util
from pathlib import Path

_SCRIPT = Path(__file__).with_name("mainWebcan-web.py")
_spec = importlib.util.spec_from_file_location("correcao_web", _SCRIPT)
_modulo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_modulo)

app = _modulo.app
