"""The bobsleigh mountain at night: a slice of mountain with an ice run in three straights, a start house, pines, a frozen waterfall and the moon.
The ice follows the floor exactly: between the middles of two tiles the height changes evenly, just as the hotel moves the sled."""
from kit import *
from parts import *
from mathutils import noise as nz
import json

HEIGHT = 7.3
ROWS = json.load(open('world.json', encoding='utf8'))['rows']
L = .8165
N = lambda x, y, z=0: nz.noise(Vector((x, y, z)))


def level(row, x):
    x = max(0, min(15, x)); a = int(x); b = min(15, a + 1)
    return (int(ROWS[row][a]) * (1 - x + a) + int(ROWS[row][b]) * (x - a)) * L


def hz(x, y):
    """Height of the mountain at any point; the drops lie between the straights."""
    def step(at):
        c = at + .15 * N(x * 1.7, at) + .04 * N(x * 5, at); t = max(0, min(1, (y - c) / .34 + .5)); return t * t * (3 - 2 * t)
    a, b = step(4.5), step(9.5)
    return level(2, x) * (1 - a) + (level(7, x) * (1 - b) + level(12, x) * b) * a


def rounded(P, R_):
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = Vector(P[i - 1]), Vector(P[i]), Vector(P[i + 1]); r = R_[i - 1]; u, v = (a - b).normalized(), (c - b).normalized(); o = b + (u + v) * r
        p, q = b + u * r, b + v * r; s = math.atan2(p.y - o.y, p.x - o.x); e = math.atan2(q.y - o.y, q.x - o.x); d = (e - s + pi) % (2 * pi) - pi
        out += [(o.x + r * math.cos(s + d * k / 12), o.y + r * math.sin(s + d * k / 12)) for k in range(13)]
    return out + [P[-1]]


def fine(P, step=.12):
    out = []
    for a, b in zip(P, P[1:]):
        n = max(1, int(math.dist(a, b) / step)); out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out + [P[-1]]


def inside(x, y, P):
    c = False
    for (ax, ay), (bx_, by) in zip(P, P[1:] + P[:1]):
        if (ay > y) != (by > y) and x < (bx_ - ax) * (y - ay) / (by - ay) + ax: c = not c
    return c


EDGE_A = rounded([(-.5, .5), (15.5, .5), (15.5, 8.5), (2.5, 8.5), (2.5, 10.5), (15.5, 10.5)], [.8, .8, .4, .4])
EDGE_B = rounded([(-.5, 3.5), (12.5, 3.5), (12.5, 5.5), (-.5, 5.5), (-.5, 13.5), (15.5, 13.5)], [.4, .4, .8, .8])


def lay(cells, m, up, step=.125, thick=0):
    """A skin on the run, made of small cells: used for the ice itself and for everything painted on it."""
    V, F, at = [], [], {}
    def p(i, j):
        if (i, j) not in at: x, y = i * step - .5, j * step - .5; at[i, j] = len(V); V.append((x, -y, hz(x, y) + up))
        return at[i, j]
    for i, j in cells: F.append((p(i, j), p(i, j + 1), p(i + 1, j + 1), p(i + 1, j)))
    return add(mesh(V, F), m)


def pine(x, y, h, q, z=None):
    z = hz(x, y) - .03 if z is None else z; g = mat('pine%d' % (q % 3), ('#0f6b57', '#17805a', '#0c5a5c')[q % 3], .7); s = mat('capsnow', '#eaf3ff', .7); b = mat('trunk', '#4b2d25', .8)
    disc(.05 * h ** .5, h * .25, x, -y, z, b, .005, 24); r = .27 * h ** .75; n = 4
    for k in range(n):
        u = k / n; a = z + h * (.14 + .62 * u); rr = r * (1 - .72 * u); hh = h * .36 * (1 - .25 * u)
        lathe([(.001, .02), (rr * .7, -.01), (rr, 0), (rr * .82, hh * .22), (rr * .42, hh * .62), (.004, hh)], x, -y, a, g, 54, 9, .30)
        lathe([(rr * .80, hh * .27), (rr * .80, hh * .32), (rr * .42, hh * .68), (.004, hh * 1.05)], x, -y, a, s, 54, 9, .42, cap=False)


def ridge(line, depth, rise, seed):
    """Faceted peaks behind the run. line(t) gives foot x,y; depth points away from the viewer."""
    n, k = 74, 9; V, F, C = [], [], []; sn, sh, rk, dk = (lin(c)[:3] for c in ('#dfeaff', '#8fa9dd', '#5b6078', '#32364c')); q = random.Random(seed)
    for i in range(n + 1):
        t = i / n; (fx, fy) = line(t); base = hz(max(-.5, fx), max(-.5, fy)); top = max(base + .25, rise(t))
        for j in range(k + 1):
            u = j / k; jx, jy = (q.uniform(-.04, .04) for _ in 'ab') if 0 < j else (0, 0)
            V.append((fx + depth[0] * u + jx, -(fy + depth[1] * u + jy), base - .05 + (top - base) * u ** 1.15 * (1 + .30 * N(t * 17, u * 3, seed) * (1 - u) * 2)))
    W_ = k + 1; f = []
    for i in range(n):
        for j in range(k): a = i * W_ + j; f += [(a, a + W_, a + W_ + 1), (a, a + W_ + 1, a + 1)]
    vv, ff, cc = [], [], []   # every facet its own colour
    for tri in f:
        P = [Vector(V[a]) for a in tri]; m = sum(P, Vector()) / 3; w = N(m.x * 1.1, m.y * 1.1 + seed, m.z * 1.5) + .35 * N(m.x * 4, m.y * 4, m.z * 4)
        c = rk if w > .12 else dk if w > .30 else sh if w > .0 else sn; b = len(vv); vv += [tuple(p) for p in P]; ff.append((b, b + 1, b + 2)); cc += [(*c, 1)] * 3
    coloured(vv, ff, cc, mat('ridge', rough=.8, attr=True, ao=0), smooth=False)


def words(t, size, x, y, z, m):
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .012; c.offset = .006; o = bpy.data.objects.new('t', c)
    o.matrix_world = T(x, -y, z, pi / 2); add(o, m, smooth=False)


def make():
    ice = mat('ice', '#5aa6d8', .13, kind='veins', color2='#7dbfe6', coat=.6, ao=0); pale = mat('pale ice', '#a6dcfb', .2, coat=.4, ao=0)
    snow = mat('snow', '#e6f0ff', .8, bump=.12, scale=30); wood = mat('logs', '#7a4429', .55, kind='wood'); dark = mat('beam', '#3a2024', .6); red = mat('red board', '#d9341f', .4); cream = mat('cream board', '#ffedcb', .5)
    gold = mat('brass', '#d79a3e', .28, metal=.9); warm = mat('window', '#ff9a3c', emit=1.15); ink = mat('ink', '#171b38', .4); mint = mat('rocket', '#39ffb0', emit=1.7)

    # The mountain: one skin of snow, bare rock where it is steep.
    xs = [i * .1 - .5 for i in range(161)]; ys = sorted({round(j * .125 - .5, 3) for j in range(129)} | {round(c + d * .03, 3) for c in (4.5, 9.5) for d in range(-13, 14)})
    a, b, c_ = lin('#e3eeff')[:3], lin('#6a6f86')[:3], lin('#2e3348')[:3]; V, F, C = [], [], []
    loopA = EDGE_A + EDGE_B[::-1]
    for x in xs:
        for y in ys:
            z = hz(x, y); s = abs(hz(x, y + .05) - hz(x, y - .05)) / .1; k = min(1, max(0, (s - .9) / .8)); w = max(0, min(1, .5 + .9 * N(x * 2.2, z * 5, 7) + .4 * N(x * 9, z * 9, 2))); on = inside(x, y, loopA)
            edge = min(1, (15.5 - x) * 3, (15.5 - y) * 3) ; z += (-.06 if on else .05 * N(x * 1.3, y * 1.3, 3) * edge); V.append((x, -y, z)); C.append((*[p * (1 - k) + (q * w + r * (1 - w)) * k for p, q, r in zip(a, b, c_)], 1))
    m = len(ys); F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(xs) - 1) for j in range(m - 1)]
    coloured(V, F, C, mat('mountain', rough=.8, attr=True))

    # The two cut edges in front: snow on top, then layers of rock.
    lay_ = [lin(c)[:3] for c in ('#d5e4ff', '#7a7c90', '#474b62', '#62667c', '#34374c', '#22253a')]
    def cut(P):
        V, F, C = [], [], []; rows = 34
        for i, (x, y) in enumerate(P):
            t = hz(x, y) + .01
            for j in range(rows + 1):
                u = j / rows; z = t * (1 - u) + -.72 * u; d = t - z; n = .10 * N(x * 1.1 + y, z * 2, 5) + .05 * N(x * 4, y * 4, z * 5)
                q = 0 if d < .16 + n else 1 + int((z + .06 * math.sin((x - y) * 1.3) + n * 1.2 + 9) / .42) % 5; o = (.06 * N(x * 3, y * 3, z * 3)) * min(1, u * 6)
                V.append((x + (o if x > 15.4 else 0), -(y + (o if y > 15.4 else 0)), z)); C.append((*lay_[q], 1))
        r = rows + 1; F = [(i * r + j, i * r + j + 1, (i + 1) * r + j + 1, (i + 1) * r + j) for i in range(len(P) - 1) for j in range(rows)]
        coloured(V, F, C, mat('layers', rough=.75, attr=True), smooth=False)
    cut([(15.5, -.5 + i * .1) for i in range(161)]); cut([(-.5 + i * .1, 15.5) for i in range(161)])
    q = random.Random(4)
    for i in range(46):   # icicles under the edge of the snow
        x, y = (15.52, q.uniform(-.3, 15.3)) if i % 2 else (q.uniform(-.3, 15.3), 15.52); h = q.uniform(.12, .42); lathe([(.001, 0), (.022, h * .5), (.04, h)], x, -y, hz(x, y) - h - .02, pale, 10)

    # The ice, lane lines, chevrons, start and finish.
    cells = [(i, j) for i in range(128) for j in range(116) if inside(i * .125 - .4375, j * .125 - .4375, loopA)]
    lay(cells, ice, 0)
    for off in (1, 2):
        P = rounded([(1.6, .5 + off), (15.5 - off, .5 + off), (15.5 - off, 8.5 - off), (2.5 - off, 8.5 - off), (2.5 - off, 10.5 + off), (13.3, 10.5 + off)], [.5] * 4)
        Q = fine(P, .1)
        for i in range(0, len(Q) - 4, 6): tube([(x, -y, hz(x, y) + .004) for x, y in Q[i:i + 4]], .022, pale, res=2)
    def chevron(x, y, m, s=1):
        for k in (-1, 1):
            P = [(x + .22 * s, y), (x - .02, y + k * .30 * s), (x - .20, y + k * .30 * s), (x + .04 * s, y)]; add(mesh([(a, -b, hz(a, b) + .05) for a, b in P], [(0, 1, 2, 3)]), m)
    for x, y in ((10, 1), (3, 11)):
        for d in (-.22, .12, .46): chevron(x + d, y, mint)
    for i in range(4):
        for j in range(24):
            if (i + j) % 2 == 0: x, y = 13.45 + i * .125, 10.5 + j * .125; add(mesh([(a, -b, hz(a, b) + .012) for a, b in ((x, y), (x + .125, y), (x + .125, y + .125), (x, y + .125))], [(0, 1, 2, 3)]), ink)
    bx(1.52, 1.62, .55, 3.45, level(2, 1), level(2, 1) + .012, red, 0)

    # Snow lips on both sides, and ice walls on the far side of each straight and round the lower bend.
    for P in (EDGE_A, EDGE_B):
        Q = fine(P, .1); tube([(x, -y, hz(x, y) + .02 + .03 * N(x * 2, y * 2)) for x, y in Q], .125, snow, res=4)
    def wall(P, h, side):
        Q = fine(P, .1); K = 7; V = []
        for i, (x, y) in enumerate(Q):
            a, b = Vector(Q[max(0, i - 1)]), Vector(Q[min(len(Q) - 1, i + 1)]); d = (b - a).normalized(); n = Vector((d.y, -d.x)) * side; e = min(1, i / 6, (len(Q) - 1 - i) / 6)
            for k in range(K): u = k / (K - 1); V.append((x + n.x * (.20 * u * u - .02), -(y + n.y * (.20 * u * u - .02)), hz(x, y) + h * e * u ** 1.5 + .01))
        add(mesh(V, [(i * K + k, i * K + k + 1, (i + 1) * K + k + 1, (i + 1) * K + k) for i in range(len(Q) - 1) for k in range(K - 1)]), ice)
        top = [V[i * K + K - 1] for i in range(len(Q))]; tube(top, .06, snow, res=4)
    wall([(-.3, .5), (14.5, .5)], .40, 1); wall([(12.0, 5.5), (.4, 5.5)], .34, -1); wall([(3.0, 10.5), (15.4, 10.5)], .34, 1); wall([(-.5, 6.2), (-.5, 12.8)], .55, 1)

    # Peaks along both far sides, and the moon between them.
    ridge(lambda t: (-.5 + 16 * t, -.45), (0, -.62), lambda t: 5.7 + 1.0 * N(t * 5, 1) + .55 * N(t * 14, 2) - 1.0 * t + .35 * math.sin(t * 23), 1)
    ridge(lambda t: (-.55, 4 + 11.5 * t), (-.62, 0), lambda t: 4.9 - 1.5 * t + .8 * N(t * 5, 3) + .5 * N(t * 13, 4) + .3 * math.sin(t * 19), 2)
    moon = mat('moon', '#fff2c9', emit=1.0); spot = mat('moon spots', '#f0d6a0', emit=.9); ball(.72, 4.5, 1.4, 5.95, moon)
    for dx, dz, r in ((-.2, .22, .15), (.22, .3, .1), (.1, -.02, .12)): ball(r, 4.5 + dx + .5, 1.4 - .5, 5.95 + dz + .25, spot)

    # Start house: logs, a warm open gate, a thick roof of snow.
    z0 = level(2, 0); fx = -.62
    for k in range(9): bx(-1.15, fx, .2, 3.8, z0 + k * .16, z0 + .155 + k * .16, wood, .07)
    bx(fx - .02, fx + .03, .72, 3.28, z0, z0 + 1.06, dark, .02); bx(fx + .02, fx + .045, .82, 3.18, z0, z0 + .97, warm, 0)
    for y in (.75, 2, 3.25): bx(fx, fx + .13, y - .07, y + .07, z0, z0 + 1.1, dark, .02)
    bx(fx, fx + .16, .6, 3.4, z0 + 1.05, z0 + 1.32, red, .03)
    for i in range(8): bx(fx + .155, fx + .17, .72 + i * .34, .72 + i * .34 + .17, z0 + 1.11, z0 + 1.26, cream, .01)
    for s in (0, 1): 
        o = box(.95, 2.25, .10, -.80, -(1.05 + s * 1.9), z0 + 1.62, dark, .03, rx=(.42 if s else -.42)); o = box(1.0, 2.3, .22, -.80, -(1.05 + s * 1.9), z0 + 1.74, snow, .10, rx=(.42 if s else -.42))
    bx(-1.05, -.85, 2.9, 3.15, z0 + 1.7, z0 + 2.3, mat('chimney', '#7d4a4a', .7, bump=.4), .02); bx(-1.1, -.8, 2.85, 3.2, z0 + 2.28, z0 + 2.38, snow, .04)

    # The board behind the upper bend and the finish banner under the cliff.
    zb = level(2, 12); 
    for x in (11.1, 13.9): bx(x - .06, x + .06, -.12, 0, zb - .1, zb + 1.72, dark, .02)
    bx(10.85, 14.15, -.10, .02, zb + .72, zb + 1.62, ink, .05); bx(10.93, 14.07, .02, .035, zb + .78, zb + 1.56, mat('board', '#22306b', .5), .02)
    words('MOONLIGHT', .42, 12.5, .06, zb + 1.33, mat('lettering', '#ffe2a0', emit=1.5)); words('BOB RUN', .32, 12.5, .06, zb + .97, mat('lettering2', '#7fe9ff', emit=1.3))
    slab(3.4, .22, .11, .08, 12.5, .04, zb + 1.60, snow, .04)
    for x in (13.05, 15.2): bx(x - .05, x + .05, 10.06, 10.16, -.05, 1.62, red, .02); ball(.09, x, -10.11, 1.68, gold)
    bx(13.05, 15.2, 10.08, 10.13, .92, 1.5, cream, .02); words('FINISH', .42, 14.12, 10.15, 1.21, red)

    # A frozen waterfall down the high drop on the right, before it the finish.
    q = random.Random(9); fall = mat('waterfall', '#8fd6ff', .15, coat=.6, ao=.3)
    for i in range(34):
        x = 10.7 + 4.7 * i / 33 + q.uniform(-.06, .06); h = min(hz(x, 8.9), 3.3) * q.uniform(.55, 1.0); r = q.uniform(.07, .14); y = 9.55 + q.uniform(-.05, .14); t = hz(x, 8.9)
        lathe([(.002, 0), (r * .45, h * .25), (r * .8, h * .7), (r, h - .03), (r * .7, h + .03), (.002, h + .05)], x, -y, t - h, (fall, pale)[i % 3 == 0], 14)

    # Trees where there is room for them: never in front of the ice.
    q = random.Random(12)
    for x, y, h in ((2.2, 5.05, .9), (3.3, 5.1, 1.25), (4.6, 5.0, .95), (5.5, 5.1, 1.3), (6.7, 5.1, 1.0), (10.4, 5.0, .9), (11.5, 5.0, 1.05), (.9, 5.0, 1.15), (6.2, 10.0, .75), (7.2, 10.0, 1.2), (8.0, 10.0, .85),
                    (.8, -.05, 1.05), (2.0, -.1, 1.3), (3.0, 0, .9), (4.6, -.1, 1.35), (5.6, 0, 1.0), (6.6, -.05, 1.25), (7.8, -.05, .95), (10.2, -.05, 1.1), (14.7, -.05, 1.2), (15.2, .05, .8)): pine(x, y, h, q.randrange(9))
    for y, h in ((4.35, 1.2), (6.6, 1.0), (8.2, 1.3), (9.1, .9), (11.3, 1.1), (12.4, 1.35), (13.7, 1.0)): pine(-.92, y, h, int(y * 7), hz(-.5, y) + .35)
    # Two snow people who came to watch.
    for x, y, s, cl in ((3.9, 9.9, 1, red), (5.0, 9.95, .85, mint)):
        z = hz(x, y) - .03; ball(.17 * s, x, -y, z + .14 * s, snow); ball(.12 * s, x, -y, z + .36 * s, snow); ball(.09 * s, x, -y, z + .52 * s, snow); loop(.095 * s, z + .445 * s, red if s == 1 else gold, .028, x, -y, 24)
        tube([(x + .06, -y - .06, z + .52 * s), (x + .15, -y - .15, z + .50 * s)], .02, mat('carrot', '#ff8a2a', .5), taper=lambda u: 1 - .8 * u); disc(.07 * s, .09 * s, x, -y, z + .585 * s, ink); disc(.11 * s, .02, x, -y, z + .58 * s, ink)

    # Light: blue night from everywhere, the moon from behind the viewer's left, warmth only at the house.
    sky('#8ea6ea', .55); area((3, 20, 15), (8, 6, 1), 7, 7, 3600, '#cfdcff'); area((22, 2, 12), (8, 7, 1), 6, 6, 1500, '#9fb4ff'); area((8, 7, 16), (8, 7, 0), 14, 12, 700, '#dfe8ff')
    area((-.4, 2, z0 + .7), (3, 2, z0), 2.2, .8, 60, '#ffb25e'); lamp(12.5, 1.0, zb + 1.2, 18, '#ffd28a'); lamp(14.1, 10.8, 1.3, 16, '#ffd9a0')
