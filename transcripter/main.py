import os, tempfile, uuid, subprocess, glob
from datetime import datetime
from tinydb import TinyDB
from groq import Groq
import sounddevice as sd
import soundfile as sf
from pytubefix import YouTube
from pytubefix.exceptions import LiveStreamEnded, VideoUnavailable, AgeRestrictedError, VideoPrivate
import numpy as np

import questionary
from rich.console import Console
from rich.table import Table

from agno.agent import Agent
from agno.models.openai import OpenAIChat

from dotenv import load_dotenv
load_dotenv()

db = TinyDB("transcricoes.json")
# Inicializar cliente Groq com chave explícita para garantir autenticação
groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    raise ValueError("GROQ_API_KEY não encontrada no arquivo .env. Por favor, configure a chave.")
client = Groq(api_key=groq_api_key)
console = Console()



def baixar_youtube(url):
    """
    Baixa vídeo do YouTube, extrai áudio e acelera em 1.5x para reduzir tamanho.
    """
    # Limpar URL de parâmetros extras que podem causar problemas
    clean_url = url.split('&')[0] if '&' in url else url
    
    console.print("[yellow]Conectando ao YouTube...[/yellow]")
    
    try:
        # Criar objeto YouTube com opções para contornar restrições
        yt = YouTube(clean_url, use_oauth=False, allow_oauth_cache=True)
        
        # Verificar disponibilidade
        console.print("[yellow]Verificando disponibilidade do vídeo...[/yellow]")
        yt.check_availability()
        
        console.print(f"[cyan]Vídeo: {yt.title}[/cyan]")
        console.print(f"[cyan]Duração: {yt.length // 60}min {yt.length % 60}s[/cyan]")
        
    except LiveStreamEnded as e:
        console.print(f"[red]❌ Erro: Este vídeo é uma live stream que já terminou.[/red]")
        console.print(f"[yellow]Video ID: {e.video_id}[/yellow]")
        console.print("[yellow]Tente usar um vídeo normal (não live stream).[/yellow]")
        raise ValueError("Live stream encerrada não pode ser baixada")
        
    except AgeRestrictedError as e:
        console.print(f"[red]❌ Erro: Vídeo com restrição de idade.[/red]")
        console.print("[yellow]Este vídeo requer verificação de idade e não pode ser baixado automaticamente.[/yellow]")
        raise ValueError("Vídeo com restrição de idade")
        
    except VideoPrivate as e:
        console.print(f"[red]❌ Erro: Vídeo privado ou não disponível.[/red]")
        raise ValueError("Vídeo privado ou não disponível")
        
    except VideoUnavailable as e:
        console.print(f"[red]❌ Erro: Vídeo não disponível.[/red]")
        console.print(f"[yellow]Motivo: {e}[/yellow]")
        raise ValueError("Vídeo não disponível")
        
    except Exception as e:
        console.print(f"[red]❌ Erro ao acessar vídeo: {type(e).__name__}[/red]")
        console.print(f"[yellow]Detalhes: {str(e)}[/yellow]")
        raise
    
    # Baixar áudio para arquivo temporário (formato original do YouTube)
    temp_file = f"{uuid.uuid4()}.webm"
    console.print("[yellow]Baixando áudio do YouTube...[/yellow]")
    
    try:
        # Tentar obter streams de áudio
        audio_streams = yt.streams.filter(only_audio=True)
        
        if not audio_streams:
            console.print("[red]❌ Nenhum stream de áudio disponível.[/red]")
            raise ValueError("Nenhum stream de áudio disponível")
        
        # Tentar diferentes estratégias de download
        stream = None
        
        # Estratégia 1: Melhor qualidade de áudio (maior bitrate)
        try:
            # Ordenar por bitrate e pegar o maior
            sorted_streams = sorted(audio_streams, key=lambda s: s.bitrate if s.bitrate else 0, reverse=True)
            if sorted_streams:
                stream = sorted_streams[0]
                console.print(f"[cyan]Usando stream: {stream.abr if hasattr(stream, 'abr') else 'melhor qualidade'}[/cyan]")
        except Exception as e:
            console.print(f"[yellow]Tentando estratégia alternativa...[/yellow]")
        
        # Estratégia 2: Primeiro stream disponível
        if not stream:
            stream = audio_streams.first()
            console.print("[yellow]Usando primeiro stream disponível[/yellow]")
        
        if not stream:
            raise ValueError("Não foi possível encontrar stream de áudio")
        
        # Download com tratamento de erro
        console.print("[yellow]Iniciando download...[/yellow]")
        stream.download(filename=temp_file)
        console.print("[green]✓ Download concluído![/green]")
        
    except Exception as e:
        console.print(f"[red]❌ Erro ao baixar áudio: {type(e).__name__}[/red]")
        console.print(f"[yellow]Detalhes: {str(e)}[/yellow]")
        raise
    
    # Processar com ffmpeg: acelerar 1.5x e otimizar
    output_file = f"{uuid.uuid4()}.wav"
    console.print("[yellow]Processando áudio (acelerando 1.5x para reduzir tamanho)...[/yellow]")
    
    try:
        # Acelerar áudio em 1.5x usando atempo (mantém pitch)
        # Reduzir sample rate para 16kHz (suficiente para transcrição)
        # Converter para mono (reduz tamanho)
        subprocess.run([
            'ffmpeg', '-i', temp_file,
            '-filter:a', 'atempo=1.5',  # Acelerar 1.5x sem mudar pitch
            '-ar', '16000',  # Sample rate 16kHz (otimizado para Whisper)
            '-ac', '1',  # Mono
            '-y',  # Sobrescrever se existir
            output_file
        ], check=True, capture_output=True)
        
        # Limpar arquivo temporário
        if os.path.exists(temp_file):
            os.remove(temp_file)
        
        console.print("[green]✓ Áudio processado com sucesso![/green]")
        return output_file, yt.title
        
    except subprocess.CalledProcessError as e:
        # Se falhar, tentar sem otimizações extras (apenas acelerar)
        console.print("[yellow]Tentando processamento alternativo...[/yellow]")
        try:
            subprocess.run([
                'ffmpeg', '-i', temp_file,
                '-filter:a', 'atempo=1.5',
                '-y', output_file
            ], check=True, capture_output=True)
            
            if os.path.exists(temp_file):
                os.remove(temp_file)
            
            console.print("[green]✓ Áudio processado com sucesso![/green]")
            return output_file, yt.title
        except:
            # Se ainda falhar, usar arquivo original
            if os.path.exists(temp_file):
                os.rename(temp_file, output_file)
            console.print("[yellow]⚠ Usando áudio original (sem aceleração)[/yellow]")
            return output_file, yt.title
    except Exception as e:
        # Em caso de erro, limpar e relançar
        if os.path.exists(temp_file):
            os.remove(temp_file)
        raise

def gravar_audio(msg):
    print(msg)
    grava = []
    try:
        with sd.InputStream(samplerate=48000, channels=1) as s:
            while True: 
                grava.append(s.read(1024)[0])
    except KeyboardInterrupt:
        print("\nGravação interrompida.")

    f = tempfile.mktemp(suffix=".wav")
    if grava: 
        sf.write(f, np.vstack(grava), 48000)
    return f

def gravar_tela():
    print("Gravando áudio do sistema (BlackHole)... pressione Ctrl+C para pausar.")
    import subprocess, time
    audio = tempfile.mktemp(suffix=".wav")
    cmd = [
        'ffmpeg', '-f', 'avfoundation', '-i', ':1', '-ac', '1', '-ar', '48000', '-y', audio
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        proc.wait()
    except KeyboardInterrupt:
        print("\nGravação interrompida pelo usuário.")
        proc.terminate()
        proc.wait()
    try:
        time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    return audio

def processar_audio_arquivo(audio_path):
    """
    Processa arquivo de áudio: acelera 1.5x e otimiza para transcrição.
    """
    output_file = f"{uuid.uuid4()}.wav"
    console.print("[yellow]Processando áudio (acelerando 1.5x para reduzir tamanho)...[/yellow]")
    
    try:
        # Acelerar áudio em 1.5x usando atempo (mantém pitch)
        # Reduzir sample rate para 16kHz (suficiente para transcrição)
        # Converter para mono (reduz tamanho)
        subprocess.run([
            'ffmpeg', '-i', audio_path,
            '-filter:a', 'atempo=1.5',  # Acelerar 1.5x sem mudar pitch
            '-ar', '16000',  # Sample rate 16kHz (otimizado para Whisper)
            '-ac', '1',  # Mono
            '-y',  # Sobrescrever se existir
            output_file
        ], check=True, capture_output=True)
        
        console.print("[green]✓ Áudio processado com sucesso![/green]")
        return output_file
        
    except subprocess.CalledProcessError as e:
        # Se falhar, tentar sem otimizações extras (apenas acelerar)
        console.print("[yellow]Tentando processamento alternativo...[/yellow]")
        try:
            subprocess.run([
                'ffmpeg', '-i', audio_path,
                '-filter:a', 'atempo=1.5',
                '-y', output_file
            ], check=True, capture_output=True)
            
            console.print("[green]✓ Áudio processado com sucesso![/green]")
            return output_file
        except:
            # Se ainda falhar, usar arquivo original
            console.print("[yellow]⚠ Usando áudio original (sem aceleração)[/yellow]")
            return audio_path
    except Exception as e:
        console.print(f"[yellow]⚠ Erro ao processar, usando arquivo original: {e}[/yellow]")
        return audio_path

def listar_arquivos_audio():
    """
    Lista arquivos de áudio na pasta 'audios'.
    """
    audios_dir = "audios"
    
    # Criar pasta se não existir
    if not os.path.exists(audios_dir):
        os.makedirs(audios_dir)
        console.print(f"[yellow]Pasta '{audios_dir}' criada.[/yellow]")
        return []
    
    # Extensões de áudio suportadas
    extensoes = ['*.wav', '*.mp3', '*.m4a', '*.flac', '*.ogg', '*.webm', '*.mp4', '*.mkv']
    arquivos = []
    
    for ext in extensoes:
        arquivos.extend(glob.glob(os.path.join(audios_dir, ext)))
        arquivos.extend(glob.glob(os.path.join(audios_dir, ext.upper())))
    
    # Ordenar por nome
    arquivos.sort()
    
    return arquivos

def selecionar_arquivo_audio():
    """
    Permite ao usuário selecionar um arquivo de áudio da pasta 'audios'.
    """
    console.clear()
    console.print("[bold cyan]Seleção de Arquivo de Áudio[/bold cyan]")
    console.rule("Arquivos Disponíveis")
    
    arquivos = listar_arquivos_audio()
    
    if not arquivos:
        console.print("[yellow]Nenhum arquivo de áudio encontrado na pasta 'audios'.[/yellow]")
        console.print("[yellow]Coloque seus arquivos de áudio na pasta 'audios' e tente novamente.[/yellow]")
        input("\nPressione ENTER para voltar...")
        return None
    
    # Criar lista de opções com informações dos arquivos
    opcoes = []
    for i, arquivo in enumerate(arquivos, 1):
        nome = os.path.basename(arquivo)
        tamanho = os.path.getsize(arquivo)
        tamanho_mb = tamanho / (1024 * 1024)
        opcoes.append(f"{i}. {nome} ({tamanho_mb:.2f} MB)")
    
    opcoes.append(f"{len(arquivos) + 1}. Voltar")
    
    escolha = questionary.select(
        "Selecione o arquivo de áudio:",
        choices=opcoes
    ).ask()
    
    if not escolha or escolha.endswith("Voltar"):
        return None
    
    # Extrair número da escolha
    try:
        num = int(escolha.split('.')[0])
        if 1 <= num <= len(arquivos):
            arquivo_selecionado = arquivos[num - 1]
            console.print(f"[green]✓ Arquivo selecionado: {os.path.basename(arquivo_selecionado)}[/green]")
            return arquivo_selecionado
    except:
        pass
    
    return None

def listar_arquivos_video():
    """
    Lista arquivos de vídeo na pasta atual e subpastas.
    """
    # Extensões de vídeo suportadas
    extensoes = ['*.mp4', '*.mkv', '*.avi', '*.mov', '*.wmv', '*.flv', '*.webm', '*.m4v']
    arquivos = []
    
    # Buscar na pasta atual
    for ext in extensoes:
        arquivos.extend(glob.glob(ext))
        arquivos.extend(glob.glob(ext.upper()))
    
    # Buscar em subpastas (exceto audios)
    for ext in extensoes:
        arquivos.extend(glob.glob(f"**/{ext}", recursive=True))
        arquivos.extend(glob.glob(f"**/{ext.upper()}", recursive=True))
    
    # Filtrar arquivos da pasta audios
    arquivos = [f for f in arquivos if 'audios' not in f]
    
    # Ordenar por nome
    arquivos.sort()
    
    return arquivos

def selecionar_arquivo_video():
    """
    Permite ao usuário selecionar um arquivo de vídeo para extrair áudio.
    """
    console.clear()
    console.print("[bold cyan]Extração de Áudio de Vídeo[/bold cyan]")
    console.rule("Arquivos de Vídeo Disponíveis")
    
    arquivos = listar_arquivos_video()
    
    if not arquivos:
        console.print("[yellow]Nenhum arquivo de vídeo encontrado.[/yellow]")
        console.print("[yellow]Coloque seus arquivos de vídeo na pasta do projeto e tente novamente.[/yellow]")
        input("\nPressione ENTER para voltar...")
        return None
    
    # Criar lista de opções com informações dos arquivos
    opcoes = []
    for i, arquivo in enumerate(arquivos, 1):
        nome = os.path.basename(arquivo)
        caminho = os.path.dirname(arquivo) if os.path.dirname(arquivo) else "."
        tamanho = os.path.getsize(arquivo)
        tamanho_mb = tamanho / (1024 * 1024)
        opcoes.append(f"{i}. {nome} ({tamanho_mb:.2f} MB) - {caminho}")
    
    opcoes.append(f"{len(arquivos) + 1}. Voltar")
    
    escolha = questionary.select(
        "Selecione o arquivo de vídeo:",
        choices=opcoes
    ).ask()
    
    if not escolha or escolha.endswith("Voltar"):
        return None
    
    # Extrair número da escolha
    try:
        num = int(escolha.split('.')[0])
        if 1 <= num <= len(arquivos):
            arquivo_selecionado = arquivos[num - 1]
            console.print(f"[green]✓ Arquivo selecionado: {os.path.basename(arquivo_selecionado)}[/green]")
            return arquivo_selecionado
    except:
        pass
    
    return None

def extrair_audio_video(arquivo_video):
    """
    Extrai áudio de um arquivo de vídeo e salva na pasta 'audios'.
    """
    console.print(f"[yellow]Extraindo áudio de: {os.path.basename(arquivo_video)}...[/yellow]")
    
    # Garantir que a pasta audios existe
    audios_dir = "audios"
    if not os.path.exists(audios_dir):
        os.makedirs(audios_dir)
    
    # Nome do arquivo de saída (mesmo nome do vídeo, mas com extensão .wav)
    nome_base = os.path.splitext(os.path.basename(arquivo_video))[0]
    arquivo_saida = os.path.join(audios_dir, f"{nome_base}.wav")
    
    # Se o arquivo já existir, adicionar timestamp
    if os.path.exists(arquivo_saida):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        arquivo_saida = os.path.join(audios_dir, f"{nome_base}_{timestamp}.wav")
    
    try:
        # Extrair áudio usando ffmpeg
        # -i: arquivo de entrada
        # -vn: sem vídeo
        # -acodec pcm_s16le: codec PCM 16-bit
        # -ar 44100: sample rate 44.1kHz
        # -ac 2: estéreo
        subprocess.run([
            'ffmpeg', '-i', arquivo_video,
            '-vn',  # Sem vídeo
            '-acodec', 'pcm_s16le',  # Codec PCM 16-bit
            '-ar', '44100',  # Sample rate 44.1kHz
            '-ac', '2',  # Estéreo
            '-y',  # Sobrescrever se existir
            arquivo_saida
        ], check=True, capture_output=True)
        
        console.print(f"[green]✓ Áudio extraído com sucesso![/green]")
        console.print(f"[cyan]Salvo em: {arquivo_saida}[/cyan]")
        
        # Mostrar informações do arquivo
        tamanho = os.path.getsize(arquivo_saida)
        tamanho_mb = tamanho / (1024 * 1024)
        console.print(f"[cyan]Tamanho: {tamanho_mb:.2f} MB[/cyan]")
        
        return arquivo_saida
        
    except subprocess.CalledProcessError as e:
        console.print(f"[red]❌ Erro ao extrair áudio: {e}[/red]")
        # Tentar método alternativo (mais simples)
        console.print("[yellow]Tentando método alternativo...[/yellow]")
        try:
            subprocess.run([
                'ffmpeg', '-i', arquivo_video,
                '-vn',  # Sem vídeo
                '-acodec', 'copy',  # Copiar codec original
                '-y',  # Sobrescrever se existir
                arquivo_saida
            ], check=True, capture_output=True)
            
            console.print(f"[green]✓ Áudio extraído com sucesso![/green]")
            console.print(f"[cyan]Salvo em: {arquivo_saida}[/cyan]")
            return arquivo_saida
        except Exception as e2:
            console.print(f"[red]❌ Erro ao extrair áudio: {e2}[/red]")
            raise
    except Exception as e:
        console.print(f"[red]❌ Erro inesperado: {e}[/red]")
        raise

def obter_duracao_audio(arquivo):
    """
    Obtém a duração do arquivo de áudio em segundos usando ffprobe.
    """
    try:
        result = subprocess.run([
            'ffprobe', '-v', 'error', '-show_entries',
            'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1',
            arquivo
        ], capture_output=True, text=True, check=True)
        return float(result.stdout.strip())
    except Exception as e:
        console.print(f"[yellow]⚠ Não foi possível obter duração: {e}[/yellow]")
        return None

def calcular_tamanho_estimado_segmento(duracao_segundos, bitrate_kbps=128):
    """
    Calcula o tamanho estimado de um segmento de áudio em bytes.
    """
    # Tamanho = duração * bitrate / 8 (bits para bytes)
    tamanho_bytes = (duracao_segundos * bitrate_kbps * 1000) / 8
    return tamanho_bytes

def calcular_segmentos(arquivo, tamanho_max_mb=25):
    """
    Calcula quantos segmentos são necessários e a duração de cada um.
    """
    duracao_total = obter_duracao_audio(arquivo)
    if not duracao_total:
        # Se não conseguir obter duração, estimar baseado no tamanho do arquivo
        tamanho_arquivo = os.path.getsize(arquivo)
        # Estimativa: 1 MB ≈ 1 minuto de áudio (bitrate médio)
        duracao_total = (tamanho_arquivo / (1024 * 1024)) * 60
    
    tamanho_arquivo = os.path.getsize(arquivo)
    tamanho_max_bytes = tamanho_max_mb * 1024 * 1024
    
    if tamanho_arquivo <= tamanho_max_bytes:
        return [(0, duracao_total)], duracao_total
    
    # Calcular número de segmentos necessários
    num_segmentos = int((tamanho_arquivo / tamanho_max_bytes) + 1)
    duracao_segmento = duracao_total / num_segmentos
    
    # Criar lista de segmentos (início, fim)
    segmentos = []
    for i in range(num_segmentos):
        inicio = i * duracao_segmento
        fim = min((i + 1) * duracao_segmento, duracao_total)
        segmentos.append((inicio, fim))
    
    return segmentos, duracao_total

def extrair_segmento_audio(arquivo_original, inicio_seg, fim_seg, arquivo_saida):
    """
    Extrai um segmento de áudio usando ffmpeg.
    """
    try:
        subprocess.run([
            'ffmpeg', '-i', arquivo_original,
            '-ss', str(inicio_seg),  # Início do segmento
            '-t', str(fim_seg - inicio_seg),  # Duração do segmento
            '-acodec', 'copy',  # Copiar codec (mais rápido)
            '-y',  # Sobrescrever
            arquivo_saida
        ], check=True, capture_output=True)
        return True
    except Exception as e:
        console.print(f"[red]❌ Erro ao extrair segmento: {e}[/red]")
        return False

def transcrever_segmento(arquivo_segmento, pedaco_num, total_pedacos):
    """
    Transcreve um segmento de áudio.
    """
    try:
        tamanho_mb = os.path.getsize(arquivo_segmento) / (1024 * 1024)
        console.print(f"[cyan]  Pedaço {pedaco_num}/{total_pedacos} ({tamanho_mb:.2f} MB) - Enviando para transcrição...[/cyan]")
        
        with open(arquivo_segmento, "rb") as file:
            transcription = client.audio.transcriptions.create(
                file=(arquivo_segmento, file.read()),
                model="whisper-large-v3-turbo",
                response_format="verbose_json",
                timestamp_granularities=["word"],
            )
            texto = transcription.text
            console.print(f"[green]  ✓ Pedaço {pedaco_num}/{total_pedacos} transcrito ({len(texto)} caracteres)[/green]")
            return texto
    except Exception as e:
        console.print(f"[red]  ❌ Erro ao transcrever pedaço {pedaco_num}: {e}[/red]")
        return ""

def transcrever_arquivo_grande(audio_path):
    """
    Transcreve arquivo grande dividindo em pedaços de ~25 MB.
    """
    tamanho_arquivo = os.path.getsize(audio_path)
    tamanho_mb = tamanho_arquivo / (1024 * 1024)
    
    console.print(f"\n[bold yellow]📊 Arquivo grande detectado: {tamanho_mb:.2f} MB[/bold yellow]")
    console.print("[yellow]Dividindo em pedaços menores para transcrição...[/yellow]\n")
    
    # Calcular segmentos
    segmentos, duracao_total = calcular_segmentos(audio_path, tamanho_max_mb=25)
    num_segmentos = len(segmentos)
    
    console.print(f"[cyan]📋 Informações do processamento:[/cyan]")
    console.print(f"  • Duração total: {duracao_total/60:.1f} minutos")
    console.print(f"  • Número de pedaços: {num_segmentos}")
    console.print(f"  • Tamanho máximo por pedaço: ~25 MB")
    console.print(f"  • Duração por pedaço: ~{duracao_total/num_segmentos/60:.1f} minutos\n")
    
    transcricoes = []
    arquivos_temporarios = []
    
    try:
        for i, (inicio, fim) in enumerate(segmentos, 1):
            console.print(f"[bold cyan]🔄 Processando pedaço {i}/{num_segmentos}[/bold cyan]")
            console.print(f"  • Tempo: {inicio/60:.1f}min - {fim/60:.1f}min ({fim-inicio:.1f}s)")
            
            # Extrair segmento
            arquivo_segmento = f"{uuid.uuid4()}_pedaco_{i}.wav"
            console.print(f"  • Extraindo segmento...")
            
            if not extrair_segmento_audio(audio_path, inicio, fim, arquivo_segmento):
                console.print(f"[red]  ❌ Falha ao extrair segmento {i}[/red]")
                continue
            
            arquivos_temporarios.append(arquivo_segmento)
            tamanho_seg = os.path.getsize(arquivo_segmento) / (1024 * 1024)
            console.print(f"  • Segmento extraído: {tamanho_seg:.2f} MB")
            
            # Processar segmento (acelerar 1.5x se necessário)
            arquivo_processado = processar_audio_arquivo(arquivo_segmento)
            if arquivo_processado != arquivo_segmento:
                arquivos_temporarios.append(arquivo_processado)
            
            # Verificar tamanho do arquivo processado
            tamanho_processado = os.path.getsize(arquivo_processado) / (1024 * 1024)
            console.print(f"  • Após processamento: {tamanho_processado:.2f} MB")
            
            # Se ainda for muito grande, dividir mais
            if tamanho_processado > 25:
                console.print(f"[yellow]  ⚠ Pedaço ainda grande, dividindo mais...[/yellow]")
                # Dividir este segmento em sub-segmentos
                duracao_seg = fim - inicio
                num_sub = int((tamanho_processado / 25) + 1)
                duracao_sub = duracao_seg / num_sub
                
                for j in range(num_sub):
                    inicio_sub = inicio + (j * duracao_sub)
                    fim_sub = min(inicio + ((j + 1) * duracao_sub), fim)
                    arquivo_sub = f"{uuid.uuid4()}_sub_{i}_{j}.wav"
                    
                    if extrair_segmento_audio(audio_path, inicio_sub, fim_sub, arquivo_sub):
                        arquivo_sub_processado = processar_audio_arquivo(arquivo_sub)
                        if arquivo_sub_processado != arquivo_sub:
                            arquivos_temporarios.append(arquivo_sub_processado)
                        texto_sub = transcrever_segmento(arquivo_sub_processado, f"{i}.{j+1}", f"{num_segmentos}.{num_sub}")
                        transcricoes.append(texto_sub)
                        
                        # Limpar
                        if os.path.exists(arquivo_sub):
                            os.remove(arquivo_sub)
                        if arquivo_sub_processado != arquivo_sub and os.path.exists(arquivo_sub_processado):
                            os.remove(arquivo_sub_processado)
                continue
            
            # Transcrever segmento
            texto = transcrever_segmento(arquivo_processado, i, num_segmentos)
            transcricoes.append(texto)
            
            # Progresso
            progresso = (i / num_segmentos) * 100
            console.print(f"[green]  ✓ Progresso: {progresso:.1f}% ({i}/{num_segmentos})[/green]\n")
        
        # Concatenar transcrições
        console.print("[bold cyan]📝 Concatenando transcrições...[/bold cyan]")
        texto_completo = " ".join(transcricoes)
        
        console.print(f"[green]✓ Transcrição completa: {len(texto_completo)} caracteres[/green]")
        console.print(f"[green]✓ Total de pedaços processados: {len(transcricoes)}[/green]\n")
        
        return texto_completo
        
    finally:
        # Limpar arquivos temporários
        console.print("[yellow]🧹 Limpando arquivos temporários...[/yellow]")
        for arquivo_temp in arquivos_temporarios:
            if os.path.exists(arquivo_temp):
                try:
                    os.remove(arquivo_temp)
                except:
                    pass
        console.print("[green]✓ Limpeza concluída[/green]\n")

def transcrever(audio_path):
    """
    Transcreve arquivo de áudio. Se for muito grande, divide em pedaços.
    """
    tamanho_arquivo = os.path.getsize(audio_path)
    tamanho_mb = tamanho_arquivo / (1024 * 1024)
    
    # Se arquivo for maior que 25 MB, usar divisão
    if tamanho_mb > 25:
        texto = transcrever_arquivo_grande(audio_path)
    else:
        console.print("Enviando áudio para transcrição, aguarde...")
        try:
            with open(audio_path, "rb") as file:
                transcription = client.audio.transcriptions.create(
                    file=(audio_path, file.read()),
                    model="whisper-large-v3-turbo",
                    response_format="verbose_json",
                    timestamp_granularities=["word"],
                )
                texto = transcription.text
        except KeyboardInterrupt:
            print("\nTranscrição interrompida pelo usuário.")
            return ""
        except Exception as e:
            # Se der erro 413, tentar dividir mesmo sendo menor
            if "413" in str(e) or "too large" in str(e).lower():
                console.print("[yellow]Arquivo muito grande para API, dividindo em pedaços...[/yellow]")
                texto = transcrever_arquivo_grande(audio_path)
            else:
                raise
    
    print("\n[Transcrição]")
    console.rule("Transcrição")
    console.print(texto)
    input("\nPressione ENTER para continuar...")
    return texto

def salvar_transcricao(origem, titulo, texto):
    db.insert({
        "origem": origem,
        "titulo": titulo,
        "texto": texto,
        "data": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

def ver_historico():
    table = Table(title="Histórico de Transcrições")
    table.add_column("Nº", style="bold yellow")
    table.add_column("Data", style="cyan")
    table.add_column("Origem", style="magenta")
    table.add_column("Título/Nome", style="green")
    table.add_column("Trecho", style="white")
    transcricoes = db.all()
    
    for i, item in enumerate(transcricoes):
        trecho = (item["texto"][:40] + "...") if len(item["texto"]) > 40 else item["texto"]
        table.add_row(str(i+1), item.get("data", ""), item.get("origem", ""), item.get("titulo", ""), trecho)
    console.print(table)

    if transcricoes:
        idx = questionary.text("Digite o número da transcrição para ver completa (ou ENTER para sair):").ask()
        if idx and idx.isdigit() and 1 <= int(idx) <= len(transcricoes):
            item = transcricoes[int(idx)-1]
            console.rule(item.get("titulo", ""))
            console.print(item["texto"])

def chat_ia(transcricao):
    console.clear()
    console.print("""[bold green]Iniciando análise com IA. 
                  Digite sua pergunta sobre a transcrição. 
                  Digite 'sair' para encerrar a conversa.[/bold green]""")
    console.rule("Transcrição Selecionada")
    console.print(transcricao)

    memory_agent = Agent(
        model=OpenAIChat(id="gpt-4.1"),
        instructions=f"""
        Você é um assistente de análise de transcrições de vídeos.
        O usuário lhe fornecerá uma transcrição de um vídeo/áudio e você deve analisá-la e
        responder as perguntas do usuário.

        Transcrição: 
        {transcricao}
        """
    )

    while True:
        pergunta = questionary.text("Você:").ask()
        
        if not pergunta:
            continue
        
        if pergunta.strip().lower() == "sair":
            console.print("\n[bold red]Conversa encerrada.[/bold red]")
            input("Pressione ENTER para voltar.")
            break
        
        # prompt = f"""\n\nContexto da transcrição:\n" + transcricao + "\n\n" + {pergunta}"""
        # memory_agent.print_response(pergunta, stream=True)
        response = memory_agent.run(pergunta, stream=True)
        for msg in response:
            print(msg.content, end="", flush=True)
        print("\n")
        # console.print(f"[bold blue]IA:[/bold blue] {resposta.content if hasattr(resposta, 'content') else resposta}")

def analise_transcricoes():
    while True:
        console.clear()
        transcricoes = db.all()
        if not transcricoes:
            console.print("[yellow]Nenhuma transcrição encontrada.[/yellow]")
            input("Pressione ENTER para voltar.")
            return
        # Mostra tabela
        table = Table(title="Histórico de Transcrições")
        table.add_column("Nº", style="bold yellow")
        table.add_column("Data", style="cyan")
        table.add_column("Origem", style="magenta")
        table.add_column("Título/Nome", style="green")
        table.add_column("Trecho", style="white")
        for i, item in enumerate(transcricoes):
            trecho = (item["texto"][:40] + "...") if len(item["texto"]) > 40 else item["texto"]
            table.add_row(str(i+1), item.get("data", ""), item.get("origem", ""), item.get("titulo", ""), trecho)
        console.print(table)
        acao = questionary.select(
            "O que deseja fazer?",
            choices=[
                "1. Análise com IA",
                "2. Acessar transcrição",
                "3. Deletar transcrição",
                "4. Voltar"
            ]).ask()
        if acao.startswith("4."):
            break
        idx = questionary.text("Digite o número da transcrição:").ask()
        if not idx or not idx.isdigit() or not (1 <= int(idx) <= len(transcricoes)):
            console.print("[red]Número inválido![/red]")
            continue
        item = transcricoes[int(idx)-1]
        if acao.startswith("1."):
            chat_ia(item["texto"])
        elif acao.startswith("2."):
            console.clear()
            console.rule(item.get("titulo", ""))
            console.print(item["texto"])
            input("Pressione ENTER para voltar.")
        elif acao.startswith("3."):
            db.remove(doc_ids=[item.doc_id])
            console.print("[red]Transcrição deletada![/red]")
            input("Pressione ENTER para voltar.")


def main():
    
    while True:
        console.clear()
        escolha = questionary.select(
            "O que deseja fazer?",
            choices=[
                "1. Nova gravação",
                "2. Análise de transcrições",
                "3. Sair"
            ]).ask()
        
        if escolha.startswith("1."):
            console.clear()
            fonte = questionary.select(
                "Escolha a fonte do áudio:",
                choices=["1. YouTube", "2. Microfone", "3. Tela", "4. Arquivo de áudio", "5. Extrair áudio de vídeo", "6. Voltar"]).ask()
            
            if fonte.startswith("1."):
                url = questionary.text("URL do vídeo:").ask()
                try:
                    audio, titulo = baixar_youtube(url)
                    texto = transcrever(audio)
                    salvar_transcricao("youtube", titulo, texto)
                    os.remove(audio)
                except ValueError as e:
                    # Erro já foi exibido pela função baixar_youtube
                    console.print(f"\n[yellow]Operação cancelada.[/yellow]")
                    input("Pressione ENTER para voltar ao menu...")
                except Exception as e:
                    console.print(f"\n[red]❌ Erro inesperado: {type(e).__name__}[/red]")
                    console.print(f"[yellow]Detalhes: {str(e)}[/yellow]")
                    input("Pressione ENTER para voltar ao menu...")

            elif fonte.startswith("2."):
                audio = gravar_audio("Gravando... Ctrl+C para pausar.")
                texto = transcrever(audio)
                nome = texto[:50] + "..." if len(texto) > 50 else texto
                salvar_transcricao("microfone", nome, texto)
                os.remove(audio)

            elif fonte.startswith("3."):
                audio = gravar_tela()
                texto = transcrever(audio)
                nome = texto[:50] + "..." if len(texto) > 50 else texto
                salvar_transcricao("tela", nome, texto)
                os.remove(audio)

            elif fonte.startswith("4."):
                # Selecionar arquivo de áudio da pasta audios
                arquivo_selecionado = selecionar_arquivo_audio()
                
                if arquivo_selecionado:
                    try:
                        # Processar arquivo (acelerar 1.5x se necessário)
                        audio_processado = processar_audio_arquivo(arquivo_selecionado)
                        
                        # Transcrever
                        texto = transcrever(audio_processado)
                        
                        # Salvar transcrição
                        nome_arquivo = os.path.basename(arquivo_selecionado)
                        salvar_transcricao("arquivo", nome_arquivo, texto)
                        
                        # Limpar arquivo processado (se foi criado)
                        if audio_processado != arquivo_selecionado and os.path.exists(audio_processado):
                            os.remove(audio_processado)
                            
                        console.print("[green]✓ Transcrição salva com sucesso![/green]")
                        input("Pressione ENTER para continuar...")
                    except Exception as e:
                        console.print(f"[red]❌ Erro ao processar arquivo: {type(e).__name__}[/red]")
                        console.print(f"[yellow]Detalhes: {str(e)}[/yellow]")
                        input("Pressione ENTER para voltar ao menu...")

            elif fonte.startswith("5."):
                # Extrair áudio de vídeo
                arquivo_video = selecionar_arquivo_video()
                
                if arquivo_video:
                    try:
                        # Extrair áudio e salvar na pasta audios
                        arquivo_audio = extrair_audio_video(arquivo_video)
                        
                        console.print("\n[bold green]Áudio extraído com sucesso![/bold green]")
                        console.print(f"[cyan]Arquivo salvo em: {arquivo_audio}[/cyan]")
                        
                        # Perguntar se deseja transcrever
                        transcrever_agora = questionary.confirm(
                            "Deseja transcrever o áudio extraído agora?",
                            default=True
                        ).ask()
                        
                        if transcrever_agora:
                            try:
                                # Processar arquivo (acelerar 1.5x se necessário)
                                audio_processado = processar_audio_arquivo(arquivo_audio)
                                
                                # Transcrever
                                texto = transcrever(audio_processado)
                                
                                # Salvar transcrição
                                nome_arquivo = os.path.basename(arquivo_audio)
                                salvar_transcricao("vídeo", nome_arquivo, texto)
                                
                                # Limpar arquivo processado (se foi criado)
                                if audio_processado != arquivo_audio and os.path.exists(audio_processado):
                                    os.remove(audio_processado)
                                    
                                console.print("[green]✓ Transcrição salva com sucesso![/green]")
                            except Exception as e:
                                console.print(f"[red]❌ Erro ao transcrever: {type(e).__name__}[/red]")
                                console.print(f"[yellow]Detalhes: {str(e)}[/yellow]")
                        
                        input("\nPressione ENTER para continuar...")
                    except Exception as e:
                        console.print(f"[red]❌ Erro ao extrair áudio: {type(e).__name__}[/red]")
                        console.print(f"[yellow]Detalhes: {str(e)}[/yellow]")
                        input("Pressione ENTER para voltar ao menu...")

            else:
                continue

        elif escolha.startswith("2."):
            analise_transcricoes()
        else:
            break


if __name__ == "__main__":
    main()