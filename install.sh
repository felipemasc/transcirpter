#!/bin/bash

# Script de instalação do Transcripter

set -e

echo "🚀 Instalando Transcripter..."

# Adicionar uv ao PATH se necessário
export PATH="$HOME/.local/bin:$PATH"

# Verificar se uv está instalado
if ! command -v uv &> /dev/null; then
    echo "❌ uv não encontrado. Instalando..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

# Verificar se ffmpeg está instalado
if ! command -v ffmpeg &> /dev/null; then
    echo "❌ ffmpeg não encontrado. Por favor, instale com: brew install ffmpeg"
    exit 1
fi

# Criar ambiente virtual
echo "📦 Criando ambiente virtual..."
uv venv .venv

# Ativar ambiente virtual e instalar dependências
echo "📥 Instalando dependências..."
source .venv/bin/activate
uv pip install -e .

# Criar arquivo .env se não existir
if [ ! -f .env ]; then
    echo "📝 Criando arquivo .env..."
    cat > .env << 'EOF'
GROQ_API_KEY=coloque_sua_chave_groq_aqui
OPENAI_API_KEY=coloque_sua_chave_openai_aqui
EOF
    echo "⚠️  Por favor, edite o arquivo .env e adicione suas chaves de API"
fi

echo "✅ Instalação concluída!"
echo ""
echo "Para usar o Transcripter:"
echo "  1. Edite o arquivo .env com suas chaves de API"
echo "  2. Execute: source .venv/bin/activate && uv run transcripter/main.py"

