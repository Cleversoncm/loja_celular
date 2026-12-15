#!/bin/bash
set -e

echo "1. Subindo container da Loja de Celulares..."
docker compose up -d --build

echo "2. Aguardando API ficar pronta (Health Check)..."
until curl -s http://localhost:8095/produtos > /dev/null; do
    sleep 1
done

echo "3. Cadastrando estoque inicial..."
curl -s -X POST http://localhost:8095/produtos -H "Content-Type: application/json" \
  -d '{"modelo": "Galaxy S24 256GB", "marca": "Samsung", "preco": 4200.00, "qtd": 4, "minimo": 3, "categoria_id": 1}' > /dev/null

curl -s -X POST http://localhost:8095/produtos -H "Content-Type: application/json" \
  -d '{"modelo": "Capinha Silicone Magsafe", "marca": "Generic", "preco": 45.00, "qtd": 2, "minimo": 5, "categoria_id": 2}' > /dev/null

echo "4. Registrando venda de 2 unidades do Galaxy S24 (deve deixá-lo em estoque crítico!)..."
curl -s -X POST http://localhost:8095/vendas -H "Content-Type: application/json" \
  -d '{"produto_id": 1, "quantidade": 2}'
echo ""

echo "5. Gerando Relatório Gerencial (JOIN + GROUP BY + Reposição):"
curl -s http://localhost:8095/relatorio | python3 -m json.tool
