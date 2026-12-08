#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 AVOID='150,380,720,680' python3 finish_page.py ep02_p13_raw.png ep02_p13_final.png 'box|925|30|その夜|20|4' 'think|880|130|……まだ、ほとんど¶見られてない。¶待ってるだけじゃ、だめだ|17|11' 'think|560|1020|一回で届かなくても、¶届くまで何回でも¶作ればいい|18|9' >/dev/null
python3 hand_text.py ep02_p13_final.png '255|717|12|サークルの選び方|17|70' '268|740|12|空きコマの過ごし方|17|70' '281|763|12|学食おすすめランキング|17|70'
python3 screen_img.py ep02_p13_final.png ep02_p13_raw.png 150 380 720 680 235 screens/caps_post_like3.png
