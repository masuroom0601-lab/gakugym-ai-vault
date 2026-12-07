#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p12_raw.png ep02_p12_final.png 'oval|960|250|ここからっすね!¶新入生、見てくれると¶いいっすね|17|9' 'oval|560|919|投稿するのを、¶ちょっと怖かったな|17|8' 'oval|930|1087|怖かったのに、¶ちゃんと出したでしょ?¶それって、すごいことだよ|18|11'  'box|925|620|帰り道|20|4' >/dev/null

python3 screen_img.py ep02_p12_final.png ep02_p12_raw.png 150 0 900 300 235 screens/post_done_wide.png
