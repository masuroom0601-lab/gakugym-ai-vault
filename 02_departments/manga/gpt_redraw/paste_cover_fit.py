"""コマの内側いっぱいに、描き直した絵を「はみ出す分は左右(上下)を切る」形で貼る(引き伸ばさない)"""
from PIL import Image
def cover_paste(page, src, box):
    x0,y0,x1,y1=box; w,h=x1-x0,y1-y0
    s=max(w/src.width,h/src.height); nw,nh=round(src.width*s),round(src.height*s)
    im=src.resize((nw,nh),Image.LANCZOS); l=(nw-w)//2; t=(nh-h)//2
    page.paste(im.crop((l,t,l+w,t+h)),(x0,y0))
