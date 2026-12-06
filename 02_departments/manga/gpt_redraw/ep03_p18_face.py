"""第3話18p 1コマ目: 小さいセーターの顔を、2コマ目のぱっちり笑顔に差し替え、服の真ん中に置く"""
from PIL import Image, ImageDraw, ImageFilter
a=Image.open('ep03_p18_final.png').convert('L')
face=a.crop((420,555,650,665)); s=0.44
face=face.resize((int(face.width*s),int(face.height*s)),Image.LANCZOS)
# 古い顔の跡を、右隣の編み目で埋める
old=(148,396,252,476); sh=112
patch=a.crop((old[0]+sh,old[1],old[2]+sh,old[3]))
m=Image.new('L',patch.size,0); ImageDraw.Draw(m).ellipse([0,0,patch.width-1,patch.height-1],fill=255); m=m.filter(ImageFilter.GaussianBlur(4))
a.paste(patch,(old[0],old[1]),m)
cx,cy=250,432
fm=Image.new('L',face.size,0); ImageDraw.Draw(fm).ellipse([1,1,face.width-2,face.height-2],fill=255); fm=fm.filter(ImageFilter.GaussianBlur(1))
a.paste(face,(cx-face.width//2,cy-face.height//2),fm)
a.save('ep03_p18_final.png')
