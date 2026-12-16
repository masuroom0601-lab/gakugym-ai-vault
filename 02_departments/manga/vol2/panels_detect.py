import cv2, numpy as np
def detect(path, minarea=40000):
    g = cv2.imread(path, 0); g = cv2.resize(g, (1024, 1536))
    nonwhite = (g < 240).astype(np.uint8)
    # 枠線は黒。白い余白(ガター)で分かれたかたまりをコマとする。ガターが細くても分かれるよう、少しだけ収縮
    nonwhite = cv2.morphologyEx(nonwhite, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(nonwhite, 8)
    out = [(int(st[i,0]), int(st[i,1]), int(st[i,0]+st[i,2]), int(st[i,1]+st[i,3])) for i in range(1, n) if st[i,4] > 0 and st[i,2]*st[i,3] > minarea]
    return out
def order(rects):
    # 段(上から)ごとに、右から左へ
    rs = sorted(rects, key=lambda r: r[1]); rows = []
    for r in rs:
        for row in rows:
            if abs(r[1] - row[0][1]) < 120 or (r[1] < row[0][3] - 60 and r[3] > row[0][1] + 60 and abs(r[1]-row[0][1]) < 400): row.append(r); break
        else: rows.append([r])
    return [sorted(row, key=lambda r: -r[2]) for row in rows]
if __name__ == '__main__':
    import sys, ep08_name as N
    for pg in [1] + list(range(5, 23)):
        rs = detect(f'ep08/raw/p{pg:02d}_raw.png'); rows = order(rs)
        nn = sum(len(r[1]) for r in N.PAGES[pg]); print(pg, 'name', nn, 'found', len(rs), [len(r) for r in rows])
