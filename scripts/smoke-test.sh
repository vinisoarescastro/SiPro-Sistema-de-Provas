#!/usr/bin/env bash
# Teste de fumaça: confirma que os três serviços do SIPRO subiram e respondem.
# Uso: docker compose up -d && scripts/smoke-test.sh
#
# As respostas são guardadas em variáveis antes de conferidas: com
# "curl | grep -q", o grep encerra cedo, o curl recebe SIGPIPE e o
# pipefail faz o teste falhar mesmo com a resposta certa.
set -euo pipefail

QUESTOES=${QUESTOES_URL:-http://127.0.0.1:5001}
CORRECAO=${CORRECAO_URL:-http://127.0.0.1:5000}
FRONTEND=${FRONTEND_URL:-http://127.0.0.1:3000}

falhar() {
  echo "FALHOU: $1" >&2
  exit 1
}

# Espera um serviço aceitar conexões (até 60 s).
esperar() {
  for _ in $(seq 1 30); do
    if curl -s -o /dev/null "$1"; then return 0; fi
    sleep 2
  done
  falhar "$1 não respondeu em 60 s"
}

esperar "$QUESTOES/questoes"
esperar "$CORRECAO/processar"
esperar "$FRONTEND/"

echo "1. Frontend entrega a aplicação React"
pagina=$(curl -fsS "$FRONTEND/")
[[ $pagina == *'<div id="root">'* ]] || falhar "página inicial sem a aplicação React"
# Rota interna da SPA também deve devolver o index.html
pagina=$(curl -fsS "$FRONTEND/qualquer/rota")
[[ $pagina == *'<div id="root">'* ]] || falhar "rota da SPA não devolve o index.html"

echo "2. API de questões lista e grava questões"
lista=$(curl -fsS "$QUESTOES/questoes")
[[ $lista == \[* ]] || falhar "GET /questoes não devolveu uma lista"
criada=$(curl -fsS -X POST "$QUESTOES/questoes" -H 'Content-Type: application/json' \
  -d '{"enunciado":"Teste de fumaça","tipo":"verdadeiro_falso","gabarito":true,"disciplina":"CI"}')
id=$(sed -n 's/.*"id": *"\([^"]*\)".*/\1/p' <<< "$criada")
[[ -n $id ]] || falhar "POST /questoes não devolveu o id: $criada"
buscada=$(curl -fsS "$QUESTOES/questoes/$id")
# Confere pelo id: o Flask escapa os acentos no JSON (ç vira ç).
[[ $buscada == *"$id"* ]] || falhar "questão criada não foi encontrada: $buscada"
curl -fsS -X DELETE "$QUESTOES/questoes/$id" > /dev/null

echo "3. API de questões gera o PDF da prova"
tipo=$(curl -fsS -o /dev/null -w '%{content_type}' -X POST "$QUESTOES/gerar-prova" \
  -H 'Content-Type: application/json' \
  -d '{"titulo":"Prova de fumaça","questoes":[{"enunciado":"2+2?","tipo":"multipla-escolha","alternativas":["3","4"]}]}')
[[ $tipo == application/pdf ]] || falhar "POST /gerar-prova devolveu '$tipo'"

echo "4. API de correção está no ar (rota /processar só aceita POST)"
codigo=$(curl -s -o /dev/null -w '%{http_code}' "$CORRECAO/processar")
[[ $codigo == 405 ]] || falhar "GET /processar devolveu HTTP $codigo"

echo "OK: os três serviços subiram e responderam."
