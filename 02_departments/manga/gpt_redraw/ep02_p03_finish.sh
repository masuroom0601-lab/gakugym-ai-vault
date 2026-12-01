#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p03_raw.png ep02_p03_final.png 'oval|420|90|さて!¶新メンバーも¶入ったところで、¶今月の目標を¶発表しよう!|14|8' 'oval|575|430|去年のSNS投稿、¶フォロワー全然¶増えなかったっす¶もんね……|15|9' 'oval|425|430|何を届けたいのかが、¶はっきりして¶いなかったのよね|15|9' 'oval|965|830|そこで、¶イヅル君!|17|5' 'oval|595|790|君のアイデアで、¶新入生が思わず¶見たくなる投稿を¶考えてみて¶くれないか?|14|9' 'oval|455|760|は、はい!|17|5' 'oval|930|1130|お、俺が¶ですか……?|20|6' >/dev/null
python3 screen_warp.py ep02_p03_final.png ep02_p03_raw.png 560 0 1024 395 238 '14|20|新入生の|11|45' '14|44|不安を|11|45' '14|68|減らす!|11|45'
