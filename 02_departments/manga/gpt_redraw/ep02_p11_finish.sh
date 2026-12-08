#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
python3 ep02_p11_btn.py
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p11_raw_btn.png ep02_p11_final.png 'oval|480|110|よし、さっそく¶投稿しよう!|20|7' 'oval|170|440|一緒に押そ。|22|6' 'oval|400|1300|せーの|20|3|x' >/dev/null
