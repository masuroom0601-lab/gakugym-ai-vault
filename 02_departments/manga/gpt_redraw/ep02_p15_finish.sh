#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p15_raw.png ep02_p15_final.png 'oval|960|760|えええええっ!?|36|8' >/dev/null
python3 screen_warp.py ep02_p15_final.png ep02_p15_raw.png 190 0 720 300 235 '8|8|インプレッション|12|90' '8|36|1,200 → 5,800|15|40' '8|62|→ 12,000|18|40'
python3 screen_warp.py ep02_p15_final.png ep02_p15_raw.png 200 305 830 510 235 '8|4|コメント|9|110' '8|20|「これ新入生全員見て」|11|50' '8|37|「保存した」|11|50' '8|54|「先輩、神すぎる」|11|50' '8|71|「CAPSって何? 気になる」|11|50'
