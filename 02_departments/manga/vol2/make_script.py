"""PAGESから台本mdを作る: EP=10 TITLE='第10話「…」' python3 vol2/make_script.py"""
import importlib.util, os
here=os.path.dirname(os.path.abspath(__file__)); EP=os.environ.get('EP','10'); T=os.environ.get('TITLE','')
sp=importlib.util.spec_from_file_location('n',os.path.join(here,'ep%s_name.py'%EP)); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
o=['---','episode: %d'%int(EP),'volume: 2','title: %s'%T,'pages: %d'%len(m.PAGES),'status: 益田さん確認待ちの案(2026-12-17)','---','']
for n in sorted(m.PAGES):
    o.append('≪page%d≫\n'%n)
    for r in m.PAGES[n]:
        for p in r[1]:
            o.append('〇'+p[2])
            o+=p[3]; o.append('')
open(os.path.join(here,'..','scenarios','vol2_ep%s_script.md'%EP),'w').write('\n'.join(o))
