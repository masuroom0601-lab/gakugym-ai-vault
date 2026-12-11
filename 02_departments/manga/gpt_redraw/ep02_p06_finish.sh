#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 AVOID='690,370,960,700' python3 finish_page.py ep02_p06_raw.png ep02_p06_final.png 'think|860|60|新入生が、本当に¶困っている¶ことは何だ?|18|8' 'think|596|136|俺が1年生のとき、¶一番困ったのは——|18|9|xx' 'think|174|724|履修登録だ!|23|6|xx' 'oval|880|1115|新入生向けに、¶『履修登録で¶失敗しない¶5つのコツ』を¶まとめた投稿を¶作ります!|18|8'  'box|935|395|去年の春|19|4' >/dev/null
python3 screen_img.py ep02_p06_final.png ep02_p06_raw.png 690 370 960 700 235 screens/syllabus.png top:0
