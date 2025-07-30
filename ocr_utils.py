import easyocr
import numpy as np
from PIL import Image, ImageDraw

reader = easyocr.Reader(['en'])

def read_text_and_annotate(image_file, page_num):
    image = Image.open(image_file).convert("RGB")
    
    # OCR 먼저 수행 (원본 이미지 기준)
    image_np = np.array(image)
    text = " ".join([t[1] for t in reader.readtext(image_np)])

    # 페이지 번호 삽입
    draw = ImageDraw.Draw(image)
    draw.text((image.width - 100, image.height - 40), f"Page {page_num}", fill="black")
    
    return image, text
