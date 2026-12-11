#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 AVOID='560,0,1024,395' python3 finish_page.py ep02_p03_raw.png ep02_p03_final.png 'oval|98|253|さて!¶新メンバーも¶入ったところで、¶今月の目標を¶発表しよう!|18|8|xx' 'oval|583|603|去年のSNS投稿、¶フォロワー全然¶増えなかったっす¶もんね……|20|9|xx' 'oval|384|680|何を届けたいのかが、¶はっきりして¶いなかったのよね|18|9|xx' 'oval|971|772|そこで、¶イヅル君!|18|5|xx' 'oval|553|975|君のアイデアで、¶新入生が思わず¶見たくなる投稿を¶考えてみてくれないか?|20|10|xx' 'oval|669|1340|お、俺が¶ですか……?|24|6|xx' >/dev/null
python3 screen_warp.py ep02_p03_final.png ep02_p03_raw.png 560 0 1024 395 238 '14|20|新入生の|11|45' '14|44|不安を|11|45' '14|68|減らす!|11|45'
