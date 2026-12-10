"""第1話の16ページ(イヅルが「そこまでにしてもらえますか」と割って入る場面)までを「試し読み版」PDFにする。表紙+第1話p1〜p16。右開き・見開き表示。
使い方: python3 tools/build_trial.py   → published/勇者サークル_第1話_試し読み版.pdf"""
import os, sys, tempfile
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_pdf import load_pages, ROOT
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, DictionaryObject
from reportlab.pdfgen import canvas
LAST = 16
W, H = 1000, 1414
cover = Image.open(os.path.join(ROOT, "cover", "cover_v3_title.png")).convert("RGB").resize((W, H), Image.LANCZOS)
ims, _ = load_pages(1)
pages = [cover] + [(im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)).convert("L") for im in ims[:LAST]]
out = os.path.join(ROOT, "published", "勇者サークル_第1話_試し読み版.pdf"); tmp = out + ".tmp.pdf"
PW, PH = W * 72 / 150, H * 72 / 150
cv = canvas.Canvas(tmp, pagesize=(PW, PH), pageCompression=1)
with tempfile.TemporaryDirectory() as td:
    for i, p in enumerate(pages):
        fp = os.path.join(td, f"{i:03d}.jpg"); p.resize((900, 1273), Image.LANCZOS).save(fp, "JPEG", quality=60, optimize=True)
        cv.drawImage(fp, 0, 0, PW, PH); cv.showPage()
    cv.save()
w = PdfWriter(); w.append(PdfReader(tmp))
w._root_object[NameObject("/ViewerPreferences")] = DictionaryObject({NameObject("/Direction"): NameObject("/R2L")})
w._root_object[NameObject("/PageLayout")] = NameObject("/TwoPageRight")
w.add_metadata({"/Title": "勇者サークルを追放されたけど、新しく入ったSNSサークルが楽し過ぎるのでそのまま幸せになります!(第1話 試し読み版)", "/Author": "masupica / 学生団体CAPS"})
with open(out, "wb") as f: w.write(f)
os.remove(tmp); print(f"{len(pages)}ページ → {out} ({os.path.getsize(out)/1e6:.1f}MB)")
