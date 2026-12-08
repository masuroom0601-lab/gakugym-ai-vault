#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 AVOID='150,380,900,720' python3 finish_page.py ep02_p14_raw.png ep02_p14_final.png 'oval|542|135|……ん?|28|3|xx' 'oval|960|1060|は……?|26|3' 'sfx|961|191|ピコン¶ピコン¶ピコン|40|3|xx'  'box|880|40|翌日|20|4' >/dev/null

python3 screen_img.py ep02_p14_final.png ep02_p14_raw.png 150 380 900 720 235 screens/notif.png
