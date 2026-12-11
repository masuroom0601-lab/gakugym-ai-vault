#!/bin/bash
cd /home/user/gakugym-ai-vault/02_departments/manga/gpt_redraw
WHITE=220 AUTOFS=0 AUTOPLACE=0 python3 finish_page.py ep02_p18_raw.png ep02_p18_final.png 'oval|501|316|イヅルくん、やったね!¶CAPSのこと、こんなに¶たくさんの人に知ってもらえたよ!|17|10|xx' 'oval|558|1077|次は何作るんすか?¶俺、もう楽しみで¶しょうがないっす!|20|9|xx' >/dev/null
python3 hand_text.py ep02_p18_final.png '150|1322|7|履修登録¶のコツ|36|60' '140|1445|7|サークルの選び方|26|90'
