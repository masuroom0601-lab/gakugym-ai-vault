#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
python3 ep02_p09_lid.py
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p09_raw_lid.png ep02_p09_final.png 'oval|985|70|……|22|2' 'oval|330|770|す……|22|3' 'oval|930|1040|素晴らしい!!!|36|8' >/dev/null
