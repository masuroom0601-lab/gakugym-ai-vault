"""台本(JSON)から3Dの場面を組み立てて、コマを描く。build.py から呼ばれる(単体では使わない)。
使い方: python -I scene.py 作業場所 大きさ% 細かさ コマ番号,…|layout
作業場所に s.json(台本)・t.json(時刻表)・voice.wav があること。layout を付けると絵は描かず、文字を置いてよい場所を調べる layout.json だけ作る。
"""
import bpy, bmesh, sys, os, json, math, random, wave, array, time
from mathutils import Vector, Matrix
W, pct, spp, sel = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 12
S = json.load(open(W + '/s.json')); T = json.load(open(W + '/t.json'))
w = wave.open(W + '/voice.wav'); pcm = array.array('h', w.readframes(w.getnframes())); SR = w.getframerate()
def env(t):   # その瞬間の声の大きさ(口の開き)
    s = pcm[int(t * SR):int(t * SR) + SR // FPS]; return min(1, (sum(x * x for x in s) / len(s)) ** .5 / 3500) if len(s) else 0
bpy.ops.wm.open_mainfile(filepath=HERE + '/scene-borrow.blend', use_scripts=False)
D, M, sc = bpy.data.objects, bpy.data.materials, bpy.context.scene
sc.frame_set(1)
for o in D: o.animation_data_clear()
OFF = (.0001,) * 3; AL = .31
def ss(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def back(x): x = max(0, min(1, x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2

# ---------- 色(羊毛フェルトの質感のまま、好きな色にする)
def lin(h): h = h.lstrip('#'); h = ''.join(c * 2 for c in h) if len(h) == 3 else h; return [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))]
def recolor(m, h):
    for n in m.node_tree.nodes:
        if n.type == 'VALTORGB':
            for e, k in zip(n.color_ramp.elements, (.84, 1.1)): e.color = [min(1, c * k) for c in lin(h)] + [1]
mats = {}
def felt(h, shiny=False):
    if (h, shiny) not in mats:
        m = M['MAT_dog_tan'].copy(); recolor(m, h)
        if shiny:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = .25
                if n.type == 'BUMP': n.inputs['Strength'].default_value = .08
        mats[h, shiny] = m
    return mats[h, shiny]

# ---------- 小物(かんたんな形の組み合わせ)
def part(p):
    k, c = p['s'], felt(p.get('c', '#cccccc'), p.get('shiny', False)); sx, sy, sz = p.get('size', [.3, .3, .3])
    if k == 'tube':
        cu = bpy.data.curves.new('tube', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = p.get('r', .02); cu.bevel_resolution = 3; cu.use_fill_caps = True
        sp = cu.splines.new('NURBS' if len(p['pts']) > 2 else 'POLY'); sp.points.add(len(p['pts']) - 1)
        for q, v in zip(sp.points, p['pts']): q.co = (*v, 1)
        if len(p['pts']) > 2: sp.use_endpoint_u = True; sp.order_u = 3
        cu.materials.append(c); return D.new('P', cu)
    bm = bmesh.new()
    if k == 'ball': bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=.5)
    elif k in ('box', 'cyl', 'cone'):
        if k == 'box': bmesh.ops.create_cube(bm, size=1)
        else: bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=.5, radius2=.5 if k == 'cyl' else p.get('top', .04) / 2, depth=1)
    elif k == 'ring':   # 輪(タイヤ・ドーナツ)。size=[外がわの直径, 外がわの直径, 太さ]
        r = sz / 2; R = sx / 2 - r; n, q = 56, 20; vs = [[bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))) for b in (j * math.tau / q for j in range(q))] for a in (i * math.tau / n for i in range(n))]
        for i in range(n):
            for j in range(q): bm.faces.new((vs[i][j], vs[(i + 1) % n][j], vs[(i + 1) % n][(j + 1) % q], vs[i][(j + 1) % q]))
    else: raise SystemExit(f'小物の形 {k} は使えない(ball / box / cyl / cone / ring / tube)')
    if k != 'ring': bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    me = bpy.data.meshes.new('P'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(c)
    o = D.new('P', me)
    for f in me.polygons: f.use_smooth = True
    if k in ('box', 'cyl', 'cone'):   # 角を丸める
        b = o.modifiers.new('b', 'BEVEL'); b.width = p.get('round', min(.035, min(sx, sy, sz) * .3)); b.segments = 4; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(50)
    return o
def prop(name):
    """小物を1つ作る。返すのは (親, 見た目の範囲)。原点は小物の真ん中"""
    if name == 'umbrella' and 'UMB' in D: return D['UMB'], (Vector((-.75, -.75, 0)), Vector((.75, .75, 1.05)), True)
    root = D.new('UMB' if name == 'umbrella' else 'T', None); sc.collection.objects.link(root)
    if name == 'umbrella': D['RIG_umbrella'].parent = root; D['RIG_umbrella'].location = (0, 0, 0); D['RIG_umbrella'].rotation_euler = (.12, -.1, .35); return root, (Vector((-.75, -.75, 0)), Vector((.75, .75, 1.05)), True)
    obs = []
    for p in S['props'][name]['parts']:
        o = part(p); sc.collection.objects.link(o); o.parent = root; o.location = p.get('at', [0, 0, 0]); o.rotation_euler = [math.radians(a) for a in p.get('rot', [0, 0, 0])]; obs.append(o)
    bpy.context.view_layer.update(); P = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    lo = Vector(min(p[i] for p in P) for i in range(3)); hi = Vector(max(p[i] for p in P) for i in range(3)); c = (lo + hi) / 2
    for o in obs: o.location -= c
    return root, (lo - c, hi - c, False)

# ---------- 場所
def hide(*pre, on=False):
    for o in D:
        if o.name.startswith(pre): o.hide_render = not on
def world(top, hor, amb, amt):
    for n in sc.world.node_tree.nodes:
        if n.type == 'VALTORGB':
            for e, h in zip(n.color_ramp.elements, (hor, top)): e.color = lin(h) + [1]
        if n.type == 'BACKGROUND' and n.name == 'Background': n.inputs['Color'].default_value = lin(amb) + [1]; n.inputs['Strength'].default_value = amt
def env_box(size, at, c, rnd=.02): o = part({'s': 'box', 'size': size, 'c': c, 'round': rnd}); sc.collection.objects.link(o); o.location = at; return o
def env_ball(size, at, c): o = part({'s': 'ball', 'size': size, 'c': c}); sc.collection.objects.link(o); o.location = at; return o
def setplace(pl, we):
    hide('ENV_puddle', 'FX_', 'RIG_umbrella', 'HERO_umb')
    if pl == 'room':
        hide('ENV_'); world('#f3e6cf', '#f3e6cf', '#fff1dc', .75); D['LGT_lamp'].data.energy = 0
        env_box((14, 16, .2), (0, -3, -.1), '#c99a66'); env_box((14, .2, 9), (0, 2.6, 4), '#f0d9a8'); env_box((14, .06, .22), (0, 2.48, .11), '#fff6e5')
        env_box((1.7, .1, 1.5), (1.05, 2.47, 1.75), '#ffffff', .05); env_box((1.45, .1, 1.25), (1.05, 2.44, 1.75), '#9ed3f0', .03); env_box((.07, .12, 1.3), (1.05, 2.41, 1.75), '#ffffff'); env_box((1.5, .12, .07), (1.05, 2.41, 1.75), '#ffffff')
        r = part({'s': 'cyl', 'size': [3.4, 2.4, .05], 'c': '#e88f7a', 'round': .02}); sc.collection.objects.link(r); r.location = (0, .1, .015); return
    if pl == 'beach':
        hide('ENV_bush', 'ENV_tree', 'ENV_tuft', 'ENV_path', 'ENV_hill', 'ENV_lamp', 'ENV_stone'); hide('ENV_ground'); env_box((40, 20, .3), (0, -5.6, -.15), '#ecd29a'); env_box((60, 40, .3), (0, 24, -.17), '#3f9fd0', .1); env_box((60, .7, .3), (0, 4.5, -.14), '#eef8fb', .12)
    elif pl == 'snow':
        for m, h in (('MAT_grass', '#eef3f8'), ('MAT_leaf', '#dfeaf2'), ('MAT_hill_near', '#e3edf5'), ('MAT_hill_far', '#d3e2ee'), ('MAT_path', '#f8fbff')): recolor(M[m], h)
        hide('ENV_tuft')
    elif pl == 'town':
        hide('ENV_bush', 'ENV_tree', 'ENV_tuft', 'ENV_hill', 'ENV_stone', 'ENV_lamp'); recolor(M['MAT_grass'], '#cfc4b2'); recolor(M['MAT_path'], '#a9a29a')
        for i, (x, ww, h, c) in enumerate(((-3.1, 1.9, 3.4, '#e8a07a'), (-1.1, 1.8, 2.7, '#f2d27a'), (.85, 1.8, 3.6, '#8fc3b5'), (2.8, 1.8, 2.9, '#d98f9e'))):
            env_box((ww, 1.4, h), (x, 4.6, h / 2), c, .06); roof = part({'s': 'cone', 'size': [1, 1, .9], 'c': '#8a5a44', 'top': .05}); sc.collection.objects.link(roof); roof.scale = (ww * 1.2, 1.9, 1); roof.location = (x, 4.6, h + .4)
            for a in (-.42, .42):
                for z in (h - .7, h - 1.6): env_box((.42, .1, .5), (x + a, 3.88, z), '#fff3c9', .03)
            env_box((.5, .1, .85), (x, 3.88, .43), '#7a5038', .03)
    elif pl != 'park': raise SystemExit(f'place {pl} は無い(park / beach / snow / town / room)')
    if we == 'night': world('#131c3d', '#2c3c70', '#6f86c9', .45); D['LGT_key'].data.energy = .55; D['LGT_key'].data.color = (.6, .72, 1); D['LGT_lamp'].data.energy = 160; m = env_ball((.9, .9, .9), (1.9, 12, 6.4), '#fff2b8').data.materials[0]; q = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); q.inputs['Emission Color'].default_value = (1, .9, .6, 1); q.inputs['Emission Strength'].default_value = 1
    elif we == 'sunny':
        world('#5fb4ea', '#cdebfa', '#e9f5ff', .7); D['LGT_key'].data.energy = 3.1; D['LGT_lamp'].data.energy = 0
        for x, y, z, k in ((-2.3, 14, 5.9, 1), (2.6, 15, 7.3, 1.25)):
            for dx, dz, r in ((-.75, 0, .9), (0, .25, 1.3), (.8, 0, 1)): env_ball((r * k * 1.25, r * k * .7, r * k), (x + dx * k, y, z + dz * k), '#ffffff')
    elif we == 'rain': hide('ENV_puddle', on=True)
    else: raise SystemExit(f'weather {we} は無い(sunny / rain / night)')
PL = S.get('place', 'park'); WE = 'sunny' if PL == 'room' else S.get('weather', 'sunny'); setplace(PL, WE)

# ---------- 雨
ro = None
if WE == 'rain':
    random.seed(11); NR = 560; drops = [(random.uniform(-3.4, 3.4), random.uniform(-1.6, 6), random.uniform(0, 5.2), random.uniform(.16, .34), random.uniform(5.2, 7.2)) for _ in range(NR)]
    rm = bpy.data.meshes.new('rain'); rm.from_pydata([(0, 0, 0)] * (NR * 4), [], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(NR)]); rm.materials.append(M['MAT_rain']); ro = D.new('rain', rm); sc.collection.objects.link(ro)
    def rain(t, faces, umb):
        co = []
        for x, y, z, l, v in drops:
            z = (z - v * t) % 5.2 - .1; x2 = x - .13 * (5 - z) + .3
            if any(math.hypot(x2 - u[0], y - u[1]) < .66 and z < u[2] for u in umb) or any(y < 0 and abs(x2 - a) < r and abs(z - l / 2 - b) < r + .1 for a, b, r in faces): co += [0, 9, -3] * 4; continue
            k = .0045; X = x2 - .13 * l; co += [x2 - k, y, z, x2 + k, y, z, X + k, y, z - l, X - k, y, z - l]
        rm.vertices.foreach_set('co', co); rm.update()

# ---------- キャラ
NAMES = ('dog', 'bear'); K = {'dog': 1.0, 'bear': 1.2}; TOP = {'dog': 1.2, 'bear': 1.56}
def show(names, on):
    for o in D:
        if o.name.startswith(names): o.scale = (1, 1, 1) if on else OFF
def mouth(n, m, k=1, wd=1):
    show((f'EXP_{n}_mouth_sad',), m == 'sad'); show((f'EXP_{n}_mouth_smile',), m == 'smile'); show((f'EXP_{n}_mouth_open', f'EXP_{n}_tongue'), m == 'open')
    if m == 'open':
        for p in ('mouth_open', 'tongue'): D[f'EXP_{n}_{p}'].scale = (wd, 1, k)
FACE = {'normal': ('N', 'smile', 0), 'happy': ('H', 'smile', 0), 'sad': ('N', 'sad', 1), 'cry': ('N', 'sad', 1), 'sweat': ('N', 'sad', 1), 'surprise': ('W', 'open', 1), 'angry': ('N', 'sad', -1), 'sleep': ('S', 'smile', 0), 'hurt': ('H', 'sad', 1)}
tears = {}
for n in NAMES:
    o = D['FX_tear'].copy(); sc.collection.objects.link(o); o.hide_render = False; o.parent = D[f'RIG_{n}_head']; o.matrix_parent_inverse.identity(); tears[n] = o
PUP = {(n, s): D[f'EXP_{n}_pupil{s}'].location.copy() for n in NAMES for s in (1, -1)}
LEG = {(n, p, s): D[f'HERO_{n}_{p}{s}'].location.copy() for n in NAMES for p in ('leg', 'foot') for s in (1, -1)}
def reach(n, side, tgt):
    R, E = D[f'RIG_{n}'], D[f'RIG_{n}_arm{side}']; bpy.context.view_layer.update(); v = R.matrix_world.inverted() @ Vector(tgt) - E.location
    E.rotation_mode = 'QUATERNION'; E.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(v); E.scale = (1, 1, max(.7, min(2.5, v.length / AL)))
def arm(n, side, d): E = D[f'RIG_{n}_arm{side}']; E.rotation_mode = 'QUATERNION'; E.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(Vector(d)); E.scale = (1, 1, 1)
POS = {'left': -.62, 'center': 0., 'right': .66}
def xy(n, a): p = a.get('at', 'center'); return (POS[p], 0.) if isinstance(p, str) else (p, 0.) if isinstance(p, (int, float)) else (p[0], p[1])

SC = S['scenes'] + [S['end']]; ST = T['scene'] + [T['total']]
for s in SC:
    s['things'] = s.get('things', [])
    for g in s['things']: g['root'], g['box'] = prop(g['prop']); [setattr(o, 'hide_render', True) for o in g['root'].children_recursive]
UM = [o for o in D if o.name.startswith('HERO_umb')]
def lines(i): return T['lines'][i] if i < len(T['lines']) else []
def since(i, key, t):   # key 番目のセリフからの秒数(None なら場面の初めから)
    return t - (ST[i] if key is None else lines(i)[key][0] - .08)
def state(i, n, t):
    """その時のキャラの指定(場面の指定 + いま話しているセリフの指定)"""
    a = dict(SC[i]['cast'][n]); a['_t'] = t - ST[i]
    if i < len(S['scenes']):
        for k, l in enumerate(S['scenes'][i]['lines']):
            if t >= lines(i)[k][0] - .08:
                for who, d in ([(l['who'], l)] if l['who'] == n else []) + ([(n, l['react'][n])] if n in l.get('react', {}) else []):
                    ch = {x: d[x] for x in ('face', 'pose', 'act', 'turn') if x in d}
                    if ch: a.update(ch); a['_t'] = t - lines(i)[k][0] + .08
    return a
def hero(i, n, t, j):
    a = state(i, n, t); u = t - ST[i]; R, H = D[f'RIG_{n}'], D[f'RIG_{n}_head']; k = K[n]; x, y = xy(n, a); z = 0; rx = rz = 0; ry = math.radians(a.get('tilt', 0)); yaw = math.radians(a.get('turn', -22 if x > .3 else 22 if x < -.3 else 0)); at = a['_t']
    e = env(math.floor(t * FPS) / FPS) if any(l['who'] == n and lines(i)[q][0] - .05 <= t <= lines(i)[q][1] + .05 for q, l in enumerate(SC[i].get('lines', []))) else 0
    hx, hy, hz = .02 * math.sin(t * 2.1 + k), .04 * math.sin(t * 1.7 + k * 3), .03 * math.sin(t * 1.3); sq = 1
    act, pose, face = a.get('act', 'still'), a.get('pose', 'down'), a.get('face', 'normal')
    en = a.get('enter')
    if en in ('left', 'right'):
        q = back(u / .55); x += (-1 if en == 'left' else 1) * 2.3 * (1 - q); z += abs(math.sin(u * math.pi / .275)) * .08 * (u < .55)
    elif en == 'pop': sq = max(.05, back(u / .35))
    elif en == 'drop': q = min(1, u / .3); z += 2.6 * (1 - q * q); b = (u - .3) / .22; sq = 1 - .18 * math.sin(min(1, max(0, b)) * math.pi)
    if act == 'jump': h = abs(math.sin(at * math.pi / .42)); z += .13 * h; sq *= .95 + .06 * h
    elif act == 'hop1': z += .2 * math.sin(min(1, at / .34) * math.pi)
    elif act == 'shake': x += .012 * j; rz += .02 * j
    elif act == 'sway': ry += .09 * math.sin(at * 4.5); hy += .1 * math.sin(at * 4.5)
    elif act == 'run': z += .06 * abs(math.sin(at * 15)); rx += .14; ry += .05 * math.sin(at * 15)
    elif act == 'push': rx += .28; x += .02 * math.sin(at * 9)
    elif act == 'nod': hx += .2 * max(0, math.sin(at * 8))
    elif act == 'no': hz += .35 * math.sin(at * 10)
    elif act == 'dizzy': hy += .16 * math.sin(at * 6); hx += .1 * math.cos(at * 6); ry += .06 * math.sin(at * 6)
    elif act == 'tumble': q = ss(at / .35); rx += -1.35 * q; z += .30 * q * k
    elif act != 'still': raise SystemExit(f'act {act} は無い')
    if a.get('to') is not None: x = x + (a['to'] - x) * ss((u - a.get('to_after', .2)) / a.get('to_time', .8))
    if pose == 'bow': rx += .3; hx += .35
    if pose == 'lie': ry += 1.45; z += .30 * k; x -= .55 * k; yaw = 0
    if pose == 'sit': z -= .10 * k
    R.location = (x, y, z); R.rotation_euler = (rx, ry, yaw + rz); R.scale = (k * (2 - sq if sq > .5 else sq), k * (2 - sq if sq > .5 else sq), k * sq)
    hz += {'left': -.45, 'right': .45}.get(a.get('look'), 0); hx += {'up': -.3, 'down': .28}.get(a.get('look'), 0); H.rotation_euler = (hx, hy, hz)
    for s_ in (1, -1):
        for p in ('leg', 'foot'):
            o = D[f'HERO_{n}_{p}{s_}']; o.location = LEG[n, p, s_].copy()
            if act in ('run', 'push'): w_ = math.sin(at * (15 if act == 'run' else 8)) * s_; o.location.y -= .09 * w_ * (1.4 if p == 'foot' else .7); o.location.z += .05 * max(0, w_)
            if pose == 'sit': o.location.y -= .16 if p == 'foot' else .07; o.location.z += .07
    bpy.context.view_layer.update(); loc = lambda *v: R.matrix_world @ Vector(v)
    if pose in ('down', 'bow', 'sit'): arm(n, 1, (.35, -.12, -.9 + .05 * math.sin(t * 2))); arm(n, -1, (-.35, -.12, -.9 - .05 * math.sin(t * 2)))
    elif pose == 'up': [arm(n, s_, (.55 * s_, -.25, .8 + .15 * math.sin(at * 9))) for s_ in (1, -1)]
    elif pose == 'wave': arm(n, -1, (-.35, -.12, -.9)); arm(n, 1, (.62 + .34 * math.sin(at * 9.5), -.25, .9))
    elif pose in ('point', 'reach'):
        s_ = 1 if a.get('turn', 22 if x < 0 else -22) > 0 else -1; arm(n, s_, (.9 * s_, -.45, .12)); arm(n, -s_, (-.35 * s_, -.12, -.9))
        if pose == 'reach': arm(n, -s_, (.35 * s_, -.9, .1))
    elif pose == 'cover': [reach(n, s_, H.matrix_world @ Vector((.15 * s_, -.42, .30))) for s_ in (1, -1)]
    elif pose == 'mouth': [reach(n, s_, H.matrix_world @ Vector((.10 * s_, -.46, .05))) for s_ in (1, -1)]
    elif pose == 'belly': [reach(n, s_, loc(.09 * s_, -.36, .36)) for s_ in (1, -1)]
    elif pose == 'think': reach(n, 1, H.matrix_world @ Vector((.10, -.40, .0))); arm(n, -1, (-.2, -.5, -.6)); H.rotation_euler.y += .12
    elif pose == 'hug': [arm(n, s_, (.12 * s_, -1, .05)) for s_ in (1, -1)]
    elif pose == 'lie': [arm(n, s_, (.5 * s_, -.4, -.5)) for s_ in (1, -1)]
    else: raise SystemExit(f'pose {pose} は無い')
    if face not in FACE: raise SystemExit(f'face {face} は無い')
    eye, m, br = FACE[face]; bl = eye == 'N' and int(t * FPS + k * 20) % 31 == 0
    show((f'EXP_{n}_eye1', f'EXP_{n}_eye-1', f'EXP_{n}_eyehl'), eye in 'NS'); show((f'EXP_{n}_happy',), eye == 'H'); show((f'EXP_{n}_wide', f'EXP_{n}_pupil'), eye == 'W'); show((f'EXP_{n}_brow',), br != 0)
    for s_ in (1, -1):
        b = D[f'EXP_{n}_brow{s_}']; b.location.z = .80 if br < 0 else 0; b.scale.z = -1 if br < 0 else b.scale.z
        if eye == 'S' or bl: D[f'EXP_{n}_eye{s_}'].scale = (1.1, 1, .12); D[f'EXP_{n}_eyehl{s_}'].scale = OFF
        D[f'EXP_{n}_pupil{s_}'].location = PUP[n, s_] + Vector((.008 * j, 0, 0))
    if m == 'open': mouth(n, 'open', .7 + .5 * e, .9)
    elif e > .2: mouth(n, 'open', .55 + .75 * e, .8 + .25 * e)
    else: mouth(n, m)
    tr = tears[n]; tr.scale = OFF
    if face == 'cry': q = at / 1.1 % 1; tr.location = (.23, -.30, .22 - .16 * q * q); tr.scale = (min(1, q * 4) * 1.25,) * 3
    elif face == 'sweat': q = at / 1.6 % 1; tr.location = (.27, -.24, .50 - .10 * q); tr.scale = (min(1, q * 5) * 1.2,) * 3
    bpy.context.view_layer.update()
def thing(i, g, t, j):
    root, (lo, hi, umb) = g['root'], g['box']; u = since(i, g.get('line'), t); k = g.get('scale', 1.); vis = u >= 0 and not (g.get('until') is not None and since(i, g['until'], t) >= 0)
    for o in root.children_recursive: o.hide_render = not vis
    if not vis: return None
    who = g.get('with'); side = 0; act = g.get('act', 'still')
    if who:
        R = D[f'RIG_{who}']; L = lambda x, y, z: R.matrix_world @ Vector((x, y, z)); wh = g.get('where', 'front'); hs = hi - lo; hw = hs.x * k / 2 / K[who]
        if wh == 'front': p = L(0, -.30 - hs.y * k / 2 / K[who], .42); hands = [(s_, L(min(.3, hw * .9) * s_, -.34, .42)) for s_ in (1, -1)]
        elif wh == 'over': p = L(0, -.05, 1.32 + hs.z * k / 2 / K[who]); hands = [(s_, L(min(.36, max(.2, hw * .8)) * s_, -.16, 1.30)) for s_ in (1, -1)]
        elif wh == 'hand': s_ = -1 if g.get('side') == 'left' else 1; p = L(.45 * s_, -.36, .62 + (0 if umb else .1)); hands = [(s_, L(.45 * s_, -.36, .62))]
        elif wh == 'head': p = L(0, 0, 1.20) + Vector((0, 0, hs.z * k / 2 - .02)); hands = []
        elif wh == 'back': p = L(0, .36 + hs.y * k / 2 / K[who], .5); hands = []
        elif wh == 'face': p = L(0, -.46 - hs.y * k / 2 / K[who], .88); hands = []
        else: raise SystemExit(f'where {wh} は無い')
        if umb: k *= K[who]
    else: a = g.get('at', [0, 0]); p = Vector((a[0], a[1], (a[2] if len(a) > 2 else 0) - lo.z * k)); hands = []
    if g.get('to'): b = g['to']; q = ss((since(i, g.get('to_line'), t) - g.get('to_after', 0)) / g.get('to_time', .6)); p = p.lerp(Vector((b[0], b[1], (b[2] if len(b) > 2 else 0) - lo.z * k)), q)
    en = g.get('enter', 'none'); ry = rx = rz = 0
    if en == 'pop': k *= max(.02, back(u / .35))
    elif en == 'drop': q = min(1, u / .32); p.z += 3.2 * (1 - q * q) + .12 * math.sin(min(1, max(0, (u - .32) / .25)) * math.pi)
    elif en in ('left', 'right'): p.x += (-1 if en == 'left' else 1) * 2.6 * (1 - ss(u / .5))
    elif en == 'up': p.z -= (hi.z - lo.z) * k * 1.1 * (1 - ss(u / .4))
    elif en != 'none': raise SystemExit(f'enter {en} は無い')
    if act == 'shake': p.x += .012 * j; ry += .03 * j
    elif act == 'sway': ry += .10 * math.sin(t * 5)
    elif act == 'bounce': p.z += .12 * abs(math.sin(t * math.pi / .42))
    elif act == 'spin': rz += t * 3
    elif act == 'roll': ry += t * 4
    elif act == 'float': p.z += .05 * math.sin(t * 3)
    elif act != 'still': raise SystemExit(f'小物の act {act} は無い')
    r = [math.radians(a) for a in g.get('rot', [0, 0, 0])]; root.location = p; root.rotation_euler = (r[0] + rx, r[1] + ry, r[2] + rz); root.scale = (k,) * 3; bpy.context.view_layer.update()
    if g.get('grip', True):
        for s_, h in hands: reach(who, s_, h)
    return root

# ---------- カメラ(キャラと小物が、文字の場所をあけて画面に収まる大きさを自動で決める)
CAM = D['CAM_main']; CAM.data.shift_x = 0; F = 1920 * CAM.data.lens / 36; CZ = 1.05
def view(i):
    """場面の (カメラの x, 距離, 上下のずらし)"""
    s = SC[i]; X0, X1, Z1 = [], [], []
    for n, a in s['cast'].items():
        x, _ = xy(n, a); lie = a.get('pose') == 'lie' or a.get('act') == 'tumble'
        for q in [x] + ([a['to']] if a.get('to') is not None else []): X0.append(q - .44 * K[n] * (1.5 if lie else 1)); X1.append(q + .44 * K[n] * (1.5 if lie else 1))
        Z1.append(TOP[n])
    for g in s['things']:
        lo, hi, umb = g['box']; k = g.get('scale', 1.)
        if g.get('bg'): continue
        if g.get('with'):
            n = g['with']; x, _ = xy(n, s['cast'][n]); h = (hi.z - lo.z) * k; wh = g.get('where', 'front'); X0.append(x + lo.x * k); X1.append(x + hi.x * k)
            if umb: Z1.append(1.95 * K[n])
            elif wh == 'over': Z1.append(1.32 * K[n] + h)
            elif wh == 'head': Z1.append(1.2 * K[n] + h)
        else:
            for a in [g.get('at', [0, 0])] + ([g['to']] if g.get('to') else []): X0.append(a[0] + lo.x * k); X1.append(a[0] + hi.x * k); Z1.append((a[2] if len(a) > 2 else 0) + (hi.z - lo.z) * k)
    x0, x1, z1 = min(X0), max(X1), max(Z1); wd = x1 - x0; end = i == len(SC) - 1
    if end: rx0, rx1, ry0, ry1 = 60, 1020, 640, 1280
    elif wd < 1.25: rx0, rx1, ry0, ry1 = 75, 650, 680, 1500     # 1人の場面: 文字は右
    else: rx0, rx1, ry0, ry1 = 95, 950, 840, 1500               # 2人の場面: 文字は上
    z = {'close': 1.18, 'wide': .82}.get(s.get('cam'), 1.)
    d = max(wd * F / (rx1 - rx0), z1 * F / (ry1 - ry0), 2.9) / z; k = F / d
    return (x0 + x1) / 2 - ((rx0 + rx1) / 2 - 540) / k, d, (ry1 - 960 - CZ * k) / 1920
VIEW = [view(i) for i in range(len(SC))]
def setframe(n):
    t = (n + .25) / FPS; i = max(q for q in range(len(SC)) if t >= ST[q] - 1e-6); j = (-1) ** n; s = SC[i]
    for c in NAMES:
        on = c in s['cast']
        for o in D:
            if o.name.startswith((f'HERO_{c}', f'EXP_{c}')): o.hide_render = not on
        tears[c].hide_render = not on
        if on: hero(i, c, t, j)
    umb = []
    for q, z in enumerate(SC):
        for g in z['things']:
            if q == i:
                r = thing(i, g, t, j)
                if r and g['box'][2]: umb.append((r.location.x - .2, r.location.y, r.location.z + .9))
            elif not g['box'][2]:
                for o in g['root'].children_recursive: o.hide_render = True
    if umb: [setattr(o, 'hide_render', False) for o in UM]
    elif UM: [setattr(o, 'hide_render', True) for o in UM]
    cx, d, sh = VIEW[i]; u = (t - ST[i]) / max(.5, (T['total'] if i == len(SC) - 1 else ST[i + 1]) - ST[i]); d *= 1 - .035 * ss(u); hit = s.get('shock')
    q = 0 if hit is None else max(0, 1 - (since(i, hit, t)) / .45) * (since(i, hit, t) >= 0)
    CAM.rotation_euler = (math.pi / 2, 0, 0); CAM.location = (cx + .02 * j * q, -d, CZ + .012 * j * q); CAM.data.shift_y = sh
    bpy.context.view_layer.update()
    if ro: rain(t, [(D[f'RIG_{c}'].location.x, .9 * K[c], .32 * K[c]) for c in s['cast']], umb)
    return i, t
def px(v): c = CAM.location; k = F / (v.y - c.y); return 540 + (v.x - c.x) * k, 960 - (v.z - c.z) * k + CAM.data.shift_y * 1920
def rect(P): q = [px(p) for p in P]; return [round(min(a for a, _ in q)), round(min(b for _, b in q)), round(max(a for a, _ in q)), round(max(b for _, b in q))]
def boxes(i):
    """いまのコマで、顔(文字を重ねない)・体・小物が画面のどこにあるか"""
    o = {'face': [], 'body': [], 'thing': []}
    for n in SC[i]['cast']:
        H, R = D[f'RIG_{n}_head'], D[f'RIG_{n}']; o['face'].append(rect([H.matrix_world @ Vector((a * .36, -.2, b)) for a in (-1, 1) for b in (-.06, .56)])); o['body'].append(rect([R.matrix_world @ Vector((a * .30, -.1, b)) for a in (-1, 1) for b in (0, .7)]))
    for g in SC[i]['things']:
        if any(not c.hide_render for c in g['root'].children_recursive) and not g.get('bg'):
            lo, hi, _ = g['box']; o['thing'].append(rect([g['root'].matrix_world @ Vector((a, b, c)) for a in (lo.x, hi.x) for b in (lo.y, hi.y) for c in (lo.z, hi.z)]))
    return o
if sel == 'layout':
    L = []
    for i, s in enumerate(SC):
        ts = [x for l in lines(i) for x in (l[0] + .35, l[1])] or [ST[i] + .8, T['total'] - .3]; L.append([boxes(setframe(int(t * FPS))[0]) for t in ts])
    json.dump(L, open(W + '/layout.json', 'w')); sys.exit()
r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 3; c.diffuse_bounces = 2; c.transparent_max_bounces = 12; c.seed = 3
r.resolution_percentage = pct; r.use_persistent_data = False; r.image_settings.media_type = 'IMAGE'; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 96
os.makedirs(W + '/f', exist_ok=True)
for n in map(int, sel.split(',')):
    t0 = time.time(); setframe(n); r.filepath = f'{W}/f/{n:04d}.jpg'; bpy.ops.render.render(write_still=True); print('F', n, round(time.time() - t0, 1), flush=True)
