#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p13_raw.png ep02_p13_final.png 'think|880|130|……まだ、ほとんど¶見られてない。¶待ってるだけじゃ、だめだ|17|11' 'think|560|1020|一回で届かなくても、¶届くまで何回でも¶作ればいい|18|9' >/dev/null
python3 screen_text.py ep02_p13_final.png '330|480|♡ 3|64'
