#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 AVOID='380,130,700,400' python3 finish_page.py ep02_p10_raw.png ep02_p10_final.png 'oval|101|275|新入生の悩みを、一枚目で¶ズバリ言い当てている。¶図解は一目で分かる。¶最後のページには、CAPSへの¶自然な案内まである!|12|13|xx' 'oval|907|494|数字は後からついてくる。¶大事なのは、誰のために、¶何を考えて作ったかだ|16|14|xx' 'oval|905|760|これ、俺が1年のときに¶欲しかったやつっす!|14|10' 'oval|157|557|イヅル君の投稿は、¶それが伝わってくるよ|17|10|xx' 'oval|40|660|……いい|18|4' 'think|860|1090|勇者サークルでは、¶一度も見て¶もらえなかったのに|17|9' >/dev/null
python3 screen_img.py ep02_p10_final.png ep02_p10_raw.png 380 130 700 400 235 screens/caps_newpost.jpg top:0.12
