from flask import Flask, render_template, request, send_from_directory, redirect, url_for
from werkzeug.utils import secure_filename
import os
from ocr_utils import read_text_and_annotate
from tts_utils import synthesize_speech
from grammar_utils import correct_grammar
import uuid
import json
import shutil
from flask import request, redirect, url_for

BASE_DIR = 'static/books'
os.makedirs(BASE_DIR, exist_ok=True)


app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/annotated'
app.config['AUDIO_FOLDER'] = 'static/audio'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['AUDIO_FOLDER'], exist_ok=True)

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        images = request.files.getlist('images')
        speaking_rate = float(request.form.get('rate', 1.0))

        annotated_image_paths = []
        page_texts = []

        for idx, image_file in enumerate(images):
            filename = secure_filename(f'page_{idx + 1}.jpg')
            save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

            annotated_img, text = read_text_and_annotate(image_file, idx + 1)
            annotated_img.save(save_path)

            annotated_image_paths.append(save_path)
            page_texts.append(text)
        
        page_texts = [correct_grammar(p) for p in page_texts] 

        # TTS
        audio_path = synthesize_speech(page_texts, speaking_rate)
        final_audio_filename = os.path.basename(audio_path)
        final_audio_url = f"/static/audio/{final_audio_filename}"

        return render_template('index.html',
                               images=annotated_image_paths,
                               text="\n".join(page_texts),
                               audio_file=final_audio_url)

    return render_template('index.html', images=None, text=None, audio_file=None)
    
@app.route('/create_project', methods=['GET', 'POST'])
def create_project():
    if request.method == 'POST':
        title = request.form['title']
        author = request.form.get('author', '')
        cover = request.files.get('cover_image')
        
        book_id = str(uuid.uuid4())[:8]
        book_path = os.path.join(BASE_DIR, book_id)
        os.makedirs(os.path.join(book_path, 'annotated'), exist_ok=True)
        os.makedirs(os.path.join(book_path, 'audio'), exist_ok=True)

        if cover and cover.filename:
            cover_filename = 'cover.jpg'
            cover_path = os.path.join(book_path, cover_filename)
            cover.save(cover_path)
            
        metadata = {
            'title': title,
            'chapters': [],
            'texts': []
        }
        with open(os.path.join(book_path, 'book_data.json'), 'w') as f:
            json.dump(metadata, f)

        return redirect(f"/upload_chapter/{book_id}")

    return render_template('create_project.html')

    
@app.route('/upload_chapter/<book_id>', methods=['GET', 'POST'])
def upload_chapter(book_id):
    book_path = os.path.join(BASE_DIR, book_id)
    annotated_path = os.path.join(book_path, 'annotated')
    audio_path = os.path.join(book_path, 'audio')
    meta_path = os.path.join(book_path, 'book_data.json')

    with open(meta_path) as f:
        meta = json.load(f)

    if request.method == 'POST':
        images = request.files.getlist('images')
        rate = float(request.form.get('rate', 1.0))

        texts = []
        for idx, img in enumerate(images):
            filename = secure_filename(f"{len(meta['chapters'])}_{idx + 1}.jpg")
            save_path = os.path.join(annotated_path, filename)

            annotated, text = read_text_and_annotate(img, idx + 1)
            annotated.save(save_path)

            texts.append(correct_grammar(text))

        # 누적
        meta['chapters'].append(f"Chapter {len(meta['chapters']) + 1}")
        meta['texts'].extend(texts)

        with open(meta_path, 'w') as f:
            json.dump(meta, f)

        # 전체 TTS 다시 생성
        output_audio_path = synthesize_speech(meta['texts'], rate, save_dir=audio_path)
        audio_filename = os.path.basename(output_audio_path)
        audio_url = f"/static/books/{book_id}/audio/{audio_filename}"

        return render_template("view_project.html",
                               book_id=book_id,
                               title=meta['title'],
                               text="\n".join(meta['texts']),
                               audio_file=audio_url)

    return render_template("upload_chapter.html", book_id=book_id, title=meta['title'])
  
@app.route('/view_project/<book_id>')
def view_project(book_id):
    book_path = os.path.join(BASE_DIR, book_id)
    meta_path = os.path.join(book_path, 'book_data.json')

    with open(meta_path) as f:
        meta = json.load(f)

    audio_dir = os.path.join(book_path, 'audio')
    audio_files = sorted(os.listdir(audio_dir))
    audio_url = f"/static/books/{book_id}/audio/{audio_files[-1]}" if audio_files else None
    
    # ✅ 추가: final 오디오북 파일 경로 확인
    final_audio_path = os.path.join(book_path, 'audio', 'final_audiobook.mp3')
    final_audio_url = f"/static/books/{book_id}/audio/final_audiobook.mp3" if os.path.exists(final_audio_path) else None


    return render_template("view_project.html",
                           book_id=book_id,
                           title=meta['title'],
                           text="\n".join(meta['texts']),
                           audio_file=audio_url,
                           final_audio_url=final_audio_url)
    
# ✅ app.py 안에 넣습니다.
# 다른 @app.route(...) 정의들과 같은 레벨로 추가하세요.

@app.route("/generate_final_audio/<book_id>", methods=["POST"])
def generate_final_audio(book_id):
    from pydub import AudioSegment
    import os

    audio_dir = os.path.join(BASE_DIR, book_id, 'audio')
    output_path = os.path.join(audio_dir, "final_audiobook.mp3")

    # 모든 .mp3 파일 정렬 (파일명 기준)
    chapter_files = sorted([
        f for f in os.listdir(audio_dir)
        if f.endswith(".mp3") and f != "final_audiobook.mp3"
    ])

    if not chapter_files:
        return "No chapter audio found", 400

    final_audio = AudioSegment.empty()
    for filename in chapter_files:
        audio = AudioSegment.from_mp3(os.path.join(audio_dir, filename))
        final_audio += audio + AudioSegment.silent(duration=500)

    final_audio.export(output_path, format="mp3")

    return redirect(url_for("view_project", book_id=book_id))

@app.route("/upload_to_library/<book_id>", methods=["POST"])
def upload_to_library(book_id):
    source_dir = f"static/books/{book_id}"
    target_dir = f"static/library/{book_id}"

    # copy audio + optional cover
    os.makedirs(target_dir, exist_ok=True)
    shutil.copyfile(os.path.join(source_dir, "audiobook.mp3"), os.path.join(target_dir, "audiobook.mp3"))

    cover_path = os.path.join(source_dir, "cover.jpg")
    if os.path.exists(cover_path):
        shutil.copyfile(cover_path, os.path.join(target_dir, "cover.jpg"))
    else:
        # fallback: default cover
        shutil.copyfile("static/default_cover.jpg", os.path.join(target_dir, "cover.jpg"))

    # update books.json
    with open("books.json", "r") as f:
        books = json.load(f)

    if not any(book["id"] == book_id for book in books):
        books.append({
            "id": book_id,
            "title": book_id.replace("_", " ").title(),
            "description": "Uploaded from user project.",
            "cover": f"/static/library/{book_id}/cover.jpg",
            "audio": f"/static/library/{book_id}/audiobook.mp3"
        })

        with open("books.json", "w") as f:
            json.dump(books, f, indent=2)

    return redirect(url_for("library"))

@app.route("/library")
def library():
    with open("books.json", "r") as f:
        books = json.load(f)
    return render_template("library.html", books=books)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5002)
