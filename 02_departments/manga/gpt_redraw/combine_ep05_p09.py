"""第5話9ページ: 1・3段目は ep05_p09_raw_v1.png、2段目はさいつよの描き直し"""
from PIL import Image
v1 = Image.open('ep05_p09_raw_v1.png').convert('RGB')
n = Image.open('ep05_p09_panel2_saitsuyo.png').convert('RGB').resize((1024, 512), Image.LANCZOS)
out = v1.copy(); out.paste(n, (0, 512)); out.save('ep05_p09_raw.png')
