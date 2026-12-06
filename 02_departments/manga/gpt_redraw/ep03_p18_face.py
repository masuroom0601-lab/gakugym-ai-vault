"""第3話18p 1コマ目の小さいセーターの顔を、2コマ目のぱっちり笑顔(キラキラ目)に差し替える"""
from PIL import Image, ImageDraw
a=Image.open('ep03_p18_final.png').convert('L')
face=a.crop((420,555,650,665)); s=0.44
face=face.resize((int(face.width*s),int(face.height*s)),Image.LANCZOS)
m=Image.new('L',a.size,0); ImageDraw.Draw(m).ellipse([152+6,402+8,248-6,472-3],fill=255)
white=Image.new('L',a.size,255); a.paste(white,(0,0),m)
cx,cy=200,440; a.paste(face,(cx-face.width//2,cy-face.height//2-2))
a.save('ep03_p18_final.png')
