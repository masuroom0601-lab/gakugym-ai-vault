"""7話16ページ右下コマ(イヅル)を、ChatGPTで直した「え?」の顔に差し替える(コマ枠 x509-934, y1023-1366)"""
from PIL import Image
p='ep07_p15_final.png'
f=Image.open(p).convert('L'); e=Image.open('ep07_p16_izuru_new.webp').convert('L').resize((426,344),Image.LANCZOS)
f.paste(e,(509,1023)); f.save(p)
