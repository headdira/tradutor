import wave
import json
import os
import urllib.parse
from vosk import Model, KaldiRecognizer
from pydub import AudioSegment
import requests
from gtts import gTTS
import time

# ===== CONFIG =====
INPUT_MP3 = "audio.mp3"
SOURCE_LANG = "en"
TARGET_LANG = "pt"
VOSK_MODEL_PATH = "models/en"
OUTPUT_AUDIO = "saida_traduzida.mp3"
# ==================

def mp3_para_wav(mp3):
    """Converte MP3 para WAV no formato correto para Vosk"""
    audio = AudioSegment.from_mp3(mp3)
    wav_path = "temp.wav"
    audio = audio.set_channels(1).set_frame_rate(16000)
    audio.export(wav_path, format="wav")
    return wav_path

def transcrever_audio(wav_path):
    """Transcrição usando Vosk (funciona bem para inglês)"""
    model = Model(VOSK_MODEL_PATH)
    wf = wave.open(wav_path, "rb")

    rec = KaldiRecognizer(model, 16000)
    texto = ""

    while True:
        data = wf.readframes(4000)
        if len(data) == 0:
            break
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            texto += result.get("text", "") + " "

    final = json.loads(rec.FinalResult())
    texto += final.get("text", "")
    return texto.strip()

def traduzir_texto_google(texto):
    """Traduz usando API do Google Translate (estável e funciona)"""
    try:
        # Divide texto em partes menores
        max_chars = 2000  # Limite seguro para API
        partes = [texto[i:i+max_chars] for i in range(0, len(texto), max_chars)]
        
        traduzido_parts = []
        
        for i, parte in enumerate(partes):
            print(f"  Traduzindo parte {i+1}/{len(partes)}...")
            
            # Codifica o texto para URL
            texto_codificado = urllib.parse.quote(parte)
            
            # URL da API do Google Translate (método alternativo)
            url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl={SOURCE_LANG}&tl={TARGET_LANG}&dt=t&q={texto_codificado}"
            
            # Faz a requisição
            response = requests.get(url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            
            if response.status_code == 200:
                data = response.json()
                # Extrai o texto traduzido
                traducao = ""
                if data and len(data) > 0:
                    for frase in data[0]:
                        if frase[0]:
                            traducao += frase[0]
                
                if traducao:
                    traduzido_parts.append(traducao)
                else:
                    traduzido_parts.append(parte)  # Mantém original se falhar
            else:
                print(f"  ⚠️  Erro na API, mantendo texto original para esta parte")
                traduzido_parts.append(parte)
            
            # Pequena pausa para não sobrecarregar a API
            time.sleep(0.5)
        
        return " ".join(traduzido_parts)
        
    except Exception as e:
        print(f"❌ Erro na tradução: {e}")
        return texto

def traduzir_texto_fallback(texto):
    """Método de fallback se a API do Google falhar"""
    try:
        # Tenta usar a biblioteca translate (pode ser instalada com: pip install translate)
        try:
            from translate import Translator
            translator = Translator(from_lang=SOURCE_LANG, to_lang=TARGET_LANG)
            return translator.translate(texto)
        except:
            pass
        
        # Se tudo falhar, retorna o texto com marcador
        return f"[ERRO NA TRADUÇÃO] {texto}"
    except:
        return texto

def texto_para_audio(texto, saida):
    """Converte texto para áudio usando gTTS"""
    try:
        # Verifica se o texto tem conteúdo
        if not texto or len(texto.strip()) == 0:
            print("⚠️  Texto vazio, não é possível gerar áudio")
            return
        
        # gTTS tem limite de caracteres, então divide se necessário
        max_chars = 4000
        if len(texto) <= max_chars:
            print(f"  🔊 Gerando áudio ({len(texto)} caracteres)...")
            tts = gTTS(text=texto, lang=TARGET_LANG, slow=False)
            tts.save(saida)
        else:
            print(f"  🔊 Texto longo, dividindo em partes ({len(texto)} caracteres)...")
            
            # Divide o texto
            partes = [texto[i:i+max_chars] for i in range(0, len(texto), max_chars)]
            audios = []
            
            # Gera áudio para cada parte
            for i, parte in enumerate(partes):
                print(f"    Gerando parte {i+1}/{len(partes)}...")
                temp_file = f"temp_part_{i}.mp3"
                tts = gTTS(text=parte, lang=TARGET_LANG, slow=False)
                tts.save(temp_file)
                audios.append(AudioSegment.from_mp3(temp_file))
                os.remove(temp_file)  # Remove arquivo temporário
                time.sleep(0.5)  # Pequena pausa
            
            # Combina todos os áudios
            print("  🔄 Combinando partes...")
            audio_final = AudioSegment.empty()
            for audio in audios:
                audio_final += audio
            
            audio_final.export(saida, format="mp3")
            
        print(f"  ✅ Áudio salvo: {saida}")
        
    except Exception as e:
        print(f"❌ Erro ao gerar áudio: {e}")

def main():
    print("=" * 60)
    print("🎙️  TRADUTOR DE ÁUDIO - Inglês → Português")
    print("=" * 60)
    
    # Verificar se o arquivo de entrada existe
    if not os.path.exists(INPUT_MP3):
        print(f"❌ Arquivo de entrada não encontrado: {INPUT_MP3}")
        return
    
    # 1. Converter MP3 para WAV
    print("\n1️⃣  CONVERTENDO MP3 PARA WAV...")
    try:
        wav = mp3_para_wav(INPUT_MP3)
        print(f"✅ Convertido: {INPUT_MP3} → {wav}")
    except Exception as e:
        print(f"❌ Erro na conversão: {e}")
        return
    
    # 2. Transcrever áudio
    print("\n2️⃣  TRANSCREVENDO ÁUDIO COM VOSK...")
    try:
        texto_original = transcrever_audio(wav)
        print(f"✅ Transcrição concluída ({len(texto_original)} caracteres)")
        
        print("\n📄 TEXTO ORIGINAL (PRIMEIROS 1000 CARACTERES):")
        print("-" * 60)
        if texto_original:
            print(texto_original[:1000] + "..." if len(texto_original) > 1000 else texto_original)
        else:
            print("(Texto vazio ou não transcrito)")
        print("-" * 60)
        
        # Salvar transcrição em arquivo
        with open("transcricao_original.txt", "w", encoding="utf-8") as f:
            f.write(texto_original)
        print("💾 Transcrição salva: transcricao_original.txt")
        
    except Exception as e:
        print(f"❌ Erro na transcrição: {e}")
        if os.path.exists(wav):
            os.remove(wav)
        return
    
    # 3. Traduzir texto
    print("\n3️⃣  TRADUZINDO TEXTO...")
    try:
        if not texto_original or len(texto_original.strip()) == 0:
            print("⚠️  Texto vazio, pulando tradução")
            texto_traduzido = ""
        else:
            texto_traduzido = traduzir_texto_google(texto_original)
            
            # Se a tradução falhou, tenta fallback
            if texto_traduzido == texto_original:
                print("⚠️  API do Google falhou, tentando método alternativo...")
                texto_traduzido = traduzir_texto_fallback(texto_original)
        
        print(f"✅ Tradução concluída ({len(texto_traduzido)} caracteres)")
        
        print("\n📄 TEXTO TRADUZIDO (PRIMEIROS 1000 CARACTERES):")
        print("-" * 60)
        if texto_traduzido:
            print(texto_traduzido[:1000] + "..." if len(texto_traduzido) > 1000 else texto_traduzido)
        else:
            print("(Texto vazio)")
        print("-" * 60)
        
        # Salvar tradução em arquivo
        with open("texto_traduzido.txt", "w", encoding="utf-8") as f:
            f.write(texto_traduzido)
        print("💾 Tradução salva: texto_traduzido.txt")
        
    except Exception as e:
        print(f"❌ Erro na tradução: {e}")
        texto_traduzido = texto_original  # Usa texto original como fallback
    
    # 4. Gerar áudio traduzido
    print("\n4️⃣  GERANDO ÁUDIO TRADUZIDO...")
    try:
        if texto_traduzido and len(texto_traduzido.strip()) > 0:
            texto_para_audio(texto_traduzido, OUTPUT_AUDIO)
        else:
            print("⚠️  Texto traduzido vazio, não é possível gerar áudio")
    except Exception as e:
        print(f"❌ Erro ao gerar áudio: {e}")
    
    # 5. Limpar arquivo temporário
    if os.path.exists(wav):
        os.remove(wav)
        print(f"\n🗑️  Arquivo temporário removido: {wav}")
    
    print("\n" + "=" * 60)
    print("🎉 PROCESSO CONCLUÍDO!")
    print("=" * 60)
    print(f"✅ Transcrição: transcricao_original.txt")
    print(f"✅ Tradução: texto_traduzido.txt")
    print(f"✅ Áudio final: {OUTPUT_AUDIO}")
    print("\n📊 RESUMO:")
    print(f"   Caracteres originais: {len(texto_original) if texto_original else 0}")
    print(f"   Caracteres traduzidos: {len(texto_traduzido) if texto_traduzido else 0}")

if __name__ == "__main__":
    # Verificar dependências
    try:
        import requests
    except ImportError:
        print("❌ A biblioteca 'requests' não está instalada.")
        print("💡 Execute: pip install requests")
        exit(1)
    
    try:
        import vosk
    except ImportError:
        print("❌ A biblioteca 'vosk' não está instalada.")
        print("💡 Execute: pip install vosk")
        exit(1)
    
    main()