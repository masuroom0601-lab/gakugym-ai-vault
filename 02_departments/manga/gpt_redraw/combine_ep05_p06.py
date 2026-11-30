"""第5話6ページ: 4コマを組み合わせる(1・3・4は ep05_p06_raw_v1.png、2は椎菜の追加コマ)"""
from PIL import Image, ImageDraw
src = Image.open('ep05_p06_raw_v1.png').convert('RGB')
p1 = src.crop((14, 18, 1014, 378))
p3 = src.crop((14, 578, 1014, 832))
p4 = src.crop((14, 873, 1014, 1293))
n = Image.open('ep05_p06_panel2_shiina.png').convert('RGB')
p2 = n.resize((1000, round(n.height * 1000 / n.width)), Image.LANCZOS)
W, H = 1024, 1536
page = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(page)
y = 14
for p in (p1, p2, p3, p4):
    page.paste(p, (12, y)); d.rectangle((12, y, 12 + p.width, y + p.height), outline='black', width=4)
    print(y, p.height); y += p.height + 12
page.save('ep05_p06_raw.png')
