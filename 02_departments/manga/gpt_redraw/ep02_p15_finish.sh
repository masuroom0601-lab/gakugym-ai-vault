#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p15_raw.png ep02_p15_final.png 'oval|960|760|えええええっ!?|36|8' >/dev/null
python3 screen_text.py ep02_p15_final.png '290|60|インプレッション|34' '300|130|1,200 → 5,800 → 12,000|30' '300|330|「これ新入生全員見て」¶「保存した」¶「先輩、神すぎる」¶「CAPSって何? 気になる」|24'
