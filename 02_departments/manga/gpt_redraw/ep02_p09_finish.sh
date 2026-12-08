#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
python3 ep02_p09_lid.py
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p09_raw_lid.png ep02_p09_final.png 'oval|985|70|……|22|2' 'oval|330|770|す……|22|3' 'oval|130|1180|素晴らしい!!!|34|8|x' >/dev/null
# 1コマ目だけ、細い線を拾い足して滑らかに(FINE)
FINE=1 FINET=60 WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p09_raw_lid.png ep02_p09_band.png 'oval|985|70|……|22|2' >/dev/null
python3 paste_band.py ep02_p09_final.png ep02_p09_band.png 40 330
