import gradio as gr
from ocr_utils import read_text_and_annotate
from tts_utils import synthesize_speech
import nltk
from nltk.tokenize import sent_tokenize

nltk.download('punkt')

def process_images(images, rate):
    images_with_text = []
    texts = []

    for idx, img_file in enumerate(images):
        annotated_image, text = read_text_and_annotate(img_file, idx + 1)
        images_with_text.append(annotated_image)
        texts.append(text.strip())
    
    # ✅ TTS 함수는 페이지가 아니라 문장 단위로 받도록 수정
    audio_path = synthesize_speech(texts, speaking_rate=rate)
    return images_with_text, "\n\n".join(texts), audio_path

def build_interface():
    with gr.Blocks(title="Children's Book Audiobook Generator") as demo:
        gr.Markdown("## 📖 Children's Book Audiobook Generator")
        gr.Markdown("Upload scanned pages of a children's book. This app extracts the text and reads it like an audiobook!")

        with gr.Row():
            image_input = gr.File(file_types=[".jpg", ".png"], file_count="multiple", label="📂 Upload Book Pages")
            speaking_rate_slider = gr.Slider(minimum=0.4, maximum=1.5, value=1.0, step=0.05, label="🗣️ Voice Speed")
            submit_btn = gr.Button("✨ Generate Audiobook")

        with gr.Row():
            gallery_output = gr.Gallery(label="📄 Annotated Pages")
            text_output = gr.Textbox(label="📝 Extracted Text", lines=20, show_copy_button=True)

        audio_output = gr.Audio(label="🔊 Full Audiobook")

        submit_btn.click(
            fn=process_images,
            inputs=[image_input, speaking_rate_slider],
            outputs=[gallery_output, text_output, audio_output]
        )
        return demo
        
if __name__ == "__main__":
    build_interface().launch(inbrowser=True)


