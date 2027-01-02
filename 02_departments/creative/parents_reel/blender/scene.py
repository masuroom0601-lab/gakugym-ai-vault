"""④保護者リール(羊毛フェルト風3D)の絵を描く。build.py から呼ばれる(単体では使わない)。
使い方: python -I scene.py 作業場所 大きさ% 細かさ コマ番号,…|layout
作業場所に s.json(render.js --plan が作った、秒の入った台本)があること。layout は絵を描かず、顔の位置だけを layout.json に書く。
"""
import bpy, bmesh, sys, os, json, math, random, time
import numpy as np
from mathutils import Vector, Matrix, Euler
W, pct, spp, sel = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 12
S = json.load(open(W + '/s.json')); SEGS = S['segs']; COVER = S['cover_s']
bpy.ops.wm.open_mainfile(filepath=HERE + '/../../goro_reel/blender/scene-borrow.blend', use_scripts=False)   # 材質・明かり・カメラだけ使う
D, M, sc = bpy.data.objects, bpy.data.materials, bpy.context.scene
for o in list(D):
    if not o.name.startswith(('CAM_', 'LGT_')): D.remove(o)
    else: o.animation_data_clear()
ss = lambda x: (lambda x: x * x * (3 - 2 * x))(max(0, min(1, x)))
def back(x): x = max(0, min(1, x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2
rad = math.radians

# ---------- 材質
def lin(h): h = h.lstrip('#'); return [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))]
mats = {}
def felt(h, kind='felt'):
    """kind: felt(羊毛)/ skin(なめらか)/ gloss(つやつや)/ wood(木目)/ glow(光る)/ cloth(編み物)"""
    if (h, kind) in mats: return mats[h, kind]
    if kind in ('glow',):
        m = M.new('glow'); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = lin(h) + [1]; b.inputs['Emission Color'].default_value = lin(h) + [1]; b.inputs['Emission Strength'].default_value = 1.6
    else:
        m = M['MAT_dog_tan'].copy(); N = m.node_tree.nodes; lo, hi = {'felt': (.82, 1.12), 'skin': (.97, 1.03), 'gloss': (.98, 1.02), 'wood': (.72, 1.12), 'cloth': (.80, 1.12), 'wall': (.95, 1.03)}[kind]
        for n in N:
            if n.type == 'VALTORGB':
                for e, k in zip(n.color_ramp.elements, (lo, hi)): e.color = [min(1, c * k) for c in lin(h)] + [1]
            if n.type == 'BUMP': n.inputs['Strength'].default_value = {'felt': .5, 'skin': .10, 'gloss': .03, 'wood': .12, 'cloth': .6, 'wall': .18}[kind]
            if n.type == 'TEX_NOISE' and kind in ('wood', 'wall'): n.inputs['Scale'].default_value = {'wood': 7, 'wall': 22}[kind]
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs['Roughness'].default_value = {'gloss': .22, 'skin': .62, 'wood': .5}.get(kind, 1.)
                if kind == 'skin': n.inputs['Subsurface Weight'].default_value = .12; n.inputs['Subsurface Radius'].default_value = (.06, .025, .015); n.inputs['Subsurface Scale'].default_value = 1.
        if kind == 'wood':   # 木目: 模様を横に引きのばす
            t = m.node_tree; mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.35, 3.2, 3.2); tc = next(n for n in t.nodes if n.type == 'TEX_COORD'); tx = next(n for n in t.nodes if n.type == 'TEX_NOISE')
            t.links.new(tc.outputs['Object'], mp.inputs['Vector']); t.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
    mats[h, kind] = m; return m

# ---------- 形
def link(o, parent=None, at=(0, 0, 0), rot=(0, 0, 0)): sc.collection.objects.link(o); o.parent = parent; o.location = at; o.rotation_euler = [rad(a) for a in rot]; return o
def empty(name='E', parent=None, at=(0, 0, 0), rot=(0, 0, 0)): return link(D.new(name, None), parent, at, rot)
def mesh(bm, mat, smooth=True):
    me = bpy.data.meshes.new('P'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return D.new('P', me)
def ball(size, c, kind='felt', shape=None, seg=(40, 24)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=.5)
    for v in bm.verts:
        k = shape(v.co * 2) if shape else 1   # shape: 単位球の向き → ふくらみ(髪やエプロンの形)
        v.co = Vector((v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2] * k))
    return mesh(bm, felt(c, kind))
def box(size, c, kind='felt', rnd=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts); o = mesh(bm, felt(c, kind)); b = o.modifiers.new('b', 'BEVEL'); b.width = min(size) * .3 if rnd is None else min(rnd, min(size) * .49); b.segments = 4; return o
def cyl(d, h, c, kind='felt', top=None, rnd=.02, seg=40):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=d / 2, radius2=(d if top is None else top) / 2, depth=h); o = mesh(bm, felt(c, kind)); b = o.modifiers.new('b', 'BEVEL'); b.width = min(rnd, h * .3, d * .3); b.segments = 3; b.limit_method = 'ANGLE'; b.angle_limit = rad(50); return o
def ring(d, th, c, kind='felt', sq=1.):
    r = th / 2; R = d / 2 - r; n, q = 48, 14; bm = bmesh.new(); vs = [[bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a) * sq, r * math.sin(b))) for b in (j * math.tau / q for j in range(q))] for a in (i * math.tau / n for i in range(n))]
    for i in range(n):
        for j in range(q): bm.faces.new((vs[i][j], vs[(i + 1) % n][j], vs[(i + 1) % n][(j + 1) % q], vs[i][(j + 1) % q]))
    return mesh(bm, felt(c, kind))
def tube(pts, r, c, kind='felt'):
    cu = bpy.data.curves.new('tube', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True; s = cu.splines.new('NURBS' if len(pts) > 2 else 'POLY'); s.points.add(len(pts) - 1)
    for q, v in zip(s.points, pts): q.co = (*v, 1)
    if len(pts) > 2: s.use_endpoint_u = True; s.order_u = 3
    cu.materials.append(felt(c, kind)); return D.new('P', cu)
_rng = np.random.default_rng(5)
def fuzz(o, n, L, w=.0035, droop=.25):
    """表面に短い毛をはやして、羊毛フェルトの手ざわりにする"""
    me = o.data; me.calc_loop_triangles(); t = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3); co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    a, b, c = co[t[:, 0]], co[t[:, 1]], co[t[:, 2]]; cr = np.cross(b - a, c - a); ar = np.linalg.norm(cr, axis=1); i = _rng.choice(len(t), n, p=ar / ar.sum()); nr = cr[i] / ar[i][:, None]
    u, v = _rng.random((2, n, 1)); f = (u + v > 1); u, v = np.where(f, 1 - u, u), np.where(f, 1 - v, v); p = a[i] + u * (b - a)[i] + v * (c - a)[i]
    d = nr + _rng.normal(0, .55, (n, 3)) - [0, 0, droop]; d /= np.linalg.norm(d, axis=1)[:, None]; l = L * _rng.uniform(.45, 1.15, (n, 1)); s = np.cross(d, _rng.normal(0, 1, (n, 3))); s /= np.linalg.norm(s, axis=1)[:, None]
    V = np.stack([p - s * w / 2 - nr * .004, p + s * w / 2 - nr * .004, p + d * l], 1).reshape(-1, 3); fm = bpy.data.meshes.new('fuzz'); fm.from_pydata(V.tolist(), [], [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(n)]); fm.materials.append(me.materials[0]); return link(D.new('fuzz', fm), o)
FONT = None
for f in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', '/usr/share/fonts/truetype/fonts-japanese-gothic.ttf'):
    if os.path.exists(f): FONT = bpy.data.fonts.load(f); break
def text(s, size, c, maxw, kind='gloss', thick=.0):
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = s.replace('/', '\n'); cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = .004 + thick; cu.offset = .004 * size / .3; cu.space_line = 1.05
    if FONT: cu.font = FONT
    cu.materials.append(felt(c, kind)); o = D.new('txt', cu); sc.collection.objects.link(o); bpy.context.view_layer.update(); k = min(1, maxw / max(.01, o.dimensions.x)); sc.collection.objects.unlink(o); o.scale = (k,) * 3; return o

# ---------- 人
SKIN = {'mom': '#fbdcc4', 'kid': '#f8d3b6', 'boy': '#fad8bf', 'girl': '#fce0cb'}; HAIR = {'mom': '#5a3423', 'kid': '#2b2320', 'boy': '#7a4b2a', 'girl': '#3a2620'}; TOPC = {'mom': '#4f9d83', 'kid': '#ef8a35', 'boy': '#5b8fd6', 'girl': '#e07a93'}
HX, HY, HZ = .76, .68, .70   # 頭の大きさ
def face_y(x, z): return -HY / 2 * math.sqrt(max(.05, 1 - (2 * x / HX) ** 2 - (2 * z / HZ) ** 2))
class Person: pass
def person(key, d):
    look = d.get('look', 'boy'); look = look if look in SKIN else 'boy'; P = Person(); P.look, P.key = look, key; P.k = {'mom': 1.06, 'kid': 1.02, 'boy': 1.02, 'girl': 1.}[look]; sk, hr, tp = SKIN[look], d.get('hair') or HAIR[look], d.get('body') or TOPC[look]; pants = {'mom': '#6b5a78', 'girl': '#4a5a86'}.get(look, '#3d4c74')
    R = P.R = empty('R'); H = P.H = empty('H', R, (0, 0, .74)); P.z = HZ / 2 - .05
    C = empty('C', H, (0, 0, P.z))   # 頭の中心
    link(ball((HX, HY, HZ), sk, 'skin', lambda v: 1 - .04 * max(0, -v.z) * (1 - abs(v.x)), (64, 40)), C)
    for s in (1, -1): link(ball((.10, .09, .14), sk, 'skin'), C, (.375 * s, .02, -.04))
    # 髪: 球のうち、髪のはえる所だけ頭より外にふくらませる
    def hair(v):
        x, y, z = v.x, v.y, v.z
        if look == 'mom': line = .30 + .34 * min(1, abs(x + .22) * 1.5) * -1 + .12 if y < -.1 else -.45
        elif look == 'girl': line = .22 + .05 * math.sin(x * 16) - .35 * max(0, abs(x) - .55) if y < -.1 else -.7
        else: line = .30 + .09 * math.sin(x * 17 + 1) - .5 * max(0, abs(x) - .62) if y < -.1 else -.38
        if -.1 <= y < .25: line = min(line, -.05 if look in ('kid', 'boy') else -.35)
        e = ss((z - line) / .10); return .93 + e * (.155 + .03 * max(0, z))
    h = link(ball((HX, HY, HZ), hr, 'felt', hair, (112, 72)), C); fuzz(h, 15000, .034, .004)
    if look == 'mom':
        b = link(ball((.34, .32, .30), hr), C, (0, .10, .45)); fuzz(b, 3500, .03); link(ring(.27, .06, '#e5605a', 'cloth'), C, (0, .08, .345))
    elif look == 'girl':
        for s in (1, -1): b = link(ball((.22, .22, .46), hr), C, (.43 * s, .10, -.16), (0, -14 * s, 0)); fuzz(b, 3000, .03); link(ring(.15, .05, '#e5605a', 'cloth'), C, (.41 * s, .09, .06), (0, 70, 0))
    else:
        for i, (x, y, a, b_) in enumerate(((-.16, -.08, -24, -16), (.0, -.06, 4, -20), (.15, -.04, 28, -12), (-.06, .10, -10, 12), (.09, .10, 16, 14))): q = link(cyl(.17, .22, hr, 'felt', .01), C, (x, y, .39), (b_, a, 0)); fuzz(q, 500, .03)
    # 顔
    P.eyes, P.hap, P.wide, P.brow, P.pup = [], [], [], [], []
    ez = -.02
    for s in (1, -1):
        x = .142 * s; y = face_y(x, ez); e = empty('e', C, (x, y - .004, ez), (0, 0, 24 * s * .8)); link(ball((.088, .036, .122), '#2a1d1a', 'gloss'), e); link(ball((.030, .02, .034), '#ffffff', 'glow'), e, (-.016, -.014, .028)); link(ball((.016, .012, .018), '#ffffff', 'glow'), e, (.016, -.015, -.026)); P.eyes.append(e)
        P.hap.append(link(tube([(a, face_y(x + a, ez + b) - .012 - y, b) for a, b in ((-.055, -.02), (-.032, .02), (0, .034), (.032, .02), (.055, -.02))], .0105, '#2a1d1a', 'gloss'), C, (x, y, ez)))
        w = empty('w', C, (x, y - .002, ez), (0, 0, 20 * s)); link(ball((.135, .04, .155), '#ffffff', 'gloss'), w); P.pup.append(link(ball((.05, .026, .058), '#2a1d1a', 'gloss'), w, (0, -.018, 0))); P.wide.append(w)
        bz = ez + .125; P.brow.append(link(tube([(a, face_y(x + a, bz + b) - .012 - face_y(x, bz), b) for a, b in ((-.05, -.006), (0, .010), (.05, -.006))], .0115, hr), C, (x, face_y(x, bz), bz)))
        cx, cz = .225 * s, -.125; c = link(ball((.125, .03, .085), '#ee8f86', 'felt'), C, (cx, face_y(cx, cz) + .006, cz), (0, 0, 40 * s))
    link(ball((.045, .035, .034), sk, 'skin'), C, (0, face_y(0, -.085) - .008, -.085))
    mz = -.165; my = face_y(0, mz)
    def mline(pts): return link(tube([(a, face_y(a, mz + b) - .010 - my, b) for a, b in pts], .0105, '#7a2f2a', 'gloss'), C, (0, my, mz))
    P.m = {'smile': mline(((-.06, .012), (-.035, -.014), (0, -.024), (.035, -.014), (.06, .012))), 'sad': mline(((-.05, -.022), (-.028, .002), (0, .010), (.028, .002), (.05, -.022))), 'flat': mline(((-.035, 0), (0, .002), (.035, 0)))}
    P.mo = empty('mo', C, (0, my + .006, mz - .012)); link(ball((.115, .05, .095), '#8c2f33', 'gloss'), P.mo); link(ball((.075, .03, .040), '#e9838a', 'gloss'), P.mo, (0, -.014, -.026))
    P.tear = link(ball((.045, .035, .065), '#8fd0f5', 'gloss'), C, (.24, face_y(.24, -.08) - .01, -.08)); P.sweat = link(ball((.05, .04, .085), '#8fd0f5', 'gloss'), C, (.30, -.24, .18))
    # 体
    B = P.B = empty('B', R); body = link(ball((.54, .44, .62), tp, 'cloth', lambda v: 1 + .06 * max(0, -v.z), (56, 36)), B, (0, 0, .47)); fuzz(body, 7000, .020, .003)
    P.legs = []
    for s in (1, -1):
        g = empty('g', R, (.125 * s, 0, .26)); link(cyl(.19, .24, pants, 'cloth', .20, .05), g, (0, 0, -.10)); f = link(ball((.19, .29, .14), '#f4f1ea' if look != 'mom' else '#e58d7a', 'felt'), g, (0, -.05, -.20)); fuzz(f, 900, .014, .003); P.legs.append(g)
    link(ring(.33, .085, tp if look != 'mom' else '#f7efdf', 'cloth', .85), B, (0, -.01, .735))
    if look == 'mom':
        ap = link(ball((.54, .44, .62), '#f7efdf', 'cloth', lambda v: .9 + .165 * ss((-v.y - .18 - .25 * max(0, v.z)) / .12) * ss((.62 - v.z) / .12), (72, 48)), B, (0, 0, .47)); fuzz(ap, 2500, .012, .003)
        pk = link(box((.20, .03, .13), '#e5605a', 'cloth', .02), B, (0, -.238, .40), (6, 0, 0)); link(ball((.04, .02, .04), '#ffffff', 'gloss'), pk, (0, -.02, 0)); link(ring(.57, .035, '#e5605a', 'cloth', .82), B, (0, 0, .535))
    elif look in ('kid', 'boy'):
        link(ring(.44, .16, tp, 'cloth', .8), B, (0, .09, .70), (-24, 0, 0)); link(box((.26, .05, .13), tp, 'cloth', .03), B, (0, -.205, .36), (8, 0, 0))
        for s in (1, -1): link(tube([(0, 0, 0), (.01 * s, -.02, -.07), (.012 * s, -.018, -.15)], .010, '#ffffff', 'cloth'), B, (.06 * s, -.19, .68))
    P.arm = []
    for s in (1, -1):
        a = empty('a', B, (.235 * s, -.03, .63)); sl = link(cyl(.145, .30, tp, 'cloth', .165, .06), a, (0, 0, -.13)); sl.rotation_euler = (0, 0, 0); fuzz(sl, 1400, .018, .003); link(ball((.18, .18, .18), tp, 'cloth'), a, (0, 0, -.01)); hd = empty('h', a, (0, 0, -.335)); link(ball((.145, .145, .15), sk, 'skin'), hd); link(ball((.055, .06, .085), sk, 'skin'), hd, (-.065 * s, -.02, .01), (0, 25 * s, 0)); P.arm.append((a, hd))
    P.all = [o for o in R.children_recursive if o.type != 'EMPTY'] ; P.hold = {}
    return P

# ---------- 手に持つ物
def holdable(n):
    E = empty('hold')
    if n == 'phone': link(box((.16, .025, .29), '#2b2f3a', 'gloss', .03), E); link(box((.135, .006, .25), '#a9dcff', 'glow', .01), E, (0, -.013, 0)); link(box((.05, .012, .05), '#15181f', 'gloss', .02), E, (.035, .014, .09))
    elif n == 'book': link(box((.34, .05, .25), '#e5605a', 'felt', .02), E); link(box((.31, .055, .22), '#fffaf0', 'gloss', .01), E, (0, -.004, 0)); link(box((.02, .06, .25), '#c84b45'), E)
    elif n == 'paper': link(box((.26, .01, .34), '#ffffff', 'gloss', .005), E); link(text('模試', .06, '#55606e', .2), E, (0, -.008, .11), (90, 0, 0)); [link(box((.18, .004, .012), '#b9c2cf', 'gloss', .002), E, (0, -.007, .03 - .05 * i)) for i in range(4)]
    elif n == 'test': link(box((.28, .01, .36), '#ffffff', 'gloss', .005), E); link(text('42', .16, '#e23b3b', .24), E, (0, -.008, .05), (90, 0, 0)); [link(box((.2, .004, .012), '#b9c2cf', 'gloss', .002), E, (0, -.007, -.06 - .04 * i)) for i in range(3)]
    elif n == 'cup': link(cyl(.15, .15, '#ffffff', 'gloss', .17), E); link(cyl(.145, .01, '#8a5a34', 'gloss'), E, (0, 0, .07)); link(ring(.12, .03, '#ffffff', 'gloss'), E, (.10, 0, 0), (90, 0, 0)); link(cyl(.168, .04, '#5b8fd6', 'gloss', .172), E, (0, 0, .02))
    elif n == 'bento': link(box((.34, .24, .11), '#c0413b', 'gloss', .03), E); link(box((.30, .20, .03), '#ffffff', 'felt', .02), E, (0, 0, .05)); link(ball((.06, .06, .05), '#e23b3b'), E, (-.07, 0, .07)); link(box((.11, .16, .04), '#f2c84b'), E, (.07, 0, .065))
    elif n == 'pen': link(cyl(.03, .22, '#f2c84b', 'gloss', rnd=.004), E, (0, 0, 0)); link(cyl(.03, .05, '#f3d7b5', 'wood', .004, .001), E, (0, 0, -.13), (180, 0, 0)); link(cyl(.032, .03, '#e5605a', 'felt'), E, (0, 0, .12))
    elif n == 'ladle': link(cyl(.03, .36, '#a8714a', 'wood', rnd=.01), E, (0, 0, .06)); link(ball((.15, .15, .11), '#c9ced6', 'gloss', lambda v: 1 if v.z < .25 else .8), E, (0, -.02, -.15))
    elif n == 'letter': link(box((.36, .02, .25), '#fffaf0', 'gloss', .01), E); link(ball((.05, .02, .05), '#e5605a', 'gloss'), E, (0, -.014, .01)); link(tube([(-.17, -.012, .11), (0, -.014, .0), (.17, -.012, .11)], .004, '#cfc6b6'), E)
    elif n == 'omamori': link(box((.16, .05, .22), '#d8413b', 'cloth', .03), E); link(box((.07, .055, .15), '#f2c84b', 'cloth', .01), E, (0, 0, -.005)); link(ring(.08, .018, '#ffffff'), E, (0, 0, .14), (90, 0, 0))
    elif n == 'timer': link(cyl(.24, .08, '#ffffff', 'gloss'), E, (0, 0, 0), (90, 0, 0)); link(ring(.27, .05, '#e5605a', 'gloss'), E, (0, 0, 0), (90, 0, 0)); link(box((.014, .01, .09), '#333333', 'gloss', .002), E, (0, -.045, .04)); link(box((.07, .01, .014), '#333333', 'gloss', .002), E, (.03, -.045, 0))
    else: raise SystemExit(f'item「{n}」は無い(phone book paper test cup bento pen ladle letter omamori timer)')
    return E

# ---------- 場所(set)
class Set: pass
def begin(): return {o.name for o in D}
def plant(E, x, y, k=1.):
    p = empty('pl', E, (x, y, 0)); p.scale = (k,) * 3; link(cyl(.30, .32, '#d9825b', 'felt', .40), p, (0, 0, .16)); link(cyl(.36, .03, '#6b4a35'), p, (0, 0, .31))
    for i in range(9): a = i * 2.4; l = link(ball((.20, .09, .52), ('#4f9a5b', '#62ad69', '#438a50')[i % 3]), p, (.13 * math.cos(a), .13 * math.sin(a), .58 + .05 * (i % 3)), (-28 * math.sin(a), 28 * math.cos(a), 0)); fuzz(l, 250, .02)
def window(E, x, z, w, h, night, y=2.5):
    link(box((w + .22, .12, h + .22), '#fffaf2', 'wood', .03), E, (x, y, z)); link(box((w, .05, h), '#26366b' if night else '#a9dcf7', 'glow' if not night else 'gloss', .01), E, (x, y - .05, z))
    if night: link(ball((.34, .05, .34), '#fff2b8', 'glow'), E, (x + w * .2, y - .09, z + h * .18)); [link(ball((.035,) * 3, '#fff6d0', 'glow'), E, (x + w * a, y - .09, z + h * b)) for a, b in ((-.35, .3), (-.2, -.05), (-.05, .36), (.36, -.12), (-.38, -.22))]
    else: [link(ball((w * .36 * k, .04, .22 * k), '#ffffff', 'glow'), E, (x + a * w, y - .085, z + b * h)) for a, b, k in ((-.18, .18, 1), (-.05, .22, .8), (.22, -.08, .9))]
    link(box((.05, .09, h), '#fffaf2', 'wood', .01), E, (x, y - .09, z)); link(box((w, .09, .05), '#fffaf2', 'wood', .01), E, (x, y - .09, z))
def curtain(E, x, z, w, h, c, y=2.4):
    for s in (1, -1):
        for i in range(4): link(cyl(.15, h + .35, c, 'cloth', .17), E, (x + s * (w / 2 + .17 + .10 * i - .12), y, z - .05))
    link(cyl(.05, w + 1.2, '#b98556', 'wood'), E, (x, y, z + h / 2 + .2), (0, 90, 0))
def frame(E, x, z, w, h, c, art, y=2.5): link(box((w, .07, h), c, 'wood', .02), E, (x, y, z)); link(box((w - .12, .08, h - .12), '#fffaf0', 'gloss', .01), E, (x, y - .01, z)); art(E, x, y - .06, z)
def books(E, x, y, z, n, seed=1, h=.34):
    r = random.Random(seed); X = x
    for i in range(n): w = r.uniform(.05, .10); hh = h * r.uniform(.75, 1.); link(box((w, .24, hh), r.choice(('#e5605a', '#5b8fd6', '#f2c84b', '#62ad69', '#ef8a35', '#8d74c0', '#f7efdf')), 'felt', .012), E, (X + w / 2, y, z + hh / 2), (0, r.choice((0, 0, 0, 4)), 0)); X += w + .008
def table(E, x, y, w, d, h, c, leg=.09):
    link(box((w, d, .07), c, 'wood', .025), E, (x, y, h - .035)); [link(cyl(leg, h - .06, c, 'wood'), E, (x + a * (w / 2 - .1), y + b * (d / 2 - .1), (h - .06) / 2)) for a in (1, -1) for b in (1, -1)]
def clock(E, x, z, y=2.47, hh=7, mm=30, d=.62):
    link(cyl(d, .09, '#fffdf7', 'gloss'), E, (x, y, z), (90, 0, 0)); link(ring(d + .08, .08, '#e5605a', 'gloss'), E, (x, y - .02, z), (90, 0, 0))
    for a, l, t in ((hh * 30 + mm / 2, .17, .035), (mm * 6, .24, .024)): e = empty('h', E, (x, y - .06, z), (0, a, 0)); link(box((t, .02, l * d / .62), '#3a2c28', 'gloss', .005), e, (0, 0, l * d / 1.24))
    for i in range(12): a = rad(30 * i); link(ball((.03, .015, .03), '#3a2c28', 'gloss'), E, (x + math.sin(a) * d * .41, y - .05, z + math.cos(a) * d * .41))
def room(E, wall, floor, skirt='#fff6e8', rug=None, half=None):
    link(box((16, 12, .2), floor, 'wood', .01), E, (0, -3, -.1)); link(box((16, .2, 9), wall, 'wall', .01), E, (0, 2.65, 4.3)); link(box((16, .08, .26), skirt, 'wood', .02), E, (0, 2.52, .13))
    for i in range(-9, 10): link(box((.012, 12, .01), '#8a6242', 'felt', .002), E, (i * .55, -3, .001))
    if half: link(box((16, .06, 1.15), half, 'wall', .01), E, (0, 2.54, .7)); link(box((16, .10, .07), skirt, 'wood', .02), E, (0, 2.52, 1.3))
    if rug: r = link(cyl(3.5, .05, rug, 'cloth'), E, (0, .1, .02)); r.scale = (1, .68, 1); fuzz(r, 9000, .04, .006); q = link(ring(3.2, .05, '#fff6e8', 'cloth'), E, (0, .1, .045)); q.scale = (1, .68, 1)
def lamp(E, x, y, z, c='#f2c84b'): link(cyl(.02, 9 - z, '#4b4340'), E, (x, y, (9 + z) / 2)); link(cyl(.62, .34, c, 'cloth', .22), E, (x, y, z)); link(ball((.2, .2, .2), '#fff3c9', 'glow'), E, (x, y, z - .14))
def outdoor(E, ground='#8fbf73'):
    link(box((40, 30, .3), ground, 'felt', .02), E, (0, 5, -.15))
    for x, y, w, h, c in ((-6, 15, 13, 7, '#9fcf9a'), (6, 16, 14, 6, '#b3dbb0'), (1, 18, 16, 8, '#c6e6c6')): link(ball((w, 4, h), c), E, (x, y, 0))
def tree(E, x, y, k=1., c=('#5fa35d', '#73b56c', '#4f9150')):
    t = empty('tr', E, (x, y, 0)); t.scale = (k,) * 3; link(cyl(.24, 1.1, '#8a5a3a', 'wood', .18), t, (0, 0, .5))
    for i, (a, b, z, s) in enumerate(((0, 0, 1.55, 1.25), (-.42, -.1, 1.25, .8), (.42, -.05, 1.3, .85), (.1, -.25, 1.15, .7))): q = link(ball((s, s * .95, s * .9), c[i % 3]), t, (a, b, z)); fuzz(q, 1800, .05, .008)
def cloud(E, x, y, z, k=1.): [link(ball((r * 1.3 * k, r * .7 * k, r * k), '#ffffff'), E, (x + a * k, y, z + b * k)) for a, b, r in ((-.75, 0, .9), (0, .25, 1.3), (.8, 0, 1))]
def chalk(E, x, z, w, h, s, y=2.5):
    link(box((w + .2, .10, h + .2), '#b98556', 'wood', .03), E, (x, y, z)); link(box((w, .12, h), '#2f6650', 'wall', .01), E, (x, y - .01, z)); link(box((w * .9, .14, .05), '#b98556', 'wood', .01), E, (x, y - .1, z - h / 2 - .08))
    if s.strip(): link(text(s, min(.46, h * .42), '#f6f6ec', w * .86, 'skin'), E, (x, y - .075, z), (90, 0, 0))
def deskset(E, x, y, c='#d9a066', lampon=True):
    table(E, x, y, 1.35, .62, .62, c); link(box((.34, .24, .02), '#ffffff', 'gloss', .01), E, (x - .02, y - .06, .632), (0, 0, 4)); link(box((.012, .24, .024), '#c9ced6', 'gloss', .002), E, (x - .02, y - .06, .634), (0, 0, 4)); books(E, x + .33, y + .08, .62, 4, 3, .30)
    if lampon: link(cyl(.20, .03, '#e5605a', 'gloss'), E, (x - .50, y + .10, .64)); link(tube([(0, 0, 0), (-.03, 0, .20), (.06, 0, .38)], .014, '#e5605a', 'gloss'), E, (x - .50, y + .10, .64)); link(cyl(.24, .15, '#e5605a', 'gloss', .09), E, (x - .41, y + .08, 1.02), (0, -28, 0)); link(ball((.10, .10, .10), '#fff3c9', 'glow'), E, (x - .40, y + .07, .96))
    link(cyl(.11, .15, '#5b8fd6', 'gloss'), E, (x + .22, y - .17, .70)); [link(cyl(.022, .2, k, 'gloss', rnd=.003), E, (x + .22 + a, y - .17, .80), (b, a * 300, 0)) for a, b, k in ((-.02, 5, '#f2c84b'), (.02, -6, '#62ad69'), (0, 10, '#e5605a'))]
def chair(E, x, y, c='#b98556'): link(box((.46, .44, .07), c, 'wood', .03), E, (x, y, .36)); link(box((.46, .07, .52), c, 'wood', .03), E, (x, y + .22, .68)); [link(cyl(.06, .34, c, 'wood'), E, (x + a * .18, y + b * .17, .17)) for a in (1, -1) for b in (1, -1)]
def heart(E, x, y, z): [link(ball((.15, .04, .17), '#e5605a', 'felt'), E, (x + .04 * s, y, z + .02), (0, 32 * s, 0)) for s in (1, -1)]
def star(E, x, y, z): link(cyl(.24, .05, '#f2c84b', 'felt', seg=5), E, (x, y, z), (90, 0, 0))
NIGHT = {'bedroom', 'night', 'citynight', 'oneroom', 'famires'}
ALIAS = {'outside': 'street', 'plaza': 'street', 'campus': 'gate', 'office': 'street', 'map': 'street', 'space': 'night', 'citynight': 'night', 'oneroom': 'bedroom', 'famires': 'cafeteria', 'library': 'library', 'juku': 'classroom', 'lecture': 'classroom', 'clubroom': 'classroom', 'train': 'station'}
def build_set(name, sign):
    st = Set(); E = st.E = empty('SET_' + name); st.seat = None; st.bed = None; st.night = name in NIGHT; st.name = name; k = ALIAS.get(name, name)
    if k == 'living':
        room(E, '#f6dcb4', '#c98f5c', rug='#f0a58f'); window(E, 1.0, 1.95, 1.5, 1.25, False); curtain(E, 1.0, 1.95, 1.5, 1.25, '#8fc9b4'); frame(E, -1.15, 2.35, .74, .62, '#b98556', heart)
        sf = empty('sf', E, (-1.05, 1.75, 0)); link(box((1.9, .8, .42), '#6fa8a0', 'cloth', .14), sf, (0, 0, .30)); link(box((1.9, .28, .72), '#6fa8a0', 'cloth', .12), sf, (0, .36, .66)); [link(box((.26, .84, .58), '#5f978f', 'cloth', .11), sf, (.98 * s, 0, .40)) for s in (1, -1)]; link(box((.46, .18, .42), '#f2c84b', 'cloth', .08), sf, (-.5, .05, .70), (-14, 8, 0)); link(box((.42, .18, .40), '#e5605a', 'cloth', .08), sf, (.45, .05, .68), (-14, -8, 0))
        plant(E, 2.05, 1.9, 1.15); lamp(E, -.1, 1.2, 3.25); link(box((1.2, .4, .5), '#b98556', 'wood', .03), E, (1.0, 2.15, .25)); link(box((.9, .06, .5), '#2b2f3a', 'gloss', .02), E, (1.0, 2.1, .80)); books(E, -1.7, 2.4, 1.62, 7, 4, .3); link(box((.95, .3, .05), '#b98556', 'wood', .01), E, (-1.35, 2.4, 1.6)); st.low = (.58, -.10)
    elif k == 'kitchen':
        room(E, '#fbe9c9', '#d8a873', half='#bfe0d2'); window(E, .2, 2.2, 1.3, .95, False)
        link(box((4.2, .7, .84), '#fff6e8', 'wood', .03), E, (-.5, 2.1, .42)); link(box((4.3, .76, .08), '#c98f5c', 'wood', .03), E, (-.5, 2.08, .88)); [link(box((.62, .05, .6), '#9fd0c0', 'wood', .03), E, (-2.2 + .72 * i, 1.74, .45)) for i in range(6)]; [link(ball((.05, .05, .05), '#f2c84b', 'gloss'), E, (-1.98 + .72 * i, 1.70, .66)) for i in range(6)]
        link(cyl(.46, .24, '#e5605a', 'gloss', .48), E, (-1.15, 2.0, 1.05)); link(cyl(.48, .05, '#e5605a', 'gloss', .30), E, (-1.15, 2.0, 1.20)); link(ball((.08,) * 3, '#3a2c28', 'gloss'), E, (-1.15, 2.0, 1.26)); link(cyl(.24, .2, '#ffffff', 'gloss'), E, (-.45, 2.05, 1.02)); [link(ball((.15, .15, .14), c), E, (x, 1.95, 1.0)) for x, c in ((.55, '#e5605a'), (.72, '#f2c84b'), (.64, '#62ad69'))]
        link(box((.95, .85, 2.1), '#eef1f4', 'gloss', .07), E, (2.15, 2.05, 1.05)); link(box((.96, .02, .03), '#aab4bf', 'gloss', .005), E, (2.15, 1.62, 1.35)); link(box((.05, .06, .34), '#aab4bf', 'gloss', .02), E, (1.80, 1.60, 1.05)); link(box((.2, .02, .24), '#fff3a8', 'gloss', .005), E, (2.2, 1.61, 1.72), (0, 5, 0)); link(box((.2, .02, .2), '#ffc2c8', 'gloss', .005), E, (2.42, 1.61, 1.62), (0, -6, 0))
        link(box((1.7, .34, .05), '#c98f5c', 'wood', .01), E, (-1.5, 2.4, 2.0)); [link(cyl(.19, .26, c, 'gloss'), E, (-2.1 + .32 * i, 2.38, 2.16)) for i, c in enumerate(('#5b8fd6', '#f2c84b', '#e5605a', '#62ad69'))]; lamp(E, .35, .7, 3.1, '#9fd0c0'); st.seat = (.55, .42); table(E, .55, -.10, 1.5, .74, .62, '#d9a066'); chair(E, .55, .55); [link(cyl(.30, .035, '#ffffff', 'gloss', .34), E, (x, -.12, .64)) for x in (.05,)]; link(cyl(.14, .15, '#5b8fd6', 'gloss', .16), E, (1.08, -.08, .70)); link(ball((.15, .15, .14), '#ef8a35'), E, (.03, -.12, .71)); link(ball((.14, .14, .13), '#ef8a35'), E, (.12, -.05, .70))
    elif k == 'study':
        room(E, '#cfe3ee', '#c98f5c', rug='#8fb7d9'); window(E, -1.05, 2.1, 1.15, 1.15, False); curtain(E, -1.05, 2.1, 1.15, 1.15, '#f2c84b')
        sh = empty('sh', E, (1.55, 2.2, 0)); link(box((1.5, .5, 2.5), '#b98556', 'wood', .03), sh, (0, .06, 1.25)); [(link(box((1.36, .5, .58), '#8a6242', 'wood', .01), sh, (0, .0, .42 + .68 * i)), books(sh, -.62, -.24, .14 + .68 * i, 11 if i != 1 else 7, 10 + i, .42)) for i in range(3)]; link(ball((.34, .34, .34), '#5b8fd6', 'gloss'), sh, (.45, -.1, 1.02)); link(ring(.42, .03, '#f2c84b', 'gloss'), sh, (.45, -.1, 1.02), (70, 0, 20))
        link(box((.8, .03, 1.0), '#fffaf0', 'gloss', .01), E, (.36, 2.5, 2.55)); link(text('目標/第一志望', .17, '#e23b3b', .66), E, (.36, 2.47, 2.55), (90, 0, 0)); clock(E, .36, 3.5); deskset(E, .55, -.10); chair(E, .55, .55, '#5b8fd6'); st.seat = (.55, .42)
    elif k == 'bedroom':
        room(E, '#56649c' if name == 'bedroom' else '#6a5f8f', '#8a6a5c', rug='#8d86c9'); window(E, -.95, 2.35, 1.25, 1.2, True); curtain(E, -.95, 2.35, 1.25, 1.2, '#c9b6e8')
        b = empty('bed', E, (.55, .95, 0)); link(box((2.5, 1.25, .34), '#b98556', 'wood', .06), b, (0, 0, .24)); link(box((2.4, 1.16, .26), '#fffaf0', 'cloth', .10), b, (0, 0, .46)); link(box((.16, 1.3, 1.0), '#b98556', 'wood', .06), b, (-1.28, 0, .5)); link(box((.52, .86, .22), '#ffffff', 'cloth', .10), b, (-.90, 0, .67), (0, -14, 0)); st.blanket = link(box((1.5, 1.24, .30), '#f2c84b', 'cloth', .13), b, (.46, -.02, .60)); st.bed = (.76, .86, .80)
        link(box((.5, .46, .6), '#b98556', 'wood', .03), E, (-1.35, 1.25, .30)); link(cyl(.16, .12, '#ffffff', 'gloss'), E, (-1.35, 1.25, .66)); link(cyl(.40, .28, '#f7d98a', 'cloth', .26), E, (-1.35, 1.25, .88)); link(ball((.18,) * 3, '#fff0c0', 'glow'), E, (-1.35, 1.25, .80)); frame(E, 1.1, 2.35, .7, .7, '#b98556', star); [link(ball((.05,) * 3, '#fff0c0', 'glow'), E, (-2.6 + .36 * i, 2.45, 3.45 - .13 * math.sin(i * math.pi / 3.5))) for i in range(15)]; st.lamp = (-1.3, .95, 1.1)
    elif k == 'classroom':
        room(E, '#f2ead8', '#c99a66', half='#cfe0c8'); chalk(E, 0, 2.3, 3.4, 1.45, sign or {'lecture': '研究でわかったこと', 'juku': '合格まで あと少し'}.get(name, '')); clock(E, 0, 3.55, d=.5)
        link(box((1.1, .5, .85), '#c98f5c', 'wood', .03), E, (-1.55, 1.7, .42)); [(table(E, x, y, .72, .46, .55, '#d9a066', .05), chair(E, x, y + .40, '#b98556')) for x, y in ((1.55, .9), (-1.45, .55))]; st.seat = (.50, .42); table(E, .50, -.10, 1.0, .56, .62, '#d9a066', .06); chair(E, .50, .50, '#b98556'); link(box((.34, .24, .02), '#ffffff', 'gloss', .01), E, (.48, -.14, .632)); books(E, .78, 0, .62, 2, 6, .28)
    elif k == 'lab':
        room(E, '#dfe9ee', '#b8a48c'); chalk(E, .1, 2.45, 3.0, 1.25, sign or '研究でわかったこと'); table(E, 0, .55, 3.3, .8, .78, '#c98f5c')
        for x, c in ((-1.25, '#8fd3e8'), (-.95, '#f4a6b8'), (1.25, '#bfe08f')): link(cyl(.30, .34, c, 'gloss', .09), E, (x, .5, .96)); link(cyl(.09, .14, '#eef6fa', 'gloss'), E, (x, .5, 1.18)); link(ball((.09,) * 3, c, 'gloss'), E, (x + .05, .5, 1.36))
        books(E, .45, .62, .78, 5, 8, .34); m = empty('mi', E, (-.25, .5, .78)); link(box((.34, .3, .06), '#3d4c74', 'gloss', .03), m, (0, 0, .03)); link(tube([(.06, .1, .05), (.10, .12, .28), (-.02, .05, .44)], .035, '#3d4c74', 'gloss'), m); link(cyl(.10, .32, '#eef1f4', 'gloss'), m, (-.06, -.02, .36), (18, 0, 0)); st.front = .2
    elif k == 'library':
        room(E, '#efe0c4', '#a9744a'); [(link(box((1.6, .5, 3.6), '#a9744a', 'wood', .03), E, (x, 2.25, 1.8)), [(link(box((1.46, .5, .66), '#7a5236', 'wood', .01), E, (x, 2.2, .46 + .78 * i)), books(E, x - .68, 1.97, .14 + .78 * i, 15, int(x * 10) + 40 + i, .5)) for i in range(4)]) for x in (-1.7, 0, 1.7)]; st.seat = (.50, .42); table(E, .5, -.10, 1.5, .7, .62, '#c98f5c'); chair(E, .5, .55); books(E, .95, .05, .62, 3, 7, .3)
    elif k == 'cafeteria':
        room(E, '#f7e3c8' if name != 'famires' else '#7a6a8f', '#d8b48a', half='#f2b88a'); window(E, 0, 2.3, 2.6, 1.1, st.night); [lamp(E, x, 1.1, 3.1, '#e5605a') for x in (-1.1, 1.1)]; st.seat = (.55, .42); table(E, .2, -.10, 2.1, .74, .62, '#fff6e8'); chair(E, .55, .55, '#e5605a'); link(cyl(.36, .12, '#e5605a', 'gloss', .44), E, (.35, -.14, .68)); link(cyl(.38, .02, '#f2c27a', 'gloss'), E, (.35, -.14, .74)); link(cyl(.13, .2, '#9ed3f0', 'gloss', .15), E, (.9, -.08, .72))
    elif k == 'shrine':
        outdoor(E, '#d8cbb0'); [link(cyl(.30, 3.0, '#d8413b', 'wood', .26), E, (x, 2.6, 1.5)) for x in (-1.35, 1.35)]; link(box((3.7, .36, .30), '#d8413b', 'wood', .05), E, (0, 2.6, 3.0)); link(box((4.2, .44, .16), '#3a2c28', 'wood', .04), E, (0, 2.6, 3.22)); link(box((3.0, .26, .22), '#d8413b', 'wood', .04), E, (0, 2.6, 2.45)); hz = empty('hz', E, (0, 6.5, 0)); link(box((3.0, 1.6, 1.5), '#c98f5c', 'wood', .03), hz, (0, 0, .9)); link(cyl(5.2, 1.3, '#5f7d8c', 'felt', 1.4, seg=4), hz, (0, 0, 2.2), (0, 0, 45)); [link(box((.5, .5, .5), '#bdb6aa', 'felt', .06), E, (x, 1.9, .25)) for x in (-1.95, 1.95)]; [tree(E, x, y, k_) for x, y, k_ in ((-3.2, 5, 1.5), (3.3, 5.4, 1.6), (-2.6, 8, 1.7), (2.8, 9, 1.8))]; cloud(E, 2.2, 14, 6.6)
    elif k == 'gate':
        outdoor(E); link(box((3.2, 12, .04), '#dcc9a6', 'felt', .01), E, (0, 2, .01)); [(link(box((.62, .62, 1.9), '#c07a5c', 'felt', .04), E, (x, 2.2, .95)), link(box((.78, .78, .16), '#e9dcc6', 'felt', .04), E, (x, 2.2, 1.95)), link(ball((.3,) * 3, '#fff3c9', 'glow'), E, (x, 2.2, 2.18))) for x in (-1.6, 1.6)]; link(box((.34, .06, .95), '#fffaf0', 'wood', .02), E, (-1.6, 1.86, 1.05)); link(text('/'.join((sign or ('大学' if name == 'campus' else '試験会場'))[:5]), .2, '#3a2c28', .3), E, (-1.6, 1.82, 1.05), (90, 0, 0))
        sc_ = empty('school', E, (0, 9, 0)); link(box((6.4, 1.6, 3.2), '#f5e3c0', 'felt', .05), sc_, (0, 0, 1.6)); link(box((1.5, 1.8, 4.4), '#efd3a4', 'felt', .05), sc_, (0, -.1, 2.2)); link(cyl(2.2, .9, '#c05a4b', 'felt', .1, seg=4), sc_, (0, -.1, 4.8), (0, 0, 45)); [link(box((.62, .1, .62), '#a9dcf7', 'gloss', .03), sc_, (x, -.84, z)) for x in (-2.6, -1.7, 1.7, 2.6) for z in (1.0, 2.2)]; clock(sc_, 0, 3.5, -1.05, 8, 30, .9); [tree(E, x, y, k_, ('#f4b6c6', '#f8c9d5', '#eea3b7') if S.get('sakura') else ('#5fa35d', '#73b56c', '#4f9150')) for x, y, k_ in ((-3.3, 4.5, 1.4), (3.4, 4.8, 1.5), (-3.9, 8, 1.7), (4.0, 8, 1.7))]; cloud(E, -2, 14, 7); cloud(E, 3, 15, 8.2, 1.2)
    elif k == 'station':
        outdoor(E, '#b9b4ac'); link(box((14, 3.4, .5), '#d9d3c8', 'felt', .05), E, (0, .6, -.25)); link(box((14, .3, .02), '#f2c84b', 'felt', .004), E, (0, 1.75, .01)); tr = empty('tr', E, (0, 3.4, 0)); link(box((9, 1.4, 2.5), '#eef1f4', 'gloss', .18), tr, (0, 0, 1.3)); link(box((9.02, 1.42, .28), '#5b8fd6', 'gloss', .03), tr, (0, 0, .82)); [link(box((1.0, .1, .85), '#9fd6f2', 'gloss', .08), tr, (-3.3 + 2.2 * i, -.70, 1.65)) for i in range(4)]; [link(box((.95, .06, 1.9), '#dfe5ea', 'gloss', .04), tr, (-2.2 + 2.2 * i, -.70, 1.2)) for i in range(3)]
        link(box((2.3, .14, .62), '#23262d', 'gloss', .04), E, (0, 1.5, 3.05)); link(text(sign or '7:42 快速', .3, '#ffb43c', 2.0, 'glow'), E, (0, 1.42, 3.05), (90, 0, 0)); [link(cyl(.05, 3, '#6b7480', 'gloss'), E, (x, 1.55, 4.8)) for x in (-.9, .9)]; cloud(E, 2, 14, 6.5)
    elif k == 'night':
        outdoor(E, '#4a5580'); link(box((3.4, 14, .03), '#6b7299', 'felt', .01), E, (0, 2, .01)); r = random.Random(3)
        for i, x in enumerate((-3.6, -2.2, 2.1, 3.5, -.9, .8)): h = r.uniform(2.4, 4.4) if i < 4 else r.uniform(1.8, 2.6); y = 4.6 if i < 4 else 9; link(box((1.25, 1.2, h), ('#56619a', '#665a92', '#4d6a9a', '#5f5486')[i % 4], 'felt', .05), E, (x, y, h / 2)); [link(box((.26, .06, .3), '#ffe08a', 'glow', .02), E, (x + a, y - .62, z)) for a in (-.3, .3) for z in np.arange(.7, h - .3, .62) if r.random() < .7]
        [(link(cyl(.07, 2.5, '#2b2f3a', 'gloss'), E, (x, y, 1.25)), link(ball((.32,) * 3, '#ffe9ad', 'glow'), E, (x, y, 2.6))) for x, y in ((-1.5, 1.9), (1.7, 3.2))]; link(ball((1.1,) * 3, '#fff2b8', 'glow'), E, (1.6, 13, 6.8)); [link(ball((.07,) * 3, '#ffffff', 'glow'), E, (r.uniform(-4, 4), 13, r.uniform(4, 10))) for _ in range(34)]; st.lamp = (-1.4, 1.2, 2.5)
    else:   # street(外・広場・街)
        outdoor(E); link(box((3.6, 12, .03), '#dcc9a6', 'felt', .01), E, (0, 2, .01))
        for i, (x, h, c, rf) in enumerate(((-3.1, 2.2, '#f2b88a', '#a8543f'), (-1.35, 1.8, '#f7dd94', '#5f7d8c'), (1.45, 2.0, '#a9d3c5', '#a8543f'), (3.2, 2.4, '#e9a9b5', '#5f7d8c'))): y = 6.2 if i in (1, 2) else 5; link(box((1.5, 1.3, h), c, 'felt', .05), E, (x, y, h / 2)); link(cyl(2.3, .95, rf, 'felt', .12, seg=4), E, (x, y, h + .42), (0, 0, 45)); [link(box((.36, .08, .4), '#fff3c9', 'gloss', .03), E, (x + a, y - .66, h - .6)) for a in (-.36, .36)]; link(box((.38, .1, .72), '#8a5a3a', 'wood', .03), E, (x, y - .66, .36))
        [tree(E, x, y, k_) for x, y, k_ in ((-2.3, 2.6, .95), (2.4, 2.9, 1.05))]; cloud(E, -2.2, 14, 6.3); cloud(E, 2.6, 15, 7.6, 1.2)
    st.objs = [o for o in E.children_recursive if o.type != 'EMPTY']; st.out = k in ('shrine', 'gate', 'station', 'street', 'night'); return st

# ---------- 場面に置く物(obj)
def obj(o):
    n = o['n']; E = empty('OBJ'); c = o.get('c', '#5b8fd6'); p = str(o.get('p', ''))
    if n == 'bars':   # 棒グラフ: p="はい:58.6,いいえ:41.4"
        it = [x.split(':') for x in p.split(',')]; mx = max(float(v) for _, v in it); w = min(.62, 2.2 / len(it)); E['grow'] = 1; cs = ['#e5605a', '#5b8fd6', '#f2c84b', '#62ad69', '#8d74c0']
        for i, (l, v) in enumerate(it):
            x = (i - (len(it) - 1) / 2) * (w + .12); h = max(.06, 1.15 * float(v) / mx); g = empty('bar', E, (x, 0, .10)); b = link(box((w, .42, h), o.get('cs', cs)[i % 5] if isinstance(o.get('cs', cs), list) else c, 'felt', .05), g, (0, 0, h / 2)); fuzz(b, 1500, .022, .004); link(text(l, .15, '#3a2c28', w + .06), E, (x, -.34, .05), (90, 0, 0)); link(text(v + str(o.get('u', '%')), .19, '#ffffff', w * .9, thick=.006), g, (0, -.23, max(.12, h - .16)), (90, 0, 0))
        link(box((len(it) * (w + .12) + .2, .62, .10), '#d9a066', 'wood', .03), E, (0, 0, .05))
    elif n in ('money_tower', 'money_stack'):
        k = max(2, min(9, int(float(p or 2.2) * 3))) if n == 'money_tower' else 3; [(link(box((.72, .36, .13), '#8fc08a', 'felt', .02), E, (.02 * (i % 3 - 1), 0, .07 + .14 * i), (0, 0, (i * 37 % 9) - 4)), link(box((.14, .37, .134), '#fff6e8', 'felt', .01), E, (.02 * (i % 3 - 1), 0, .07 + .14 * i))) for i in range(k)]
    elif n in ('chalkboard', 'sign', 'departure', 'board_posters', 'digital'):
        link(box((1.5, .08, 1.0), '#b98556', 'wood', .03), E, (0, 0, 1.15)); link(box((1.36, .10, .86), c if n == 'sign' else '#2f6650', 'wall', .01), E, (0, 0, 1.15)); link(text(p.replace('・', '/'), .26, '#ffffff', 1.2), E, (0, -.06, 1.15), (90, 0, 0)); [link(cyl(.06, .7, '#b98556', 'wood'), E, (x, 0, .33)) for x in (-.55, .55)]
    elif n == 'clock': clock(E, 0, .9, 0, 7, 30, 1.2)
    elif n == 'crowd':   # 小さな人がならぶ。p=ぜんぶで何人中の色つき(例 "3/10")
        a, b = (list(map(int, p.split('/'))) + [10])[:2] if p else (10, 10); cols = 5
        for i in range(b): x = (i % cols - 2) * .42; y = (i // cols) * .42; on = i < a; q = link(ball((.24, .22, .34), '#ef8a35' if on else '#c9cdd3', 'cloth'), E, (x, y, .17)); fuzz(q, 500, .016, .003); link(ball((.24, .22, .22), '#f2c9a8' if on else '#dfe1e4', 'skin'), E, (x, y, .42)); link(ball((.26, .24, .17), '#3a2620' if on else '#b5bac1'), E, (x, y + .02, .49))
    elif n in ('resume', 'envelope', 'phone_call'): h = holdable({'resume': 'paper', 'envelope': 'letter', 'phone_call': 'phone'}[n]); h.parent = E; h.location = (0, 0, .9); h.scale = (2.6,) * 3
    elif n == 'books': books(E, -.3, 0, 0, 6, 2, .5)
    elif n == 'pin': link(cyl(.03, .6, '#aab4bf', 'gloss'), E, (0, 0, .3)); link(ball((.4,) * 3, c, 'gloss'), E, (0, 0, .75))
    else: link(box((.5, .5, .5), c, 'felt', .05), E, (0, 0, .25))
    return E

# ---------- 動き(act)→ 姿勢・顔・体の動き
ACT = {'jump': ('up', 'happy', 'jump'), 'cheer': ('up', 'happy', 'jump'), 'slump': ('droop', 'sad', ''), 'turn': ('down', None, 'turn'), 'walk_out': ('down', None, 'out'), 'walk_in': ('down', None, 'in'), 'nod': ('down', 'happy', 'nod'), 'shake': ('down', 'sad', 'no'), 'sleep': ('lie', 'sleep', ''), 'hide': ('cover', 'sad', 'low'), 'think': ('think', None, 'tilt'), 'point': ('point', None, ''), 'cry': ('cover', 'cry', 'shake'), 'panic': ('cheeks', 'sweat', 'shake'),
       'approach': ('down', None, 'near'), 'proud': ('hips', 'happy', ''), 'happy': ('clasp', 'happy', 'sway'), 'run': ('run', None, 'run'), 'sit': ('sit', None, ''), 'fall': ('up', 'surprise', 'fall'), 'bow': ('bow', None, ''), 'clap': ('clap', 'happy', ''), 'angry': ('hips', 'angry', 'huff'), 'tremble': ('clasp', 'sweat', 'shake'), 'wave': ('wave', 'happy', ''), 'look': ('down', None, 'look'), 'lie': ('lie', None, ''), 'write': ('write', None, ''), 'facepalm': ('cover', 'sad', ''),
       'shocked': ('cheeks', 'surprise', 'shock'), 'stretch': ('up', 'happy', 'sway'), 'dance': ('up', 'happy', 'dance'), 'tired': ('droop', 'sleep', 'tilt'), 'peek': ('down', None, 'peek'), 'dash_in': ('run', None, 'in'), 'spin': ('up', 'happy', 'spin'), 'pray': ('pray', 'sleep', ''), 'giggle': ('mouth', 'happy', 'shake')}
MOOD = {'happy': 'happy', 'proud': 'happy', 'sad': 'sad', 'down': 'sad', 'sleepy': 'sleep', 'panic': 'sweat', 'angry': 'angry', 'surprise': 'surprise', 'cry': 'cry', 'normal': 'normal'}
FACE = {'normal': ('N', 'smile', 0), 'happy': ('H', 'smile', 0), 'sad': ('N', 'sad', 1), 'cry': ('S', 'sad', 1), 'sweat': ('N', 'sad', 1), 'surprise': ('W', 'open', 0), 'angry': ('N', 'sad', -1), 'sleep': ('S', 'flat', 0)}
AL = .335
def aim(P, i, v, k=None): a = P.arm[i][0]; a.rotation_mode = 'QUATERNION'; a.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(Vector(v)); a.scale = (1, 1, 1 if k is None else k)
def reach(P, i, w): bpy.context.view_layer.update(); a = P.arm[i][0]; v = P.B.matrix_world.inverted() @ Vector(w) - a.location; aim(P, i, v, max(.75, min(1.7, v.length / AL)))
def vis(o, on): o.hide_render = not on

PEOPLE = {k: person(k, d) for k, d in (S.get('cast') or {}).items()}
SHOTS = [g.get('shot') or {} for g in SEGS]
last = SHOTS[0]   # 最後(loop)は1カット目の絵に戻る
for i, g in enumerate(SEGS):
    if g['kind'] == 'loop': SHOTS[i] = {k: v for k, v in last.items() if k in ('set', 'cast', 'pos', 'act', 'mood', 'item', 'sign', 'obj')} | {'cam': 'two', 'loop': True}
SETS = {}
def setkey(s): return (s.get('set') or 'living', s.get('sign') or (' ' if any(s.get(k) for k in ('big', 'card', 'term', 'sum', 'chat')) else ''))   # 大きな文字を出すカットは、黒板の字を消して重ならないようにする
for s in SHOTS:
    if setkey(s) not in SETS: SETS[setkey(s)] = build_set(*setkey(s))
HOLD = {}
def hold_of(s, k):
    h = s.get('item') or {}; 
    if k in h: return h[k]
    act = (s.get('act') or {}).get(k); look = PEOPLE[k].look
    if act == 'write': return 'pen'
    if look == 'mom' and s.get('set') == 'kitchen' and act in (None, 'nod', 'look', 'point', 'wave'): return 'ladle'
    return None
for s in SHOTS:
    for k in PEOPLE:
        n = hold_of(s, k)
        if n and (k, n) not in HOLD: HOLD[k, n] = holdable(n)
OBJS = []
for s in SHOTS:
    L = []
    for o in s.get('obj') or []: E = obj(o); E.location = (o.get('x', 0), o.get('z', 0) if abs(o.get('z', 0)) < 2.2 else 0, 0); E.scale = (o.get('s', 1),) * 3; L.append(E)
    OBJS.append(L)
PUFF = [link(ball((.16,) * 3, '#ffffff', 'felt')) for _ in range(6)]   # 急に出てきた時のけむり
CONF = [link(box((.06, .012, .09), ('#e5605a', '#f2c84b', '#5b8fd6', '#62ad69')[i % 4], 'gloss', .003)) for i in range(70)]; _r = random.Random(9); CP = [(_r.uniform(-2, 2), _r.uniform(-.9, 1.2), _r.uniform(0, 4), _r.uniform(.6, 1.1), _r.uniform(0, 6)) for _ in CONF]
RAIN = [link(tube([(0, 0, 0), (-.03, 0, -.22)], .007, '#cfe2f5', 'gloss')) for _ in range(0)]

def owl():
    E = empty('OWL'); b = link(ball((.52, .44, .62), '#a9744a', 'felt'), E, (0, 0, .33)); fuzz(b, 7000, .03, .005); q = link(ball((.36, .16, .42), '#f7e6cb', 'felt'), E, (0, -.16, .28)); fuzz(q, 2000, .02, .004)
    H = E2 = empty('owlh', E, (0, 0, .62)); h = link(ball((.56, .46, .44), '#a9744a', 'felt'), H, (0, 0, .10)); fuzz(h, 6000, .03, .005)
    for s in (1, -1):
        t = link(cyl(.15, .20, '#8a5a3a', 'felt', .01), H, (.19 * s, 0, .32), (0, 24 * s, 0)); fuzz(t, 500, .03); link(ball((.25, .08, .25), '#f7e6cb', 'felt'), H, (.115 * s, -.19, .10)); e = empty('oe', H, (.115 * s, -.235, .10)); link(ball((.11, .04, .12), '#2a1d1a', 'gloss'), e); link(ball((.035, .02, .035), '#ffffff', 'glow'), e, (-.02, -.02, .03)); link(ring(.24, .022, '#f2c84b', 'gloss'), H, (.118 * s, -.245, .10), (90, 0, 0))
        w = empty('ow', E, (.25 * s, -.02, .46)); q = link(ball((.13, .28, .40), '#8a5a3a', 'felt'), w, (.02 * s, 0, -.16)); fuzz(q, 1500, .03, .005); link(ball((.13, .16, .06), '#ef8a35', 'gloss'), E, (.11 * s, -.14, .03))
    link(cyl(.07, .10, '#ef8a35', 'gloss', .01), H, (0, -.25, .03), (100, 0, 0)); link(tube([(-.03, -.245, .11), (0, -.25, .12), (.03, -.245, .11)], .010, '#f2c84b', 'gloss'), H)
    c = empty('cap', H, (0, 0, .33)); link(cyl(.30, .09, '#2b3658', 'cloth'), c, (0, 0, 0)); link(box((.50, .50, .035), '#2b3658', 'cloth', .01), c, (0, 0, .06), (0, 0, 45)); link(tube([(0, 0, .08), (.20, -.10, .07), (.24, -.14, -.08)], .010, '#f2c84b', 'cloth'), c); link(ball((.05, .05, .08), '#f2c84b', 'cloth'), c, (.24, -.14, -.10))
    return E
OWL = owl(); OWLP = [o for o in OWL.children_recursive if o.type != 'EMPTY']
def owl_on(i): s = SHOTS[i]; return not PLACE[i] and not SETS[setkey(s)].out and not SETS[setkey(s)].night and s.get('owl') is not False
def owl_pos(i): st = SETS[setkey(SHOTS[i])]; o = bool(OBJS[i]); return ((-.95 if o else 0, .18 if st.name == 'lab' and not o else -.35, .78 if st.name == 'lab' and not o else 0), 1.15 if st.name == 'lab' and not o else 1.35)
def act_owl(i, t):
    on = owl_on(i); [vis(o, on) for o in OWLP]
    if not on: return
    (x, y, z), k = owl_pos(i); u = t - SEGS[i]['start']; q = back(u / .35); OWL.location = (x, y, z + .03 * abs(math.sin(u * 5))); OWL.scale = (k, k, k * max(.1, q)); OWL.rotation_euler = (0, .05 * math.sin(u * 3), rad(12) * math.sin(u * 1.4) + (rad(22) if OBJS[i] else 0))
    for c in OWL.children:
        if c.name.startswith('owlh'): c.rotation_euler = (.04 * math.sin(u * 7), .14 * math.sin(u * 2.2), 0); [setattr(e, 'scale', (1, 1, .12 if int(t * FPS) % 31 == 0 else 1)) for e in c.children if e.name.startswith('oe')]
        if c.name.startswith('ow.') or c.name == 'ow': s = 1 if c.location.x > 0 else -1; c.rotation_euler = (0, -s * (1.5 + .25 * math.sin(u * 8)) if s < 0 else -.12, 0)

def cast_of(s): return [k for k in (s.get('cast') if s.get('cast') is not None else list(PEOPLE)[:2]) if k in PEOPLE]
def place(s):
    """だれがどこに、どの姿勢でいるか: {人: (x, y, z, 座る高さ, 向き, 姿勢, 顔, 動き)}"""
    st = SETS[setkey(s)]; C = cast_of(s); cam = str(s.get('cam', 'two')).split(':')[0]; who = s.get('who') or (s.get('say') or {}).get('who')
    if cam == 'close' and who in C: C = [who]
    out = {}
    X = {1: [0], 2: [-.56, .56], 3: [-.9, 0, .9]}[max(1, min(3, len(C)))]
    for i, k in enumerate(C):
        a = (s.get('act') or {}).get(k); pose, face, mv = ACT.get(a, ('down', None, '')); face = MOOD.get((s.get('mood') or {}).get(k)) or face or 'normal'; x, y, z = X[i], 0, 0; yaw = 0 if len(C) == 1 else (26 if x < 0 else -26); sit = 0; ps = (s.get('pos') or {}).get(k)
        kid = PEOPLE[k].look != 'mom'
        if st.bed and (pose in ('lie',) or (kid and a in ('tired', 'sit', None))): x, y, z = st.bed; pose = 'lie'; yaw = 0
        elif st.seat and kid and not ps and pose in ('sit', 'write', 'lie', 'droop', 'down', 'think', 'point', 'clasp', 'cover', 'cheeks', 'pray', 'mouth', 'up') and mv not in ('in', 'out', 'run', 'spin', 'fall'): x, y = st.seat; sit = 1; z = .16; yaw = -10 if len(C) > 1 else 0; pose = 'desk' if pose in ('sit', 'down') else 'sleepdesk' if pose == 'lie' else pose
        elif pose == 'lie': pose = 'sit'
        elif pose == 'sit': sit = 2; z = -.13
        elif pose == 'write' and not st.seat: pose = 'note'
        if not kid and st.seat: x = -.66; y = .1
        if st.bed and not kid and len(C) > 1: x, y, yaw = (1.38, -.15, -28) if any((s.get('act') or {}).get(q) in ('lie', 'sleep', 'tired', 'sit', None) for q in C if PEOPLE[q].look != 'mom') else (-.62, -.30, 30)   # だれか寝ている時は、顔がかくれないよう足もと側に立つ
        if getattr(st, 'front', None) is not None and len(C): y = -.35
        if ps: x, y = ps[0] * .32, ps[1] * .3 if len(ps) > 1 else 0; yaw = 0 if abs(x) < .2 else (20 if x < 0 else -20)
        out[k] = [x, y, z, sit, yaw, pose, face, mv]
    return out
PLACE = [place(s) for s in SHOTS]

def act_person(P, s, g, pl, t, j):
    x, y, z, sit, yaw, pose, face, mv = pl; u = t - g['start']; k = P.k; ph = {'a': 0, 'b': 1.7, 'c': 3.1}.get(P.key, 0); R, H, B = P.R, P.H, P.B
    say = [q for q in g.get('says', []) if q['who'] == P.key and q['at'] - .05 <= u <= q['at'] + q['dur'] + .05]; talk = bool(say); e = abs(math.sin(t * 13 + ph)) * .75 + .25 * abs(math.sin(t * 7.3)) if talk else 0
    br = math.sin(t * 2.4 + ph); hx, hy, hz = .02 * br, .035 * math.sin(t * 1.5 + ph), .03 * math.sin(t * 1.1 + ph); rx = ry = rz = 0; sq = 1 + .008 * br; yw = rad(yaw)
    if talk: hx += .05 * math.sin(t * 9); z += .008 * abs(math.sin(t * 9))
    if mv == 'jump': q = abs(math.sin(u * math.pi / .42)); z += .14 * q * (0 if sit else 1); sq *= .95 + .06 * q
    elif mv == 'nod': hx += .22 * max(0, math.sin(u * 7)) * (u < 1.8)
    elif mv == 'no': hz += .38 * math.sin(u * 9) * (u < 1.6)
    elif mv == 'shake': x += .008 * j
    elif mv == 'sway': ry += .06 * math.sin(u * 4)
    elif mv == 'dance': ry += .13 * math.sin(u * 7); z += .05 * abs(math.sin(u * 7))
    elif mv == 'huff': z += .025 * abs(math.sin(u * 8)); hx += .06
    elif mv == 'look': hz += .50 * math.sin(u * 3.2)
    elif mv == 'tilt': hy += .16
    elif mv == 'turn': yw += math.pi * .8 * ss(u / .5)
    elif mv == 'spin': yw += math.tau * ss(u / .8)
    elif mv == 'in': x += (-2.2 if x <= 0 else 2.2) * (1 - ss(u / .6)); z += .05 * abs(math.sin(u * 14)) * (u < .6)
    elif mv == 'out': x += (-2.4 if x <= 0 else 2.4) * ss((u - .3) / 1.1); yw = rad(-70 if x <= 0 else 70); z += .04 * abs(math.sin(u * 12))
    elif mv == 'run': z += .06 * abs(math.sin(u * 14)); rx += .14
    elif mv == 'fall': q = ss(u / .3); rx -= 1.2 * q; z += .2 * q
    elif mv == 'shock': z += .12 * math.sin(min(1, u / .25) * math.pi); x += .007 * j * (u < .9)
    elif mv == 'near': y -= .25 * ss(u / .6)
    elif mv == 'peek': ry += .22 * (1 if x < 0 else -1); z -= .03
    elif mv == 'low': z -= .16
    if pose == 'bow': rx += .42; hx += .25
    if pose == 'droop': hx += .34; rx += .10; z -= .01
    lie = pose == 'lie'
    R.scale = (k * (2 - sq), k * (2 - sq), k * sq); R.rotation_mode = 'XYZ'
    if lie: Z_ = Vector((-1, 0, .16)).normalized(); Y_ = Vector((0, .80, -.60)); Y_ = (Y_ - Z_ * Y_.dot(Z_)).normalized(); X_ = Y_.cross(Z_); R.rotation_euler = Matrix((X_, Y_, Z_)).transposed().to_euler(); R.location = (x, y, z); hx = .22
    else: R.location = (x, y, z); R.rotation_euler = (rx, ry, yw + rz)
    if talk and not lie and pose != 'think': hz -= 0
    if pose in ('write', 'desk') and sit == 1: hx += .20 if pose == 'write' or hold_of(s, P.key) else .04
    if pose == 'sleepdesk': hx += .62; rx += .28; hy += .2
    H.rotation_euler = (hx, hy, hz)
    for i, sd in enumerate((1, -1)): g_ = P.legs[i]; g_.rotation_euler = (rad(-78) if sit or lie and False else (.55 * math.sin(u * 14) * sd if mv in ('run', 'in', 'out') and u < 1.2 else 0), 0, 0); g_.location.z = .26
    bpy.context.view_layer.update(); hw = lambda *v: P.H.matrix_world @ Vector((v[0], v[1], v[2] + P.z)); bw = lambda *v: B.matrix_world @ Vector(v)
    for i in (0, 1): aim(P, i, ((.42 if i == 0 else -.42), -.12, -.9 + .04 * br))
    side = 0 if yaw > 0 or x < -.1 else 1; sd = 1 if side == 0 else -1
    if pose == 'up': [aim(P, i, (.5 * q, -.22, .85 + .1 * math.sin(u * 9)), 1.1) for i, q in ((0, 1), (1, -1))]
    elif pose == 'wave': aim(P, side, ((.55 + .32 * math.sin(u * 9)) * sd, -.25, .9), 1.1)
    elif pose == 'point': aim(P, side, (.85 * sd, -.55, .30 + .05 * math.sin(u * 8)), 1.15); aim(P, 1 - side, (-.55 * sd, .05, -.55))
    elif pose in ('cover',): [reach(P, i, hw(.13 * q, -.40, .0)) for i, q in ((0, 1), (1, -1))]
    elif pose == 'cheeks': [reach(P, i, hw(.34 * q, -.26, -.14)) for i, q in ((0, 1), (1, -1))]
    elif pose == 'mouth': reach(P, side, hw(.05 * sd, -.42, -.19))
    elif pose == 'think': reach(P, side, hw(.13 * sd, -.34, -.27)); reach(P, 1 - side, bw(.10 * sd, -.30, .50))
    elif pose == 'hips': [aim(P, i, (.75 * q, -.05, -.45), .95) for i, q in ((0, 1), (1, -1))]
    elif pose in ('clasp', 'note'): [reach(P, i, bw(.07 * q, -.33, .52)) for i, q in ((0, 1), (1, -1))]
    elif pose == 'pray': [reach(P, i, bw(.045 * q, -.36, .66)) for i, q in ((0, 1), (1, -1))]
    elif pose == 'clap': q_ = .05 + .11 * abs(math.sin(u * 11)); [reach(P, i, bw(q_ * q, -.36, .60)) for i, q in ((0, 1), (1, -1))]
    elif pose == 'run': aim(P, 0, (.3, -.6 * math.sin(u * 14), -.5)); aim(P, 1, (-.3, .6 * math.sin(u * 14), -.5))
    elif pose == 'bow': [aim(P, i, (.1 * q, -.25, -.9)) for i, q in ((0, 1), (1, -1))]
    elif pose in ('write', 'desk', 'sleepdesk') and sit == 1:
        b0 = R.location; zz = .70; reach(P, 1, (b0.x - .20, b0.y - .46, zz)); reach(P, 0, (b0.x + .20 + (.02 * math.sin(u * 12) if pose == 'write' else 0), b0.y - .44, zz + (.012 * math.sin(u * 17) if pose == 'write' else 0)))
    hd = hold_of(s, P.key)
    if lie:
        if hd or True: [reach(P, i, R.matrix_world @ Vector((.09 * q, -.50, .84))) for i, q in ((0, 1), (1, -1))]
    for (kk, n), E in HOLD.items():
        if kk != P.key: continue
        on = n == hd
        for o in E.children_recursive: vis(o, on)
        if not on: continue
        E.rotation_mode = 'XYZ'; E.scale = (k,) * 3
        if lie: E.location = R.matrix_world @ Vector((0, -.56, .92)); E.rotation_euler = (R.matrix_world.to_3x3().normalized() @ Matrix.Rotation(math.pi - .35, 3, 'Z')).to_euler(); continue
        if n == 'pen' and sit == 1: E.location = R.location + Vector((.215 + .02 * math.sin(u * 12), -.50, .60)); E.rotation_euler = (rad(-25), rad(28), 0); continue
        if n in ('phone', 'book', 'paper', 'test', 'bento', 'letter', 'omamori', 'timer', 'cup') and pose not in ('wave', 'point', 'think'):
            f = B.matrix_world @ Vector((0, -.43, .60 if sit != 1 else .62)); tilt = {'phone': 28, 'book': 35, 'bento': 0, 'cup': 0}.get(n, 12); show = n in ('paper', 'test', 'letter', 'omamori', 'timer'); E.location = f
            # 見せる物は表をカメラへ、読む物(スマホ・本)は自分へ向けて、少し横から見せる
            E.rotation_euler = (rad(tilt if show else 0), 0, yw) if show or n in ('bento', 'cup') else (rad(-tilt), 0, yw + rad(180 - 38 * (1 if yaw >= 0 else -1)))
            hx_ = {'phone': .07, 'omamori': .07, 'cup': .09, 'timer': .12}.get(n, .17); [reach(P, i, E.matrix_basis @ Vector((hx_ * q * (1 if show or n in ('bento', 'cup') else -1), .02, -.05))) for i, q in ((0, 1), (1, -1))]
        else:
            bpy.context.view_layer.update(); i = side if pose in ('wave', 'point') else 1 - side if pose == 'think' else side; q = P.arm[i][1].matrix_world.translation; E.location = q + Vector((0, -.05, .10 if n == 'ladle' else .05)); E.rotation_euler = (rad(160 if n == 'ladle' else -10), rad(12 * sd), yw)
    # 顔
    if talk and face == 'sleep' and pose != 'lie': face = 'normal'
    eye, m, bw_ = FACE[face]; bl = eye == 'N' and int(t * FPS + ph * 20) % 34 == 0
    for i, sd_ in enumerate((1, -1)):
        P.eyes[i].scale = (1, 1, 1) if eye == 'N' and not bl else (1.15, 1, .13); [vis(o, eye in 'NS') for o in P.eyes[i].children]; vis(P.hap[i], eye == 'H'); [vis(o, eye == 'W') for o in P.wide[i].children_recursive]
        b = P.brow[i]; b.rotation_euler = (0, rad(20 * bw_ * sd_), 0); b.location.z = .105 + (-.02 if bw_ < 0 else .01 if bw_ > 0 else 0) + (.035 if eye == 'W' else 0)
    op = (.85 if m == 'open' else 0) if not talk else .30 + .85 * e
    [vis(o, op > .12) for o in P.mo.children]; P.mo.scale = (.75 + .3 * op, 1, max(.2, op)); [vis(o, op <= .12 and n_ == m) for n_, o in P.m.items()]
    vis(P.tear, face == 'cry'); q = u / 1.1 % 1; P.tear.location.z = -.08 - .14 * q * q; vis(P.sweat, face == 'sweat'); P.sweat.location.z = .18 - .07 * (u / 1.5 % 1)
    bpy.context.view_layer.update()

# ---------- カメラ
CAM = D['CAM_main']; CAM.data.lens = 50; F = 1920 * 50 / 36; CAM.rotation_mode = 'XYZ'
RECT = {'wide': (90, 990, 700, 1330), 'far': (190, 890, 820, 1330), 'two': (60, 1020, 660, 1390), 'med': (150, 930, 650, 1330), 'close': (215, 865, 640, 1330), 'obj': (150, 930, 620, 1310), 'top': (150, 930, 700, 1330)}
ANG = {'wide': (0, -7), 'far': (0, -5), 'two': (7, -6), 'med': (-9, -4), 'close': (10, -3), 'low': (-8, 9), 'high': (0, -27), 'top': (0, -48), 'side': (27, -7), 'side2': (-27, -7), 'orbit': (0, -7), 'dutch': (6, -3), 'obj': (-10, -7), 'up': (0, 8), 'sky': (0, 8)}
def pts(i):
    s = SHOTS[i]; cam = str(s.get('cam', 'two')).split(':')[0]; P = []; low = {'close': .60, 'med': .36}.get(cam, .02); only_obj = cam == 'obj' and OBJS[i]
    if not only_obj:
        for k, (x, y, z, sit, yaw, pose, *_) in PLACE[i].items():
            q = PEOPLE[k].k; h = (1.55 if PEOPLE[k].look == 'mom' else 1.44) * q + z; w = .43 * q
            if pose == 'lie': P += [Vector((x + a, y + b, z + c)) for a in (-1.45, .55) for b in (0,) for c in (-.3, .45)]
            else: P += [Vector((x + a, y + b, c)) for a in (-w, w) for b in (-.3, .2) for c in (max(z, 0) + low * q, h)]
            if pose in ('up', 'wave') and cam not in ('close',): P.append(Vector((x, y, h + .12)))
    for E in OBJS[i]:
        bpy.context.view_layer.update(); P += [o.matrix_world @ Vector(c) for o in E.children_recursive if o.type != 'EMPTY' for c in o.bound_box]
    if owl_on(i) and not OBJS[i]: (x, y, z), k = owl_pos(i); P += [Vector((x + a, y, z + b)) for a in (-.62, .62) for b in (-.05, 1.12 * k)]
    if not P: P = [Vector((a, b, c)) for a in (-1.15, 1.15) for b in (0,) for c in (.3, 1.9)]
    return P
def fit(i, yaw, pitch):
    """人と物が、文字の場所をあけた枠にちょうど収まる距離とずらしを求める(画面の外にはみ出さない)"""
    s = SHOTS[i]; cam = str(s.get('cam', 'two')).split(':')[0]; r = RECT.get(cam, RECT['two']); P = pts(i); cards = s.get('card') or s.get('sum') or s.get('term') or s.get('chat'); 
    if cards: r = (120, 960, 1020, 1400) if PLACE[i] else (90, 990, 900, 1400)
    elif s.get('big') and s.get('say'): r = (r[0], r[2 - 1], max(r[2], 740), r[3])
    c = sum(P, Vector()) / len(P); E = Euler((math.pi / 2 + rad(pitch), 0, rad(yaw))); Q = E.to_matrix(); inv = Q.transposed(); L = [inv @ (p - c) for p in P]
    def bb(d): X = [F * p.x / (d - p.z) for p in L]; Y = [F * p.y / (d - p.z) for p in L]; return min(X), max(X), min(Y), max(Y)
    a, b = 1.2, 30
    for _ in range(36): d = (a + b) / 2; x0, x1, y0, y1 = bb(d); a, b = (a, d) if x1 - x0 <= r[1] - r[0] and y1 - y0 <= r[3] - r[2] else (d, b)
    d = max(b, 3.0); x0, x1, y0, y1 = bb(d); sx = (540 + (x0 + x1) / 2 - (r[0] + r[1]) / 2) / 1920; sy = ((r[3] - 960) + y0) / 1920   # 足もとを枠の下にそろえる
    return c + Q @ Vector((0, 0, d)), E, sx, sy, d, Q
VIEW = {}
def view(i, t):
    s, g = SHOTS[i], SEGS[i]; cam = str(s.get('cam', 'two')).split(':')[0]; u = (t - g['start']) / max(.5, g['dur']); yaw, pit = ANG.get(cam, ANG['two'])
    if cam in ('two', 'med', 'close') and i % 2: yaw = -yaw
    if cam == 'orbit': yaw = -22 + 44 * ss(u)
    key = (i, round(yaw, 2))
    if key not in VIEW: VIEW[key] = fit(i, yaw, pit)
    loc, E, sx, sy, d, Q = VIEW[key]; z = 1 + .05 * (1 - ss((t - g['start']) / .28)) - .035 * u   # カットの頭でスッと寄り、その後もゆっくり寄る
    CAM.location = loc + Q @ Vector((.05 * (u - .5) * (1 if i % 2 else -1), 0, d * (z - 1))); e = E.copy(); CAM.rotation_euler = e
    if cam == 'dutch': CAM.rotation_euler.rotate_axis('Z', rad(5))
    CAM.data.shift_x = sx; CAM.data.shift_y = sy; CAM.data.dof.use_dof = True; CAM.data.dof.focus_distance = d - .2; CAM.data.dof.aperture_fstop = 1.1 if not SETS[setkey(s)].out else 1.6
def px(v): p = CAM.matrix_world.inverted() @ Vector(v); return [540 + F * p.x / -p.z - CAM.data.shift_x * 1920, 960 - F * p.y / -p.z + CAM.data.shift_y * 1920]

KEY, FILL, RIM, LMP = D['LGT_key'], D['LGT_fill'], D['LGT_rim'], D['LGT_lamp']; KEY.data.angle = .18; FILL.data.shadow_soft_size = 1.2; LMP.data.shadow_soft_size = .35
def light(st, s):
    ng = (s.get('big') or {}).get('v') == 'NG'
    def world(top, hor, amb, amt):
        for n in sc.world.node_tree.nodes:
            if n.type == 'VALTORGB':
                for e, h in zip(n.color_ramp.elements, (hor, top)): e.color = lin(h) + [1]
            if n.type == 'BACKGROUND' and n.name == 'Background': n.inputs['Color'].default_value = lin(amb) + [1]; n.inputs['Strength'].default_value = amt
    LMP.data.energy = 0; FILL.location = (3, -4, 2.2)
    if st.night:
        world('#1b2550', '#3a4a86', '#8f9be0', .55); KEY.data.energy = 1.5; KEY.data.color = (1, .90, .80); FILL.location = (-.6, -4, 2.3); FILL.data.energy = 170; FILL.data.color = (1, .86, .74); RIM.data.energy = .7; LMP.data.energy = 90; LMP.data.color = (1, .74, .42); LMP.location = getattr(st, 'lamp', (-1.2, .6, 2.2))
    elif st.out: world('#6fbdec', '#d9f0fb', '#e6f4ff', .75); KEY.data.energy = 3.0; KEY.data.color = (1, .94, .84); FILL.data.energy = 45; RIM.data.energy = 1.2
    else: FILL.data.color = (.95, .95, 1); world('#fbeedd', '#fbeedd', '#fff0dc', .62); KEY.data.energy = 2.5; KEY.data.color = (1, .90, .76); FILL.data.energy = 55; RIM.data.energy = .9
    if ng and not st.night: KEY.data.energy *= .62; KEY.data.color = (.80, .86, 1); FILL.data.energy *= .8   # NG の場面は少し冷たく暗い光、OK は明るい光に
    KEY.location = (-3, -4, 5)
def setframe(n):
    t = n / FPS; t = max(0, t - COVER); i = max(q for q in range(len(SEGS)) if t >= SEGS[q]['start'] - 1e-6); s, g = SHOTS[i], SEGS[i]; j = (-1) ** n; st = SETS[setkey(s)]; u = t - g['start']
    if n / FPS < COVER: t += .5   # 表紙のコマは、動きの途中のいちばん良い形で
    for q in SETS.values():
        for o in q.objs: vis(o, q is st)
    light(st, s)
    for k, P in PEOPLE.items():
        on = k in PLACE[i]
        for o in P.all: vis(o, on)
        for (kk, _), E in HOLD.items():
            if kk == k and not on: [vis(o, False) for o in E.children_recursive]
        if on: act_person(P, s, g, PLACE[i][k], t, j)
    act_owl(i, t)
    for q, L in enumerate(OBJS):
        for E in L:
            for o in E.children_recursive: vis(o, q == i)
            if q == i: k = s['obj'][L.index(E)].get('s', 1) * max(.02, back(u / .35)); E.scale = (k,) * 3; [setattr(c, 'scale', (1, 1, max(.02, ss((u - .15 - .12 * m) / .5)))) for m, c in enumerate(c for c in E.children if c.name.startswith('bar'))]
    if st.bed: lieing = any(v[5] == 'lie' for v in PLACE[i].values()); st.blanket.scale = (1, 1, 2.5 if lieing else 1)
    for o in PUFF: vis(o, False)
    party = s.get('fx') == 'confetti' or bool(s.get('sum'))
    for o, (x, y, z, v, a) in zip(CONF, CP): vis(o, party); o.location = (x + .1 * math.sin(t * 3 + a), y, (z - v * u) % 4); o.rotation_euler = (t * 4 + a, t * 3 + a, a)
    view(i, t); bpy.context.view_layer.update(); return i
if sel == 'layout':
    out = []
    for i, g in enumerate(SEGS):
        n = int((g['start'] + g['dur'] * .6 + COVER) * FPS); setframe(n); R = {}
        for k in PLACE[i]:
            P = PEOPLE[k]; q = [px(P.H.matrix_world @ Vector((a * .42, b, P.z + c))) for a in (-1, 1) for b in (-.35, .3) for c in (-.36, .44 if P.look != 'mom' else .60)]; R[k] = [round(min(a for a, _ in q)), round(min(b for _, b in q)), round(max(a for a, _ in q)), round(max(b for _, b in q))]
        out.append(R)
    json.dump(out, open(W + '/layout.json', 'w')); sys.exit()
r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 3; c.diffuse_bounces = 2; c.glossy_bounces = 1; c.transparent_max_bounces = 4; c.seed = 3
r.resolution_percentage = pct; r.use_persistent_data = False; r.image_settings.media_type = 'IMAGE'; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 96; os.makedirs(W + '/f', exist_ok=True)
for n in map(int, sel.split(',')): t0 = time.time(); setframe(n); r.filepath = f'{W}/f/{n:04d}.jpg'; bpy.ops.render.render(write_still=True); print('F', n, round(time.time() - t0, 1), flush=True)
