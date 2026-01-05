import wave
import json
import os
from vosk import Model, KaldiRecognizer
from pydub import AudioSegment
import argostranslate.translate
from gtts import gTTS

# ===== CONFIG =====
INPUT_MP3 = "audio.mp3"
SOURCE_LANG = "en"           # CÓDIGO DO IDIOMA, não caminho do modelo
TARGET_LANG = "pt"           # CÓDIGO DO IDIOMA, não caminho do modelo
VOSK_MODEL_PATH = "models/en"  # Aqui sim é o caminho do modelo Vosk
OUTPUT_AUDIO = "saida_traduzida.mp3"
# ==================


def instalar_modelo_traducao():
    """Instala o modelo de tradução se necessário"""
    try:
        import argostranslate.package
        import argostranslate.translate
        
        print("🔍 Verificando modelos de tradução disponíveis...")
        
        # Atualizar lista de pacotes
        argostranslate.package.update_package_index()
        
        # Listar pacotes disponíveis
        available_packages = argostranslate.package.get_available_packages()
        
        print(f"📦 Procurando modelo: {SOURCE_LANG} → {TARGET_LANG}")
        
        # Procurar modelo específico
        package_to_install = None
        for package in available_packages:
            if package.from_code == SOURCE_LANG and package.to_code == TARGET_LANG:
                package_to_install = package
                break
        
        if package_to_install:
            print(f"✅ Modelo encontrado: {package_to_install}")
            print("📥 Baixando e instalando...")
            argostranslate.package.install_from_path(package_to_install.download())
            print("✅ Modelo instalado com sucesso!")
            return True
        else:
            print(f"❌ Modelo {SOURCE_LANG} → {TARGET_LANG} não encontrado.")
            print("📋 Modelos disponíveis:")
            for pkg in available_packages[:10]:  # Mostrar apenas os primeiros 10
                print(f"  - {pkg.from_code} → {pkg.to_code}")
            return False
            
    except Exception as e:
        print(f"⚠️  Erro ao instalar modelo: {e}")
        return False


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
    try:
        # Primeiro verifica se o modelo está disponível
        installed_languages = argostranslate.translate.get_installed_languages()
        
        # Encontra idiomas instalados
        from_lang = None
        to_lang = None
        
        for lang in installed_languages:
            if lang.code == SOURCE_LANG:
                from_lang = lang
            if lang.code == TARGET_LANG:
                to_lang = lang
        
        if from_lang and to_lang:
            # Verifica se a tradução direta existe
            translation = from_lang.get_translation(to_lang)
            if translation:
                translated = translation.translate(texto)
                if translated and translated.strip() != texto.strip():
                    return translated
                else:
                    print("⚠️  Tradução com ArgosTranslate retornou o mesmo texto (sem alteração).")
            else:
                print(f"⚠️  Tradução direta {SOURCE_LANG}→{TARGET_LANG} não encontrada.")
                print("🔄 Tentando tradução via inglês como intermediário...")
                
                # Tenta traduzir via inglês como intermediário
                english_lang = next((l for l in installed_languages if l.code == "en"), None)
                if english_lang:
                    # Primeiro para inglês
                    to_english = from_lang.get_translation(english_lang)
                    if to_english:
                        english_text = to_english.translate(texto)
                        # Depois do inglês para o idioma alvo
                        from_english = english_lang.get_translation(to_lang)
                        if from_english:
                            translated_via_en = from_english.translate(english_text)
                            if translated_via_en and translated_via_en.strip() != texto.strip():
                                return translated_via_en
        
        print("🔁 Tentando fallback com Google Translate (internet)...")
        try:
            from googletrans import Translator
            translator = Translator()
            traduzido = translator.translate(texto, src=SOURCE_LANG, dest=TARGET_LANG)
            if traduzido and hasattr(traduzido, 'text'):
                return traduzido.text
        except Exception as e:
            print(f"⚠️ Fallback Google Translate falhou: {e}")
        
        print("❌ Nenhum modelo de tradução adequado encontrado ou tradução não alterou o texto.")
        # Se não conseguir traduzir, retorna o texto original
        return texto
        
    except Exception as e:
        print(f"❌ Erro na tradução: {e}")
        # Tentativa de fallback com googletrans
        try:
            from googletrans import Translator
            translator = Translator()
            traduzido = translator.translate(texto, src=SOURCE_LANG, dest=TARGET_LANG)
            if traduzido and hasattr(traduzido, 'text'):
                return traduzido.text
        except Exception as e2:
            print(f"❌ Erro no fallback de tradução: {e2}")
        return texto


def texto_para_audio(texto, saida):
    tts = gTTS(text=texto, lang=TARGET_LANG)
    tts.save(saida)


def main():
    print("🎧 Convertendo MP3 para WAV...")
    wav = mp3_para_wav(INPUT_MP3)

    print("📝 Transcrevendo áudio...")
    texto = transcrever_audio(wav)
    print("Texto transcrito:")
    print("-" * 50)
    print(texto[:500] + "..." if len(texto) > 500 else texto)  # Mostra apenas os primeiros 500 chars
    print("-" * 50)

    print("🌍 Verificando/Instalando modelos de tradução...")
    if not instalar_modelo_traducao():
        print("⚠️  Continuando sem modelo de tradução instalado...")

    print("🌍 Traduzindo...")
    traduzido = traduzir_texto(texto)
    print("Texto traduzido:")
    print("-" * 50)
    print(traduzido[:500] + "..." if len(traduzido) > 500 else traduzido)
    print("-" * 50)

    print("🔊 Gerando áudio final...")
    texto_para_audio(traduzido, OUTPUT_AUDIO)

    os.remove(wav)
    print(f"\n✅ Finalizado! Arquivo gerado: {OUTPUT_AUDIO}")


if __name__ == "__main__":
    main()