#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 AVOID='150,380,720,680' python3 finish_page.py ep02_p13_raw.png ep02_p13_final.png 'box|915|11|その夜|25|4|xx' 'think|63|36|……まだ、ほとんど¶見られてない。¶待ってるだけじゃ、だめだ|24|9|xx' 'think|683|1131|一回で届かなくても、¶届くまで何回でも¶作ればいい|24|9|xx' >/dev/null
python3 hand_text.py ep02_p13_final.png '255|717|12|サークルの選び方|17|70' '268|740|12|空きコマの過ごし方|17|70' '281|763|12|学食おすすめランキング|17|70'
python3 screen_img.py ep02_p13_final.png ep02_p13_raw.png 150 380 720 680 235 screens/caps_post_like3.png
