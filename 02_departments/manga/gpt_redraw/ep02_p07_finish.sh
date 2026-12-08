#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 AVOID='0,1100,1024,1536' python3 finish_page.py ep02_p07_raw.png ep02_p07_final.png 'oval|700|450|わあ……かわいい!¶この図、すごく¶分かりやすいね|18|8' 'oval|270|470|ねえねえ、ここの色、¶もうちょっと明るく¶したらどうかな?|17|9' 'oval|300|790|うん、¶やってみる!|20|6'  'box|925|30|作業中|20|4' >/dev/null

python3 screen_img.py ep02_p07_final.png ep02_p07_raw.png 0 1100 1024 1536 235 screens/canva_editor.png
