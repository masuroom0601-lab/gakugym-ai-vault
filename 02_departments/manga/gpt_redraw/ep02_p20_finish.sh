#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
NOAUTO=1 GAMMA=0.4 BLACK=25 WHITE=200 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p20_raw.png ep02_p20_final.png 'oval|402|513|……で、次の冒険の作戦は?¶誰が立てるんだよ|23|13|xx' 'box|900|1200|一方その頃、勇者サークルでは——¶ある“穴”が、静かに広がり始めていた|17|14' 'box|904|12|一方、その頃|24|8|xx' >/dev/null
python3 ep02_p20_paper.py
