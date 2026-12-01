"""O ponto de entrada WSGI usado pelo gunicorn na imagem Docker da correção."""

import importlib.util
from pathlib import Path

from flask import Flask

WSGI = Path(__file__).resolve().parents[1] / "wsgi_correcao.py"


def test_expoe_a_aplicacao_flask_da_correcao():
    spec = importlib.util.spec_from_file_location("wsgi_correcao", WSGI)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)

    assert isinstance(modulo.app, Flask)
    rotas = {regra.rule: regra.methods for regra in modulo.app.url_map.iter_rules()}
    assert "POST" in rotas["/processar"]
