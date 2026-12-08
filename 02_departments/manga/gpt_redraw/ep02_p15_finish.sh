#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 AVOID='190,0,720,300;200,305,830,510' python3 finish_page.py ep02_p15_raw.png ep02_p15_final.png 'oval|960|760|えええええっ!?|36|8' >/dev/null
python3 screen_img.py ep02_p15_final.png ep02_p15_raw.png 190 0 720 300 235 screens/caps_insights2.jpg top:0.38
python3 screen_img.py ep02_p15_final.png ep02_p15_raw.png 200 305 830 510 235 screens/caps_insights2.jpg top:0.62
