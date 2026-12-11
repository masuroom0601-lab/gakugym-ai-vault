#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
python3 ep02_p11_btn.py
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p11_raw_btn.png ep02_p11_final.png 'oval|402|202|よし、さっそく¶投稿しよう!|26|7|xx' 'oval|178|496|一緒に押そ|20|6|xx' 'oval|484|1164|せーの|30|3|xx' >/dev/null
