#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 AVOID='150,0,900,300' python3 finish_page.py ep02_p12_raw.png ep02_p12_final.png 'oval|740|374|ここからっすね!¶新入生、見てくれると¶いいっすね|20|13|xx' 'oval|560|919|投稿するの、¶ちょっと怖かったな|17|8' 'oval|287|1359|怖かったのに、¶ちゃんと出したでしょ?¶それって、すごいことだよ|26|13|xx'  'box|925|620|帰り道|20|4' >/dev/null

python3 screen_img.py ep02_p12_final.png ep02_p12_raw.png 150 0 900 300 235 screens/post_done_wide.png
