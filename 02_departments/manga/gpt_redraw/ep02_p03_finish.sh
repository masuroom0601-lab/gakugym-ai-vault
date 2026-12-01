#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p03_raw.png ep02_p03_final.png 'oval|790|150|さて!¶新メンバーも¶入ったところで、¶今月の目標を¶発表しよう!|14|8' 'oval|575|430|去年のSNS投稿、¶フォロワー全然¶増えなかったっす¶もんね……|15|9' 'oval|425|430|何を届けたいのかが、¶はっきりして¶いなかったのよね|15|9' 'oval|965|830|そこで、¶イヅル君!|17|5' 'oval|595|790|君のアイデアで、¶新入生が思わず¶見たくなる投稿を¶考えてみて¶くれないか?|14|9' 'oval|455|760|は、はい!|17|5' 'oval|930|1130|お、俺が¶ですか……?|20|6' >/dev/null
python3 mark_only.py ep02_p03_final.png 'sfx|960|60|新入生の¶不安を¶減らす!|26|5' >/dev/null
