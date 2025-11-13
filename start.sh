#!/bin/bash
# Script de inicio rápido para Shopify-Odoo Connector

echo "Starting Shopify-Odoo Connector..."

# Verificar que existe el archivo .env
if [ ! -f .env ]; then
    echo "Error: .env file not found"
    echo "Please copy .env.example to .env and configure your credentials"
    exit 1
fi

# Verificar que Poetry está instalado
if ! command -v poetry &> /dev/null; then
    echo "Error: Poetry is not installed"
    echo "Install it with: curl -sSL https://install.python-poetry.org | python3 -"
    exit 1
fi

# Instalar dependencias si no están instaladas
if [ ! -d ".venv" ]; then
    echo "Installing dependencies..."
    poetry install
fi

# Iniciar la aplicación
echo "Starting FastAPI application..."
poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
