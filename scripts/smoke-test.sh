#!/usr/bin/env bash
# Teste de fumaça: confirma que os três serviços do SIPRO subiram e respondem.
# Uso: docker compose up -d && scripts/smoke-test.sh
set -euo pipefail

QUESTOES=${QUESTOES_URL:-http://127.0.0.1:5001}
CORRECAO=${CORRECAO_URL:-http://127.0.0.1:5000}
FRONTEND=${FRONTEND_URL:-http://127.0.0.1:3000}

# Espera um serviço aceitar conexões (até 60 s).
esperar() {
  for _ in $(seq 1 30); do
    if curl -s -o /dev/null "$1"; then return 0; fi
    sleep 2
  done
  echo "FALHOU: $1 não respondeu em 60 s" >&2
  exit 1
}

esperar "$QUESTOES/questoes"
esperar "$CORRECAO/processar"
esperar "$FRONTEND/"

echo "1. Frontend entrega a aplicação React"
curl -fsS "$FRONTEND/" | grep -q '<div id="root">'
# Rota interna da SPA também deve devolver o index.html
curl -fsS "$FRONTEND/qualquer/rota" | grep -q '<div id="root">'

echo "2. API de questões lista e grava questões"
curl -fsS "$QUESTOES/questoes" | grep -q '^\['
id=$(curl -fsS -X POST "$QUESTOES/questoes" -H 'Content-Type: application/json' \
  -d '{"enunciado":"Teste de fumaça","tipo":"verdadeiro_falso","gabarito":true,"disciplina":"CI"}' \
  | sed -n 's/.*"id": *"\([^"]*\)".*/\1/p')
test -n "$id"
curl -fsS "$QUESTOES/questoes/$id" | grep -q 'Teste de fumaça'
curl -fsS -X DELETE "$QUESTOES/questoes/$id" > /dev/null

echo "3. API de questões gera o PDF da prova"
tipo=$(curl -fsS -o /dev/null -w '%{content_type}' -X POST "$QUESTOES/gerar-prova" \
  -H 'Content-Type: application/json' \
  -d '{"titulo":"Prova de fumaça","questoes":[{"enunciado":"2+2?","tipo":"multipla-escolha","alternativas":["3","4"]}]}')
test "$tipo" = "application/pdf"

echo "4. API de correção está no ar (rota /processar só aceita POST)"
codigo=$(curl -s -o /dev/null -w '%{http_code}' "$CORRECAO/processar")
test "$codigo" = "405"

echo "OK: os três serviços subiram e responderam."
