# transcripter

Transcripter é um sistema de terminal completo para transcrição e análise de áudios e vídeos. Com ele, você pode:
- Gravar e transcrever áudio do microfone
- Gravar e transcrever o áudio do sistema (reuniões, vídeos, etc.)
- Baixar e transcrever o áudio de vídeos do YouTube
- **Extrair áudio de arquivos de vídeo** (MP4, MKV, AVI, MOV, etc.)
- **Selecionar e transcrever arquivos de áudio** da pasta `audios/`
- **Processar arquivos grandes automaticamente** (divide em pedaços de ~25 MB)
- Consultar e gerenciar um histórico de transcrições
- Analisar qualquer transcrição com IA conversacional (chat com contexto)
- Deletar transcrições específicas
Tudo isso em uma interface interativa e amigável no terminal.

## 🆕 Novas Funcionalidades

### Extração de Áudio de Vídeo
- Suporta múltiplos formatos: MP4, MKV, AVI, MOV, WMV, FLV, WEBM, M4V
- Busca arquivos de vídeo na pasta do projeto e subpastas
- Extrai áudio automaticamente e salva na pasta `audios/`
- Opção de transcrever imediatamente após extração

### Seleção de Arquivos de Áudio
- Lista todos os arquivos de áudio da pasta `audios/`
- Mostra tamanho de cada arquivo
- Suporta: WAV, MP3, M4A, FLAC, OGG, WEBM, MP4, MKV
- Processamento automático (acelera 1.5x para reduzir tamanho)

### Processamento Inteligente de Arquivos Grandes
- **Divisão automática**: Arquivos maiores que 25 MB são divididos automaticamente
- **Processamento otimizado**: Cada pedaço é acelerado em 1.5x e otimizado
- **Transcrição em pedaços**: Cada segmento é transcrito separadamente
- **Concatenação automática**: Todas as transcrições são unidas em um texto completo
- **Feedback detalhado**: Mostra progresso de cada pedaço processado
- **Limpeza automática**: Remove arquivos temporários após processamento

---

![Demonstração do sistema](media/transcripter.gif)

---

## Instalação

### 1. Clone o projeto e entre na pasta
```bash
git clone https://github.com/rtadewald/transcripter.git
cd transcripter
```

### 2. Instale as dependências com [uv](https://github.com/astral-sh/uv)
```bash
uv venv
source .venv/bin/activate  # ou .venv\Scripts\activate no Windows
uv pip install -e .
```

### 3. Instale o ffmpeg
- **macOS:**
  ```bash
  brew install ffmpeg
  ```
- **Windows:**
  Baixe em https://ffmpeg.org/download.html e adicione o binário ao PATH.

### 4. Instale o BlackHole (para capturar áudio do sistema)
- **macOS:**
  1. Baixe em https://existential.audio/blackhole/
  2. Instale e crie um Multi-Output Device no Utilitário de Áudio MIDI, incluindo BlackHole e seus alto-falantes/fones.
  3. Defina o Multi-Output Device como saída padrão do sistema.
- **Windows:**
  Use [VB-Cable](https://vb-audio.com/Cable/) ou [VoiceMeeter](https://vb-audio.com/Voicemeeter/) para criar um dispositivo de áudio virtual e roteie o áudio do sistema para ele.

### 5. Crie o arquivo `.env` com suas chaves de API
Crie um arquivo chamado `.env` na raiz do projeto com o seguinte conteúdo:
```
GROQ_API_KEY=coloque_sua_chave_groq_aqui
OPENAI_API_KEY=coloque_sua_chave_openai_aqui
```
- `GROQ_API_KEY`: Necessária para transcrição com Whisper (Groq)
- `OPENAI_API_KEY`: Necessária para análise com IA (agente conversacional)

### 6. Outras dependências
- Python 3.8+

---

## Como usar

### Menu Principal

Ao executar o programa, você verá o menu principal com as seguintes opções:

1. **Nova gravação** - Escolha a fonte do áudio:
   - **YouTube**: Cole a URL do vídeo do YouTube
   - **Microfone**: Grave áudio do seu microfone
   - **Tela**: Grave áudio do sistema (requer BlackHole no macOS)
   - **Arquivo de áudio**: Selecione um arquivo da pasta `audios/`
   - **Extrair áudio de 
   vídeo**: Selecione um arquivo de vídeo para extrair o áudio
   
2. **Análise de transcrições** - Gerencie e analise transcrições salvas:
   - Análise com IA (chat conversacional)
   - Acessar transcrição completa
   - Deletar transcrição

### Processamento de Arquivos Grandes

Quando você seleciona um arquivo de áudio grande (>25 MB), o sistema:

1. **Detecta automaticamente** o tamanho do arquivo
2. **Calcula a duração** e divide em segmentos de ~25 MB
3. **Mostra informações**:
   - Duração total
   - Número de pedaços
   - Tamanho por pedaço
4. **Processa cada pedaço**:
   - Extrai segmento do áudio original
   - Acelera em 1.5x (reduz tamanho)
   - Otimiza para transcrição (16kHz, mono)
   - Transcreve com Groq/Whisper
   - Mostra progresso em tempo real
5. **Concatena** todas as transcrições em um texto completo
6. **Limpa** arquivos temporários automaticamente

### Pasta `audios/`

A pasta `audios/` é criada automaticamente na raiz do projeto. Você pode:
- Colocar seus arquivos de áudio lá para transcrever
- Os arquivos extraídos de vídeos são salvos lá automaticamente
- A pasta aceita múltiplos formatos de áudio

## Como rodar

Ative o ambiente virtual e execute:
```bash
uv run transcripter/main.py
```

Siga o menu interativo para gravar, transcrever, analisar e gerenciar suas transcrições.

---

## Observações
- Para transcrever áudio do sistema (reuniões, vídeos, etc.), é necessário configurar corretamente o dispositivo virtual (BlackHole no macOS, VB-Cable/VoiceMeeter no Windows).
- O sistema salva o histórico em `transcricoes.json` na raiz do projeto.
- Para usar a análise com IA, configure corretamente o agente no código e sua chave de API.
- Arquivos grandes são processados automaticamente em pedaços menores para evitar erros da API.
- A pasta `audios/` é criada automaticamente quando necessário.
