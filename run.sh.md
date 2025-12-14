# Funcionalidades do Script `run.sh`

## 📋 Visão Geral

O script `run.sh` é um utilitário de inicialização que simplifica a execução do aplicativo **Transcripter**. Ele automatiza todas as etapas necessárias para iniciar o aplicativo, desde a verificação de pré-requisitos até a execução final.

## 🎯 Objetivo

Eliminar a necessidade de executar comandos manuais complexos, permitindo que você inicie o Transcripter com um único comando simples: `./run.sh`

## ✨ Funcionalidades

### 1. Execução de Qualquer Lugar

**O que faz:**
- Permite executar o script de qualquer diretório do sistema
- Não é necessário estar na pasta do projeto para executar
- Funciona com caminho relativo ou absoluto

**Benefício prático:**
```bash
# Funciona mesmo estando em outro diretório
cd ~/Documents
/usr/local/var/www/Transcripter/run.sh
```

### 2. Verificação Automática do Ambiente Virtual

**O que faz:**
- Verifica se o ambiente virtual Python (`.venv`) está instalado
- Se não estiver instalado, exibe mensagem de erro clara
- Fornece instruções sobre como resolver o problema

**Benefício prático:**
- Evita erros confusos de "módulo não encontrado"
- Orienta o usuário sobre o que fazer quando algo está faltando
- Previne tentativas de execução sem as dependências necessárias

**Mensagem exibida:**
```
❌ Ambiente virtual não encontrado!
Execute primeiro: ./install.sh
```

### 3. Verificação Inteligente do Arquivo de Configuração

**O que faz:**
- Verifica se o arquivo `.env` com as chaves de API existe
- Se não existir, exibe um aviso informativo
- Permite que o usuário escolha continuar ou cancelar
- Não bloqueia a execução, apenas avisa

**Benefício prático:**
- Permite testar o aplicativo mesmo sem configurar as APIs imediatamente
- Avisa sobre funcionalidades que não estarão disponíveis
- Dá flexibilidade ao usuário para decidir se quer continuar

**Interação:**
```
⚠️  Arquivo .env não encontrado!
Crie o arquivo .env com suas chaves de API (GROQ_API_KEY e OPENAI_API_KEY)
Deseja continuar mesmo assim? (s/N): 
```

### 4. Ativação Automática do Ambiente Virtual

**O que faz:**
- Ativa automaticamente o ambiente virtual Python
- Configura o ambiente para usar as dependências corretas do projeto
- Garante que todas as bibliotecas necessárias estejam disponíveis

**Benefício prático:**
- Não precisa lembrar de executar `source .venv/bin/activate`
- Não precisa se preocupar com conflitos de versões
- Garante que o aplicativo use as dependências corretas

### 5. Execução Otimizada do Aplicativo

**O que faz:**
- Inicia o aplicativo Transcripter automaticamente
- Executa de forma eficiente, economizando recursos do sistema
- Permite que o aplicativo receba sinais corretamente (Ctrl+C funciona)

**Benefício prático:**
- Inicia o aplicativo imediatamente após todas as verificações
- Uso otimizado de memória
- Controle total sobre o aplicativo (pode encerrar com Ctrl+C)

### 6. Parada Automática em Caso de Erro

**O que faz:**
- Interrompe a execução imediatamente se algo der errado
- Não continua tentando executar após um erro crítico
- Exibe mensagens de erro claras

**Benefício prático:**
- Evita estados inconsistentes
- Facilita identificar problemas
- Não gera erros em cascata confusos

## 🚀 Como Usar

### Uso Básico

Execute o script de dentro da pasta do projeto:

```bash
./run.sh
```

### Uso de Qualquer Lugar

Execute o script de qualquer diretório usando o caminho completo:

```bash
/usr/local/var/www/Transcripter/run.sh
```

## 📝 Fluxo de Funcionamento

Quando você executa o script, ele:

1. ✅ **Detecta** onde está localizado
2. ✅ **Navega** para o diretório do projeto
3. ✅ **Verifica** se o ambiente virtual existe
4. ✅ **Verifica** se o arquivo `.env` existe (opcional)
5. ✅ **Ativa** o ambiente virtual automaticamente
6. ✅ **Inicia** o aplicativo Transcripter

## 💡 Vantagens de Usar o Script

### Antes (sem o script):
```bash
cd /usr/local/var/www/Transcripter
source .venv/bin/activate
transcripter
```

**Problemas:**
- ❌ Precisa lembrar do caminho completo
- ❌ Precisa ativar o ambiente virtual manualmente
- ❌ Não verifica se tudo está configurado
- ❌ Precisa estar no diretório correto

### Agora (com o script):
```bash
./run.sh
```

**Benefícios:**
- ✅ Um único comando simples
- ✅ Funciona de qualquer lugar
- ✅ Verifica tudo automaticamente
- ✅ Mensagens claras sobre problemas
- ✅ Ativação automática do ambiente

## 🎯 Casos de Uso

### Caso 1: Primeira Execução
**Situação:** Você acabou de instalar o projeto

**O que acontece:**
- Script verifica o ambiente virtual
- Se não existir, orienta a executar `./install.sh`
- Evita erros confusos

### Caso 2: Execução Normal
**Situação:** Tudo está configurado corretamente

**O que acontece:**
- Script verifica tudo rapidamente
- Ativa o ambiente virtual
- Inicia o aplicativo imediatamente

### Caso 3: Arquivo .env Faltando
**Situação:** Você ainda não configurou as chaves de API

**O que acontece:**
- Script detecta a ausência do arquivo
- Avisa sobre funcionalidades que não estarão disponíveis
- Pergunta se deseja continuar mesmo assim
- Permite testar outras funcionalidades

### Caso 4: Execução de Outro Diretório
**Situação:** Você está em outro diretório e quer executar o Transcripter

**O que acontece:**
- Script detecta automaticamente sua localização
- Navega para o diretório correto
- Executa normalmente como se você estivesse na pasta do projeto

## ⚙️ Pré-requisitos

Para que o script funcione, você precisa ter:

1. **Ambiente virtual criado** (execute `./install.sh` se não tiver)
2. **Dependências instaladas** (feito automaticamente pelo `install.sh`)
3. **Arquivo .env** (opcional, mas recomendado para funcionalidades completas)

## 🔍 O que o Script NÃO Faz

Para evitar confusão, o script **não**:

- ❌ Instala dependências (use `./install.sh` para isso)
- ❌ Cria o ambiente virtual (use `./install.sh` para isso)
- ❌ Cria o arquivo `.env` automaticamente
- ❌ Modifica configurações do sistema
- ❌ Requer permissões especiais (além de execução)

## 🛠️ Resolução de Problemas

### Problema: "Ambiente virtual não encontrado"

**Solução:**
```bash
./install.sh
```

### Problema: "Arquivo .env não encontrado"

**Solução:** O script permite continuar, mas para funcionalidades completas, crie o arquivo:
```bash
cat > .env << EOF
GROQ_API_KEY=sua_chave_groq
OPENAI_API_KEY=sua_chave_openai
EOF
```

### Problema: "Permissão negada"

**Solução:**
```bash
chmod +x run.sh
```

### Problema: "comando transcripter não encontrado"

**Solução:** Execute a instalação:
```bash
./install.sh
```

## 📊 Comparação de Experiência

| Aspecto | Sem Script | Com Script |
|---------|-----------|------------|
| **Comandos necessários** | 3 comandos | 1 comando |
| **Lembrar caminho** | Sim | Não |
| **Ativar ambiente virtual** | Manual | Automático |
| **Verificar pré-requisitos** | Manual | Automático |
| **Executar de outro diretório** | Não funciona | Funciona |
| **Mensagens de erro** | Genéricas | Específicas e úteis |

## 🎓 Resumo das Funcionalidades

O script `run.sh` oferece:

1. **Automação completa** - Um comando faz tudo
2. **Validação inteligente** - Verifica pré-requisitos automaticamente
3. **Portabilidade** - Funciona de qualquer lugar
4. **Feedback claro** - Mensagens úteis sobre o que está acontecendo
5. **Flexibilidade** - Permite continuar mesmo sem algumas configurações
6. **Segurança** - Para imediatamente em caso de erro crítico
7. **Eficiência** - Execução otimizada do aplicativo

## 🚦 Status de Execução

O script pode terminar com diferentes resultados:

- ✅ **Sucesso:** Aplicativo inicia normalmente
- ⚠️ **Aviso:** Arquivo `.env` não encontrado, mas continua
- ❌ **Erro:** Ambiente virtual não encontrado, execução interrompida
- ❌ **Erro:** Usuário cancelou quando perguntado sobre `.env`
