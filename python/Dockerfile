# Imagens das duas APIs Flask do SIPRO. O contexto de build é a raiz do
# repositório (o PDF usa o logo em img/logos). Dois alvos:
#   docker build -f python/Dockerfile --target questoes .
#   docker build -f python/Dockerfile --target correcao .

FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY python/requirements.txt /tmp/requirements.txt
# Versões travadas com hash e só wheels prontas (o fpdf só existe como sdist).
RUN pip install --no-cache-dir --require-hashes --only-binary :all: --no-binary fpdf \
        -r /tmp/requirements.txt \
    && useradd --create-home --uid 10001 sipro

# ── API de questões e geração de provas (porta 5001) ──────────────────
FROM base AS questoes
COPY img/logos/logo-seduc-128px.png /app/img/logos/
COPY python/questoes/app.py /app/python/questoes/
# O banco de questões é um JSON gravado pela própria API.
COPY --chown=sipro:sipro python/questoes/questoes.json /app/python/questoes/
WORKDIR /app/python/questoes
USER sipro
EXPOSE 5001
# Um único worker: a API lê e grava questoes.json sem trava.
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "1", "app:app"]

# ── API de correção automática (porta 5000) ───────────────────────────
FROM base AS correcao
COPY python/correcao.py python/extrairGabarito.py python/mainWebcan-web.py python/wsgi_correcao.py \
     python/campos.pkl python/resp.pkl /app/python/
# A API abre "python/campos.pkl" relativo ao diretório atual, por isso /app.
WORKDIR /app
USER sipro
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--pythonpath", "python", "wsgi_correcao:app"]
