#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p13_raw.png ep02_p13_final.png 'box|30|30|その夜|20|4' 'think|880|130|……まだ、ほとんど¶見られてない。¶待ってるだけじゃ、だめだ|17|11' 'think|560|1020|一回で届かなくても、¶届くまで何回でも¶作ればいい|18|9' >/dev/null
python3 screen_warp.py ep02_p13_final.png ep02_p13_raw.png 100 400 1000 700 235 '10|8|caps_sns|13|120' '10|36|♡ 3|20|90' '10|68|履修登録のコツ|11|130'
python3 hand_text.py ep02_p13_final.png '255|717|12|サークルの選び方|17|70' '268|740|12|空きコマの過ごし方|17|70' '281|763|12|学食おすすめランキング|17|70'
