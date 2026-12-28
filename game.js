// Moonlight Bobsleigh. Three runs down the mountain, three sleds, one clock.
// The sled always slides on. The hotel moves it when somebody steers; this script sends it down the run and keeps the rules.
const RUNS = 3, START = { x: 1, y: 2 }, LINE = 14;
const all = Loaded.objects();
const blocks = new Map(all.filter(o => /^(fence|rock|log|pier)-/.test(o.id)).map(o => [o.x + "," + o.y, o]));
const lamps = all.filter(o => o.kind === "light");
// Gates in the order in which they are reached. "a" is the lamp on the upper side.
const gates = [1, 2, 3, 4].map(n => {
  const a = lamps.find(l => l.id === "gate-" + n + "a"), b = lamps.find(l => l.id === "gate-" + n + "b");
  return { n, x: a.x, top: a.y + 1, low: b.y - 1, a: a.id, b: b.id };
});
// Rocket ice: the arrows painted on the ice. Both lie where the sled heads right.
const ROCKETS = { "10,1": 14, "3,11": 7 };

let run = 0, sleds = 3, phase = "wait", wait = 0, dash = null, over = false;
let here = { ...START }, steer = null, touched = false, moved = 0, aim = null, ignore = false, turn = 0;
let flash = 0, told = 0, seen = new Set();

const key = p => p.x + "," + p.y;
const hearts = () => "♥".repeat(sleds) + "♡".repeat(3 - sleds);
function tell(text, time = 1.7) { Loaded.say(text); flash = time; told = 0; }

// Which way the ice runs under the sled, how far along it is, and where that piece of ice ends.
// Every lane keeps its place through a bend: the inner one is shorter.
function part(p) {
  if (p.y <= 5 && p.x < 13 + (3 - p.y) && p.y <= 3) return { leg: 0, dir: [1, 0], end: { x: 16 - p.y, y: p.y } };
  if (p.x >= 13 && p.y < p.x - 7) return { leg: 1, dir: [0, 1], end: { x: p.x, y: p.x - 7 } };
  if (p.y >= 6 && p.y <= 8 && p.x > p.y - 6) return { leg: 2, dir: [-1, 0], end: { x: p.y - 6, y: p.y } };
  if (p.x <= 2 && p.y < 13 - p.x) return { leg: 3, dir: [0, 1], end: { x: p.x, y: 13 - p.x } };
  return { leg: 4, dir: [1, 0], end: { x: 15, y: p.y } };
}
const slide = () => { const q = part(here); Loaded.walk(q.end.x, q.end.y); };

function show(g, side) { Loaded.light(g.a, side === "a"); Loaded.light(g.b, side === "b"); }
function near(g) {  // tiles left to this gate, or a large number when it is behind or on another straight
  const leg = g.n === 1 ? 0 : g.n === 2 ? 2 : 4, q = part(here);
  if (q.leg < leg) return q.leg === leg - 1 ? 9 : 99;
  if (q.leg > leg) return -1;
  return (g.x - here.x) * q.dir[0];
}
// First run: every lamp burns from the start. Second: a gate lights up when the sled is near. Third: later still.
const SIGHT = [99, 7, 5];
function look() {
  for (const g of gates) {
    const d = near(g);
    show(g, d < 0 && run > 1 ? null : d <= SIGHT[run - 1] ? g.side : null);
  }
}

function ready() {
  run++; phase = "wait"; wait = 0; dash = null; steer = null; aim = null; seen = new Set();
  for (const g of gates) { g.side = Math.random() < .5 ? "a" : "b"; }
  // Never the same side four times: at least one change in every run.
  if (gates.every(g => g.side === gates[0].side)) gates[2].side = gates[0].side === "a" ? "b" : "a";
  Loaded.teleport(START.x, START.y); here = { ...START };
  look();
  tell(["Steer round red. Pass beside the lit lamp!", "Run 2: the lamps light up late!", "Last run: the lamps light up even later!"][run - 1], 2.2);
}

function crash(text) {
  sleds--;
  if (sleds <= 0) { over = true; Loaded.finish("Sled smashed in run " + run + ". Try again!"); return; }
  phase = "stuck"; wait = 0; dash = null; aim = null;
  Loaded.teleport(here.x, here.y);  // the sled spins round and stands still
  tell(text + "  " + hearts(), 1.6);
}

function home() {
  Loaded.addScore(200);
  if (run < RUNS) { phase = "home"; wait = 0; dash = null; tell("Run " + run + " done! +200  " + hearts(), 1.6); return; }
  over = true;
  const left = Loaded.state().seconds, bonus = left * 10 + sleds * 150;
  Loaded.addScore(bonus);
  const total = Loaded.state().score;
  Loaded.finish(total >= 2300 ? "Gold medal!" : total >= 1900 ? "Silver medal!" : "Bronze medal!");
}

// The sled has reached a tile, by sliding or on rocket ice.
function reach(p) {
  const before = part(here), old = here;
  here = { x: p.x, y: p.y }; moved = 0;
  if (p.x >= LINE && part(here).leg === 4) { home(); return; }
  const g = gates.find(g => g.x === p.x && (p.y === g.top || p.y === g.low));
  if (g && !seen.has(g.n) && part(old).leg === part(here).leg) {
    seen.add(g.n);
    if ((p.y === g.top ? "a" : "b") === g.side) { Loaded.addScore(50); tell("Clean gate! +50", 1); }
    else { look(); crash("Wrong side of the gate!"); return; }
  }
  look();
  const block = blocks.get(key(here));
  if (block && !(old.x === here.x && old.y === here.y)) { crash(block.id.startsWith("pier") ? "Into the gate post!" : "Crash!"); return; }
  if (ROCKETS[key(here)] && !dash) { dash = { to: ROCKETS[key(here)], t: 0 }; tell("Rocket ice!", 1); return; }
  if (dash) return;
  const ice = part(here).dir;
  if (turn) { steer = ice[0] ? [0, turn] : [turn, 0]; turn = 0; }  // the ice may have bent since the button was pressed
  const want = steer; steer = null;
  if (want && want[0] * ice[0] + want[1] * ice[1] === 0) {
    const side = { x: here.x + want[0], y: here.y + want[1] };
    if (Loaded.walk(side.x, side.y)) { touched = true; return; }
  }
  // A tap steers by itself: the hotel is already on the way to that tile. Only take over
  // after a change of lane, at the end of a piece of ice, or when keys have been used.
  const now = part(here), turned = now.leg !== before.leg, end = here.x === now.end.x && here.y === now.end.y;
  const lane = !turned && (here.x - old.x) * now.dir[0] + (here.y - old.y) * now.dir[1] !== 1;
  if (aim && key(aim) === key(here)) { aim = null; touched = true; }
  if (turned || touched || end || (lane && !aim)) { aim = null; touched = false; slide(); }
}

Loaded.on("start", () => ready());
Loaded.on("enter", e => {
  if (over) return;
  if (phase === "home") return;
  phase = "go"; reach(e);
});
const KEYS = { w: [0, -1], arrowup: [0, -1], s: [0, 1], arrowdown: [0, 1], a: [-1, 0], arrowleft: [-1, 0], d: [1, 0], arrowright: [1, 0] };
Loaded.on("keydown", e => {
  const k = KEYS[e.key.toLowerCase()];
  if (!k || over) return;
  touched = true;
  aim = null; turn = 0;
  steer = k;  // remembered until the sled reaches the next tile, so a quick press is never lost
});
Loaded.on("interact", ({ object }) => {
  if (over) return;
  // Nobody means to ride into a rock: a tap on one is not followed.
  if (blocks.has(key(object))) { ignore = true; return; }
  // The two big buttons: up or down the screen, from whichever way the ice runs.
  if (object.id.startsWith("steer-")) {
    const by = object.id === "steer-up" ? -1 : 1;
    steer = part(here).dir[0] ? [0, by] : [by, 0]; turn = by; touched = true; aim = null;
    tell(by < 0 ? "Up a lane" : "Down a lane", .5);
    return;
  }
  if (object.kind !== "light") return;
  look();  // The hotel switches a lamp when it is clicked. Put it back.
  if (phase !== "go" || dash) return;
  // Ride straight on to the tile before this gate, then change to the lamp's side.
  const gate = gates.find(g => g.a === object.id || g.b === object.id), d = near(gate), q = part(here).dir;
  if (d < 1 || d > 12 || q[1]) return;
  const goal = { x: gate.x - q[0], y: gate.a === object.id ? gate.top : gate.low };
  if (goal.y !== here.y && Loaded.walk(goal.x, goal.y)) { aim = goal; steer = null; touched = false; }
  tell("Heading for this lamp", .8);
});
Loaded.on("tick", ({ dt }) => {
  if (over) return;
  wait += dt; moved += dt; flash -= dt; told -= dt;
  if (phase === "wait") {
    if (wait > (run === 1 ? 2.2 : 1.5)) { phase = "go"; moved = 0; steer = null; tell("Go!", .8); slide(); }
    return;
  }
  if (phase === "home") {
    if (wait > 1.4) ready();
    return;
  }
  if (phase === "stuck") {
    if (wait > .8) { phase = "go"; moved = 0; touched = false; slide(); }
    return;
  }
  if (ignore) { ignore = false; if (!dash) slide(); }
  if (dash) {
    dash.t += dt;
    if (dash.t > .07) {
      dash.t = 0;
      const next = { x: here.x + 1, y: here.y };
      const done = next.x >= dash.to;
      Loaded.teleport(next.x, next.y);
      if (done) dash = null;
      touched = true;
      reach(next);
    }
    return;
  }
  // Nothing moves any more (a tap on the lane the sled is in, or a key let go): slide on.
  if (moved > .85) { moved = 0; touched = false; aim = null; slide(); }
  if (flash <= 0 && told <= 0) { told = 2; Loaded.say("Run " + run + " of " + RUNS + "   " + hearts()); }
});
