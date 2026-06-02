import pytesseract
from PIL import Image

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Testbild - ersetze mit einem echten Notenblatt
img = Image.open(r'C:\Users\flori\Pictures\Screenshots\Screenshot 2026-05-17 211608.png')

# OCR auf Deutsch + Englisch
text = pytesseract.image_to_string(img, lang='deu+eng')
print("Erkannter Text:")
print(text)