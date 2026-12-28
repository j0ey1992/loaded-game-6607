"""The sled with its two riders, and the four things to dodge. Forward is -Y, one unit is one tile."""
import bpy, math, random, sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'sdk'))
from examples import paint, shape, hull, joint
from mathutils import Vector, noise
pi = math.pi

def put(name, v, f, m, smooth=True, bevel=0):
    d = bpy.data.meshes.new(name); d.from_pydata(v, [], f); d.update(); d.materials.append(m)
    o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o)
    if smooth: d.shade_smooth()
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3; o.modifiers.new('w', 'WEIGHTED_NORMAL')
    return o

def loft(name, m, rings, n=28, e=.62, lo=0, hi=1, lift=0):
    """A body along Y: rings of (y, width, bottom, top). lo..hi picks a band round the section, for stripes."""
    v, f = [], []; sg = lambda a: math.copysign(abs(a) ** e, a); k = n if hi - lo >= 1 else max(2, int(n * (hi - lo)))
    pts = k if hi - lo >= 1 else k + 1
    for y, w, a, b in rings:
        for i in range(pts):
            t = 2 * pi * (lo + (hi - lo) * i / k) - pi / 2
            v.append(((w / 2 + lift) * sg(math.cos(t)), y, (a + b) / 2 + ((b - a) / 2 + lift) * sg(math.sin(t))))
    for r in range(len(rings) - 1):
        for i in range(k):
            j = (i + 1) % pts if pts == k else i + 1
            f.append((r * pts + i, r * pts + j, (r + 1) * pts + j, (r + 1) * pts + i))
    if pts == k: f += [tuple(range(k))[::-1], tuple(range(len(v) - k, len(v)))]
    return put(name, v, f, m)

def tube(name, pts, r, m, res=5):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res; c.use_fill_caps = True
    s = c.splines.new('NURBS'); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 3; s.resolution_u = 6
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH'); o = bpy.context.object; o.data.materials.append(m); o.data.shade_smooth(); return o

def snowcap(x, y, z, w, d, h, m):
    return shape('Snow', (x, y, z), m, (w, d, h), style='oval')

def drift(m, r=.44, h=.13, seed=1, x=0, y=0):
    """A lumpy foot of snow, so that nothing stands on the ice like a box."""
    q = random.Random(seed); v = [(x, y, h)]; f = []; n = 28; ph = [q.uniform(0, 6) for _ in range(3)]
    for j in range(1, 7):
        u = j / 6
        for i in range(n):
            a = 2 * pi * i / n; rr = r * (1 + .10 * math.sin(3 * a + ph[0]) + .07 * math.sin(5 * a + ph[1]))
            v.append((x + rr * u * math.cos(a), y + rr * u * math.sin(a), h * (1 - u ** 2.4) * (1 + .18 * math.sin(4 * a + ph[2]) * u)))
    for i in range(n): f.append((0, 1 + i, 1 + (i + 1) % n))
    for j in range(5):
        for i in range(n): a = 1 + j * n + i; b = 1 + j * n + (i + 1) % n; f.append((a, a + n, b + n, b))
    return put('Drift', v, f, m)

def sled():
    red = paint('Vermilion lacquer', 'e8391f', .1, .2); deep = paint('Oxblood', '6d1414', .1, .35); cream = paint('Cream', 'fff0cf', 0, .35)
    steel = paint('Steel', 'b9cbe0', .8, .22); ink = paint('Ink', '161a33', .1, .5); gold = paint('Brass', 'ffb52e', .5, .25)
    teal = paint('Scarf', '10b7a6', 0, .75); navy = paint('Suit', '27408b', 0, .6); lens = paint('Visor', '0c1c3f', .3, .08); shine = paint('Glint', 'a8f3ff', 0, .2, .9)
    yell = paint('Yellow helmet', 'ffc21f', .05, .22); glove = paint('Glove', 'fff0cf', 0, .6)
    for s in (-1, 1):   # runners, curling up at the nose
        x = s * .225
        tube('Runner', [(x, .47, .035), (x, .2, .028), (x, -.2, .028), (x, -.40, .04), (x, -.50, .12), (x, -.47, .2)], .026, steel)
        for y in (.3, -.24):
            shape('Strut', (x * .9, y, .10), ink, (.06, .10, .13), .015)
    body = [(-.50, .12, .16, .25), (-.47, .25, .12, .30), (-.40, .36, .10, .345), (-.28, .45, .09, .39), (-.12, .50, .085, .425), (.02, .52, .085, .43), (.25, .52, .085, .43), (.42, .50, .09, .44), (.47, .46, .11, .42)]
    loft('Cowl', red, body)
    loft('Belly', deep, [(y, w + .012, a - .004, a + (b - a) * .38) for y, w, a, b in body[1:]])
    loft('Stripe', cream, body[:6], lo=.44, hi=.56, lift=.006)            # over the nose
    for s in (0, .5): loft('Side line', gold, body[1:], lo=.232 + s, hi=.268 + s, lift=.006)
    for s in (-1, 1): shape('Number disc', (s * .256, .10, .30), cream, (.03, .17, .17), .012, (0, 0, 0)); 
    for s in (-1, 1): shape('Number', (s * .272, .10, .30), ink, (.014, .045, .11), .004)
    hull('Cockpit rim', ink, [(.40, .43, .62, .15, .13), (.452, .445, .635, .16, .13), (.462, .41, .6, .15, .13)])
    for s in (-1, 1): tube('Push bar', [(s * .19, .40, .40), (s * .25, .47, .47), (s * .25, .49, .56), (s * .14, .49, .56)], .02, steel)
    def rider(y, z, hel, band):
        hull('Torso', navy, [(z - .10, .25, .19, .08, y), (z + .05, .33, .22, .09, y), (z + .12, .24, .18, .08, y)])
        shape('Collar', (0, y, z + .125), teal if hel is cream else red, (.27, .24, .075), .03, style='cyl')
        h = z + .285
        shape('Helmet', (0, y, h), hel, (.37, .39, .35), style='oval')
        shape('Visor seal', (0, y - .085, h - .015), ink, (.325, .265, .175), .07)
        shape('Visor', (0, y - .105, h - .015), lens, (.295, .255, .14), .06)
        shape('Glint', (-.07, y - .234, h + .015), shine, (.08, .012, .03), .005, (0, .25, 0))
        for s in (-1, 1): shape('Ear', (s * .18, y + .01, h - .02), band, (.12, .12, .05), .015, (0, pi / 2, 0), 'cyl')
        shape('Crest', (0, y + .02, h + .165), band, (.06, .28, .04), .018)
    rider(-.03, .43, cream, red); rider(.27, .47, yell, navy)
    # The driver's scarf flies behind on one side.
    tube('Scarf', [(.10, .06, .56), (.21, .16, .60), (.24, .28, .57), (.28, .40, .63)], .037, teal)
    for s in (-1, 1): tube('Driver arm', [(s * .15, -.03, .52), (s * .20, -.13, .48), (s * .11, -.21, .46)], .046, navy); shape('Mitten', (s * .10, -.22, .47), glove, (.10, .10, .09), style='oval')
    # The one behind throws both arms up. The hotel swings the shoulders while the sled moves.
    for s in (-1, 1):
        old = set(bpy.context.scene.objects)
        tube('Arm', [(s * .15, .27, .55), (s * .25, .26, .62), (s * .29, .24, .76)], .048, navy); shape('Mitten up', (s * .295, .235, .82), glove, (.12, .12, .13), style='oval')
        shape('Cuff', (s * .285, .24, .755), gold, (.115, .115, .035), .01, style='cyl')
        side = 'L' if s < 0 else 'R'
        joint('LS_Shoulder_' + side, (s * .15, .27, .55), set(bpy.context.scene.objects) - old)
        joint('LS_Hip_' + side, (s * .1, 0, .3), set())

SNOW = lambda: paint('Fresh snow', 'eef5ff', 0, .75)

def flag(x, y, z, red, wood):
    shape('Pole', (x, y, z + .24), wood, (.04, .04, .5), .01, style='cyl')
    v = [(x, y, z + .48), (x + .25, y - .03, z + .40), (x, y, z + .29)]
    put('Pennant', v + [(a, b + .025, c) for a, b, c in v], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], red, False)

def rock():
    slate = paint('Slate', '3c4562', .05, .6); dark = paint('Dark slate', '232942', .05, .7); snow = SNOW(); red = paint('Signal red', 'ff3b2a', 0, .4, .25); wood = paint('Pole', 'ffe2b0', 0, .5)
    drift(snow, .47, .12, 3)
    for i, (x, y, z, r, h) in enumerate(((-.05, .04, .27, .31, .30), (.24, -.16, .16, .17, .17), (-.24, -.20, .13, .13, .13))):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(0, 0, 0)); o = bpy.context.object; d = o.data
        for p in d.vertices:
            n = p.co.normalized(); k = 1 + .30 * noise.noise(n * 1.3 + Vector((i * 5, 2, 1)))
            c = noise.cell(n * 2.2 + Vector((i, 0, 0))) * .10; p.co = Vector((n.x * r * (k + c), n.y * r * (k + c), n.z * h * k))
        o.location = (x, y, z); d.materials.append(slate); d.materials.append(snow); d.materials.append(dark)
        b = o.modifiers.new('d', 'DECIMATE'); b.ratio = .28
        bpy.ops.object.modifier_apply(modifier='d')
        for q in o.data.polygons: q.material_index = 1 if q.normal.z > .62 else 2 if q.normal.x > .3 else 0
    snowcap(-.06, .05, .53, .40, .36, .15, snow); snowcap(.24, -.15, .30, .21, .20, .09, snow)
    flag(.10, .12, .48, red, wood)

def log():
    bark = paint('Bark', '5b3427', 0, .8); dark = paint('Bark groove', '37201c', 0, .9); cut = paint('Cut wood', 'f1b872', 0, .6); ring = paint('Rings', 'b9743c', 0, .6); snow = SNOW(); green = paint('Pine', '1c7a57', 0, .7); red = paint('Signal red', 'ff3b2a', 0, .4, .25)
    drift(snow, .40, .09, 8, 0, .02)
    ax = (0, pi / 2, 0)
    shape('Trunk', (0, 0, .25), bark, (.36, .36, .86), .03, ax, 'cyl')
    for i in range(11):
        a = 2 * pi * i / 11; shape('Groove', (0, .177 * math.cos(a), .25 + .177 * math.sin(a)), dark, (.78, .022, .022), .006)
    for s in (-1, 1):
        shape('Cut', (s * .43, 0, .25), cut, (.315, .315, .03), .008, ax, 'cyl')
        for r, w in ((.23, .026), (.135, .03), (.05, .034)): shape('Ring', (s * .43, 0, .25), ring if r != .135 else cut, (r, r, w), .003, ax, 'cyl')
    for x in (-.24, .2): shape('Warning band', (x, 0, .25), red, (.385, .385, .10), .012, ax, 'cyl')
    snowcap(-.02, .02, .43, .62, .27, .12, snow); snowcap(.26, .0, .425, .26, .2, .09, snow)
    tube('Stub', [(.02, -.12, .30), (.05, -.26, .40), (.03, -.33, .5)], .04, bark)
    for i, (z, r) in enumerate(((.44, .15), (.53, .11), (.61, .07))):
        bpy.ops.mesh.primitive_cone_add(vertices=9, radius1=r, radius2=.01, depth=.16, location=(.03, -.33, z + .02)); bpy.context.object.data.materials.append(green)

def fence():
    red = paint('Signal red', 'ff3b2a', 0, .4, .25); cream = paint('Cream paint', 'fff3dc', 0, .5); wood = paint('Old wood', '6b3e2a', 0, .8); snow = SNOW(); iron = paint('Bolt', '2a2f49', .6, .35)
    drift(snow, .45, .13, 5)
    for x, t in ((-.31, -.10), (.31, .16)):
        shape('Post', (x, .03, .40), wood, (.11, .11, .78), .025, (0, t, 0)); snowcap(x + t * .38, .03, .79, .17, .17, .09, snow)
    def plank(z, tilt, y, n, off=0):
        L = .92; c, s = math.cos(tilt), math.sin(tilt)
        for i in range(n):
            u = (i + .5) / n * L - L / 2; shape('Plank', (u * c, y, z - u * s), (red, cream)[(i + off) % 2], (L / n + .001, .07, .17), .008, (0, tilt, 0))
        for u in (-.33, .33): shape('Bolt', (u * c, y - .045, z - u * s), iron, (.05, .05, .03), .008, (pi / 2, 0, 0), 'cyl')
        snowcap(-.12 * c, y, z + .10 + .12 * s, .42, .10, .06, snow)
    plank(.60, -.10, -.05, 6); plank(.33, .24, -.07, 6, 1)

def pier():
    red = paint('Signal red', 'ff3b2a', 0, .35, .25); cream = paint('Cream paint', 'fff3dc', 0, .4); ink = paint('Rubber', '1b2040', 0, .55); snow = SNOW(); gold = paint('Brass', 'ffb52e', .5, .25)
    drift(snow, .46, .10, 9)
    hull('Bumper', ink, [(.05, .60, .60, .28, 0), (.10, .68, .68, .32, 0), (.22, .68, .68, .32, 0), (.27, .58, .58, .28, 0)])
    hull('Bumper band', red, [(.135, .70, .70, .33, 0), (.19, .70, .70, .33, 0)])
    n = 7
    for i in range(n): shape('Stripe', (0, 0, .30 + i * .105), (red, cream)[i % 2], (.34, .34, .106), .012, style='cyl')
    shape('Collar', (0, 0, 1.0), gold, (.40, .40, .06), .02, style='cyl')
    shape('Knob', (0, 0, 1.10), red, (.26, .26, .24), style='oval'); snowcap(0, 0, 1.19, .24, .24, .11, snow); snowcap(.24, -.2, .28, .2, .2, .08, snow)

def button(turn):
    """A big push button in the snow. Its arrow points up or down the screen."""
    snow = SNOW(); ink = paint('Rubber', '141a3a', .1, .5); gold = paint('Brass', 'ffb52e', .5, .25); blue = paint('Blue enamel', '1f4fd0', .1, .22); cream = paint('Arrow', 'fff3dc', 0, .4, .35)
    hull('Snow bed', snow, [(0, 2.98, 1.98, .5, 0), (.10, 2.96, 1.96, .55, 0), (.17, 2.72, 1.74, .5, 0)])
    hull('Frame', ink, [(.12, 2.62, 1.64, .42, 0), (.28, 2.62, 1.64, .42, 0), (.32, 2.54, 1.56, .4, 0)])
    hull('Trim', gold, [(.24, 2.66, 1.68, .43, 0), (.28, 2.66, 1.68, .43, 0)])
    hull('Plate', blue, [(.30, 2.36, 1.38, .34, 0), (.38, 2.34, 1.36, .34, 0), (.41, 2.24, 1.26, .3, 0)])
    P = [(0, .62), (.62, -.02), (.25, -.02), (.25, -.56), (-.25, -.56), (-.25, -.02), (-.62, -.02)]; a = pi / 4 + turn; n = len(P)
    Q = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in P]
    put('Arrow', [(x, y, .40) for x, y in Q] + [(x, y, .449) for x, y in Q], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)][::-1], cream, False)

for name, make in (('sled', sled), ('rock', rock), ('log', log), ('fence', fence), ('pier', pier), ('arrow-up', lambda: button(0)), ('arrow-down', lambda: button(pi))):
    bpy.ops.wm.read_factory_settings(use_empty=True); make()
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.export_scene.gltf(filepath=f'assets/{name}.glb', export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_skins=False, export_morph=False, export_extras=False)
