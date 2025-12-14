#!/usr/bin/env python3
"""
Script de diagnóstico completo para identificar o problema de transcrição
"""

import os
import sys
import glob
from dotenv import load_dotenv
from groq import Groq

print("=" * 70)
print("DIAGNÓSTICO COMPLETO DO PROBLEMA DE TRANSCRIÇÃO")
print("=" * 70)

# 1. Verificar carregamento do .env
print("\n1. VERIFICAÇÃO DO ARQUIVO .ENV")
print("-" * 70)
load_dotenv()
groq_key = os.getenv('GROQ_API_KEY')
openai_key = os.getenv('OPENAI_API_KEY')

print(f"GROQ_API_KEY carregada: {'✅ SIM' if groq_key else '❌ NÃO'}")
if groq_key:
    print(f"  Tamanho: {len(groq_key)} caracteres")
    print(f"  Formato: {'✅ xai-' if groq_key.startswith('xai-') else '❌ Formato incorreto'}")
    print(f"  Primeiros 30: {groq_key[:30]}...")
    print(f"  Últimos 10: ...{groq_key[-10:]}")
else:
    print("  ❌ ERRO: Chave não encontrada!")
    sys.exit(1)

print(f"\nOPENAI_API_KEY carregada: {'✅ SIM' if openai_key else '❌ NÃO'}")

# 2. Verificar inicialização do cliente
print("\n2. INICIALIZAÇÃO DO CLIENTE GROQ")
print("-" * 70)
try:
    client = Groq(api_key=groq_key)
    print("✅ Cliente Groq criado com sucesso")
    
    # Verificar chave interna
    try:
        if hasattr(client, '_client') and hasattr(client._client, '_api_key'):
            internal_key = client._client._api_key
            print(f"  Chave interna: {internal_key[:30] if internal_key else 'NONE'}...")
            print(f"  Chaves coincidem: {'✅ SIM' if internal_key == groq_key else '❌ NÃO'}")
    except:
        print("  ⚠️  Não foi possível verificar chave interna")
except Exception as e:
    print(f"❌ Erro ao criar cliente: {e}")
    sys.exit(1)

# 3. Verificar estrutura do cliente
print("\n3. ESTRUTURA DO CLIENTE")
print("-" * 70)
print(f"Tem atributo 'audio': {hasattr(client, 'audio')}")
if hasattr(client, 'audio'):
    print(f"Tem 'audio.transcriptions': {hasattr(client.audio, 'transcriptions')}")
    
    if hasattr(client.audio, 'transcriptions'):
        # Verificar URL base
        try:
            trans_client = client.audio.transcriptions._client
            base_url = getattr(trans_client, '_base_url', 'N/A')
            print(f"  URL base: {base_url}")
            
            # Verificar chave usada
            key_used = getattr(trans_client, '_api_key', None)
            if key_used:
                print(f"  Chave usada no endpoint: {key_used[:30]}...")
                print(f"  Chave correta: {'✅' if key_used == groq_key else '❌'}")
        except Exception as e:
            print(f"  ⚠️  Erro ao verificar endpoint: {e}")

# 4. Testar CHAT (sabemos que funciona)
print("\n4. TESTE DE CHAT (endpoint que funciona)")
print("-" * 70)
try:
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": "Responda apenas 'OK'"}],
        model="llama-3.1-8b-instant"
    )
    print("✅ Chat funcionou!")
    print(f"  Resposta: {response.choices[0].message.content}")
except Exception as e:
    print(f"❌ Chat falhou: {type(e).__name__}: {e}")

# 5. Verificar arquivos de áudio disponíveis
print("\n5. ARQUIVOS DE ÁUDIO DISPONÍVEIS")
print("-" * 70)
wav_files = glob.glob("*.wav")
if wav_files:
    print(f"Encontrados {len(wav_files)} arquivo(s) .wav:")
    for f in wav_files[:5]:
        size = os.path.getsize(f)
        print(f"  - {f} ({size:,} bytes)")
    test_file = wav_files[0]
else:
    print("⚠️  Nenhum arquivo .wav encontrado")
    print("  (O teste de transcrição será pulado)")
    test_file = None

# 6. Teste de TRANSCRIÇÃO
if test_file:
    print(f"\n6. TESTE DE TRANSCRIÇÃO (arquivo: {test_file})")
    print("-" * 70)
    
    try:
        with open(test_file, "rb") as f:
            file_data = f.read()
        print(f"✅ Arquivo lido: {len(file_data):,} bytes")
        
        print("\nEnviando para API Groq...")
        transcription = client.audio.transcriptions.create(
            file=(test_file, file_data),
            model="whisper-large-v3-turbo",
            response_format="verbose_json",
            timestamp_granularities=["word"],
        )
        
        print("✅✅✅ TRANSCRIÇÃO FUNCIONOU! ✅✅✅")
        print(f"\nTexto transcrito:")
        print(f"{transcription.text[:200]}...")
        
    except Exception as e:
        print(f"❌❌❌ ERRO NA TRANSCRIÇÃO ❌❌❌")
        print(f"\nTipo: {type(e).__name__}")
        print(f"Mensagem: {str(e)}")
        
        # Análise detalhada do erro
        if "401" in str(e) or "invalid" in str(e).lower() or "auth" in str(e).lower():
            print("\n" + "=" * 70)
            print("ANÁLISE DO ERRO DE AUTENTICAÇÃO")
            print("=" * 70)
            print("\nPossíveis causas:")
            print("1. A chave não tem permissão para transcrição de áudio")
            print("2. O endpoint de transcrição requer autenticação diferente")
            print("3. A chave xai- pode ser apenas para chat, não para transcrição")
            print("4. Pode ser necessário uma chave diferente para transcrição")
            print("\nSugestões:")
            print("- Verificar no console da Groq se a chave tem permissão para transcrição")
            print("- Verificar se há chaves diferentes para chat e transcrição")
            print("- Considerar usar API da OpenAI diretamente para transcrição")
        
        # Tentar ver detalhes do erro
        if hasattr(e, 'response'):
            try:
                print(f"\nDetalhes da resposta HTTP:")
                print(f"  Status: {getattr(e.response, 'status_code', 'N/A')}")
                print(f"  URL: {getattr(e.response, 'url', 'N/A')}")
            except:
                pass

# 7. Verificar versão da biblioteca
print("\n7. INFORMAÇÕES DA BIBLIOTECA")
print("-" * 70)
try:
    import groq
    print(f"Versão do groq: {groq.__version__}")
except:
    print("Versão não disponível")

print("\n" + "=" * 70)
print("DIAGNÓSTICO CONCLUÍDO")
print("=" * 70)

