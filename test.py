import wave
import json
import os
from vosk import Model, KaldiRecognizer
from pydub import AudioSegment
from googletrans import Translator
from gtts import gTTS

# ===== CONFIG =====
INPUT_MP3 = "audio.mp3"
SOURCE_LANG = "en"
TARGET_LANG = "pt"
VOSK_MODEL_PATH = "models/en"
OUTPUT_AUDIO = "saida_traduzida.mp3"
# ==================


def mp3_para_wav(mp3):
    audio = AudioSegment.from_mp3(mp3)
    wav_path = "temp.wav"
    audio = audio.set_channels(1).set_frame_rate(16000)
    audio.export(wav_path, format="wav")
    return wav_path


def transcrever_audio(wav_path):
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


def traduzir_texto(texto):
    """Usa Google Translate (requer internet)"""
    try:
        translator = Translator()
        
        # Divide texto em partes menores para evitar limite de caracteres
        max_chars = 5000
        partes = [texto[i:i+max_chars] for i in range(0, len(texto), max_chars)]
        
        traduzido_parts = []
        for i, parte in enumerate(partes):
            print(f"  Traduzindo parte {i+1}/{len(partes)}...")
            
            # AQUI ESTÁ A CORREÇÃO - versão antiga do googletrans
            traducao = translator.translate(parte, dest=TARGET_LANG, src=SOURCE_LANG)
            
            traduzido_parts.append(traducao.text)
        
        return " ".join(traduzido_parts)
    except Exception as e:
        print(f"❌ Erro na tradução: {e}")
        print("⚠️  Verifique se tem a versão correta do googletrans (3.1.0a0)")
        return texto


def texto_para_audio(texto, saida):
    tts = gTTS(text=texto, lang=TARGET_LANG)
    tts.save(saida)


def main():
    print("🎧 Convertendo MP3 para WAV...")
    wav = mp3_para_wav(INPUT_MP3)

    print("📝 Transcrevendo áudio...")
    texto = transcrever_audio(wav)
    print(f"Texto transcrito ({len(texto)} caracteres):")
    print("-" * 50)
    print(texto[:500] + "..." if len(texto) > 500 else texto)
    print("-" * 50)

    print("🌍 Traduzindo (usando Google Translate)...")
    traduzido = traduzir_texto(texto)
    print(f"Texto traduzido ({len(traduzido)} caracteres):")
    print("-" * 50)
    print(traduzido[:500] + "..." if len(traduzido) > 500 else traduzido)
    print("-" * 50)

    print("🔊 Gerando áudio final...")
    texto_para_audio(traduzido, OUTPUT_AUDIO)

    os.remove(wav)
    print(f"\n✅ Finalizado! Arquivo gerado: {OUTPUT_AUDIO}")


if __name__ == "__main__":
    main()