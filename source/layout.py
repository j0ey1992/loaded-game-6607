"""Writes world.json: the run, its lamps, crystals and obstacles.  python3 source/layout.py [--plain]"""
import json, sys, os
plain = '--plain' in sys.argv
W, D = 16, 16
g = [['x'] * W for _ in range(D)]
def put(x, y, l): g[y][x] = str(l)
# Upper straight (to the right), bend, middle straight (to the left), bend, last straight (to the right)
top = lambda x: 6 if x < 4 else 5 if x < 11 else 4
mid = lambda x: 4 if x > 9 else 3 if x > 5 else 2
low = lambda x: 2 if x < 6 else 1 if x < 10 else 0
for x in range(W):
    for k in range(3):
        put(x, 1 + k, top(x)); put(x, 6 + k, mid(x)); put(x, 11 + k, low(x))
for k in range(3):
    for y in (4, 5): put(13 + k, y, 4)
    for y in (9, 10): put(k, y, 2)
O = []
for x in range(6):
    for y in (14, 15): put(x, y, 2)  # the snow shelf with the two steering buttons
def add(id, kind, x, y, name, rot=4, **k): O.append(dict(id=id, kind=kind, x=x, y=y, rot=rot, name=name, **k))
add('start', 'spawn', 0, 2, 'Start')  # the sled itself waits one tile further, in front of the pad
MODEL = {'fence': ('Broken fence', 1.0), 'rock': ('Snowy boulder', 1.1), 'log': ('Fallen pine', .8), 'pier': ('Gate post', 1.35)}
def block(kind, x, y, n, rot=4):
    name, h = MODEL[kind]
    if plain: add(f'{kind}-{n}', 'checkpoint', x, y, name)
    else: add(f'{kind}-{n}', 'model', x, y, name, rot, model=kind, width=1, depth=1, height=h, solid=False)
for n, (kind, x, y, rot) in enumerate([
    ('rock', 5, 2, 4), ('fence', 7, 3, 4), ('log', 13, 5, 2), ('fence', 15, 4, 6),
    ('rock', 11, 7, 2), ('fence', 11, 6, 2), ('log', 4, 8, 4), ('rock', 4, 6, 6), ('fence', 0, 9, 4), ('rock', 2, 10, 0),
    ('log', 4, 12, 4), ('fence', 10, 12, 0)], 1): block(kind, x, y, n, rot)
for n, (x, y) in enumerate([(9, 2), (8, 7), (9, 12), (12, 12)], 1):
    block('pier', x, y, n)
    l = int(g[y][x])
    for side, yy in (('a', y - 2), ('b', y + 2)):
        put(x, yy, l); add(f'gate-{n}{side}', 'light', x, yy, 'Gate lamp', on=False)
for n, (x, y) in enumerate([(5, 1), (12, 3), (14, 5), (11, 8), (6, 6), (2, 8), (1, 9), (5, 13), (10, 11)], 1):
    add(f'gem-{n}', 'crystal', x, y, 'Ice crystal')
# Fair play: for every way the lamps can burn, each spot the sled can get to without a crash still leads home.
from itertools import product
bad = {(o['x'], o['y']) for o in O if o['id'].split('-')[0] in MODEL}; gates = [(9, 1), (8, 6), (9, 11), (12, 11)]
def way(x, y):
    if y <= 3 and x < 16 - y: return 1, 0
    if x >= 13 and y < x - 7: return 0, 1
    if 6 <= y <= 8 and x > y - 6: return -1, 0
    if x <= 2 and y < 13 - x: return 0, 1
    return 1, 0
ice = lambda x, y: 0 <= x < W and 0 <= y < D and g[y][x] != 'x' and y not in (0, 14, 15) and not (y in (4, 5) and x < 13) and not (y in (9, 10) and x > 2)
for sides in product((0, 2), repeat=4):
    shut = bad | {(x, y + 2 - s) for (x, y), s in zip(gates, sides)}
    def nexts(p):
        d = way(*p); return [q for q in ((p[0] + d[0], p[1] + d[1]), (p[0] + d[1], p[1] + d[0]), (p[0] - d[1], p[1] - d[0])) if ice(*q) and q not in shut]
    seen = [(1, 2)]
    for p in seen: seen += [q for q in nexts(p) if q not in seen]
    good = {p for p in seen if p[1] >= 11 and p[0] >= 14}
    while True:
        more = {p for p in seen if p not in good and any(q in good for q in nexts(p))}
        if not more: break
        good |= more
    print('trap at', set(seen) - good, sides) if set(seen) - good else None
    assert good
if not plain:
    add('steer-up', 'model', 0, 14, 'Steer up', model='arrow-up', width=3, depth=2, height=.55, solid=True)
    add('steer-down', 'model', 3, 14, 'Steer down', model='arrow-down', width=3, depth=2, height=.55, solid=True)
w = dict(format='loaded-studio/1', title='Moonlight Bobsleigh', slug='moonlight-bobsleigh',
         description='Steer round everything red and pass on the side of the lit lamp. Use the arrow keys, or tap the two big arrow buttons.',
         mode='custom', seconds=150, points=50, palette='midnight', surface='marble', skyline=plain,
         rows=[''.join(r) for r in g], objects=O, category='game')
if not plain:
    if os.path.exists('assets/sled.glb'): w['avatar'] = 'sled'
    if os.path.exists('assets/room.glb'): w['shell'] = 'room'
json.dump(w, open('world.json', 'w'), indent=2)
print('\n'.join(w['rows']), len(O))
