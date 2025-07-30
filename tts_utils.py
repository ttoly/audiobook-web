from nltk.tokenize import sent_tokenize
from google.cloud import texttospeech
from pydub import AudioSegment
import tempfile
import os
from config import GOOGLE_KEY_FILE, LANGUAGE_CODE, VOICE_GENDER, AUDIO_FORMAT

os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = GOOGLE_KEY_FILE
client = texttospeech.TextToSpeechClient()

def synthesize_speech(page_texts, speaking_rate=1.0, save_dir='static/audio'):
    full_text = "\n".join(page_texts)
    all_sentences = sent_tokenize(full_text)

    # 📌 문장이 어느 페이지에 속해 있는지 추적
    page_breaks = []
    cursor = 0
    for i, page in enumerate(page_texts):
        page_breaks.append(cursor + len(page))
        cursor += len(page)

    def get_page_index(char_index):
        for i, end in enumerate(page_breaks):
            if char_index <= end:
                return i
        return len(page_breaks) - 1

    full_audio = AudioSegment.silent(duration=500)
    flip = AudioSegment.from_mp3("flip.mp3")
    last_page_index = 0
    char_cursor = 0

    for sentence in all_sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        page_index = get_page_index(char_cursor)

        if page_index > last_page_index:
            full_audio += flip
            last_page_index = page_index

        synthesis_input = texttospeech.SynthesisInput(text=sentence)
        voice = texttospeech.VoiceSelectionParams(
            language_code=LANGUAGE_CODE,
            ssml_gender=getattr(texttospeech.SsmlVoiceGender, VOICE_GENDER),
        )
        audio_config = texttospeech.AudioConfig(
            audio_encoding=getattr(texttospeech.AudioEncoding, AUDIO_FORMAT),
            speaking_rate=speaking_rate,
        )

        response = client.synthesize_speech(
            input=synthesis_input, voice=voice, audio_config=audio_config
        )

        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_audio:
            tmp_audio.write(response.audio_content)
            tmp_audio.close()
            segment = AudioSegment.from_mp3(tmp_audio.name)

        full_audio += segment
        char_cursor += len(sentence)

    output_path = os.path.join(save_dir, "output.mp3")
    full_audio.export(output_path, format="mp3")
    return output_path
