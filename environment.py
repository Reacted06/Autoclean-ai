"""Room state, action preconditions and state transitions."""
import random

# kind: (height, width)
FURNITURE = {"Sofa": (2, 5), "Bed": (6, 4), "Dining table": (3, 5), "Chair": (1, 1),
             "Wardrobe": (2, 5), "Bookshelf": (1, 5), "Coffee table": (2, 3),
             "Carpet": (5, 7), "Cabinet": (2, 3), "Plant": (1, 1), "Wall": (1, 6)}
DEFAULT = [("Carpet", 9, 8), ("Sofa", 6, 9), ("Coffee table", 10, 10), ("Bed", 2, 19),
           ("Wardrobe", 0, 9), ("Bookshelf", 0, 2), ("Dining table", 17, 4), ("Chair", 16, 5),
           ("Chair", 16, 7), ("Chair", 20, 5), ("Chair", 20, 7), ("Cabinet", 21, 18),
           ("Plant", 23, 1), ("Plant", 13, 23), ("Wall", 14, 15), ("Wall", 14, 21)]
FULL, MOVE_COST, CLEAN_COST = 300, 1, 2


class Room:
    def __init__(self, size=25):
        self.size = size
        self.dock = (0, 0)
        self.items = []
        self.dirt = set()
        self.use_battery = True
        for kind, r, c in DEFAULT:
            self.place(kind, r, c)
        self.reset_run()

    def reset_run(self):
        """Put the robot back and restore dirt cleaned in this run."""
        self.dirt |= getattr(self, "cleaned", set())
        self.robot, self.battery, self.moves = self.dock, FULL, 0
        self.cleaned, self.trail, self.log = set(), {self.dock}, []
        self.invalidate()

    def invalidate(self):
        """Any change to the room makes the old plan unusable."""
        self.plan, self.index, self.report = [], 0, {}
        self.running, self.status, self.error = False, "Idle", ""

    def cells(self, item):
        kind, r, c, h, w = item
        return {(y, x) for y in range(r, r + h) for x in range(c, c + w)}

    def blocked(self):
        result = set()
        for item in self.items:
            if item[0] != "Carpet":  # the robot can drive over carpet
                result |= self.cells(item)
        return result

    def inside(self, cell):
        return 0 <= cell[0] < self.size and 0 <= cell[1] < self.size

    def free(self, cell):
        return self.inside(cell) and cell not in self.blocked()

    def item_at(self, cell):
        for item in reversed(self.items):
            if cell in self.cells(item):
                return item
        return None

    def place(self, kind, r, c, rotate=False):
        h, w = FURNITURE[kind]
        if rotate:
            h, w = w, h
        item = (kind, r, c, h, w)
        new = self.cells(item)
        for cell in new:
            if not self.inside(cell):
                return False
        if self.dock in new or getattr(self, "robot", self.dock) in new:
            return False
        if kind != "Carpet" and new & self.dirt:
            return False
        for other in self.items:
            # furniture may stand on a carpet, but two carpets may not overlap
            if (kind == "Carpet") == (other[0] == "Carpet") and new & self.cells(other):
                return False
        self.items.append(item)
        if kind != "Carpet" and hasattr(self, "cleaned"):
            self.cleaned -= new
            self.trail -= new
        return True

    def resize(self, size):
        self.size = size
        kept = []
        for item in self.items:
            if all(self.inside(cell) for cell in self.cells(item)):
                kept.append(item)
        self.items = kept
        self.dirt = {d for d in self.dirt | self.cleaned if self.inside(d)}
        self.cleaned = set()
        self.reset_run()

    def random_layout(self):
        self.dirt, self.cleaned, self.items = set(), set(), []
        self.reset_run()
        kinds = list(FURNITURE) * (self.size * self.size // 500 + 1)
        for kind in kinds:
            for attempt in range(30):
                rotate = False
                if kind == "Wall":
                    rotate = random.random() < 0.5
                if self.place(kind, random.randrange(self.size), random.randrange(self.size), rotate):
                    break

    def random_dirt(self, count):
        options = []
        for r in range(self.size):
            for c in range(self.size):
                if self.free((r, c)) and (r, c) != self.dock and (r, c) not in self.dirt:
                    options.append((r, c))
        for cell in random.sample(options, min(count, len(options))):
            self.dirt.add(cell)
            self.cleaned.discard(cell)

    def check(self, action, cell):
        """Return (list of (precondition, satisfied), effects)."""
        if action == "CLEAN":
            return ([("Robot is standing on the tile", self.robot == cell),
                     ("Tile is dirty", cell in self.dirt),
                     ("Enough battery", not self.use_battery or self.battery >= CLEAN_COST)],
                    f"Dirt removed, cleaned count +1, battery -{CLEAN_COST}")
        if action == "CHARGE":
            return ([("Robot is on the dock", self.robot == self.dock == cell)],
                    "Battery restored to 100%")
        distance = abs(cell[0] - self.robot[0]) + abs(cell[1] - self.robot[1])
        return ([("Destination is inside the room", self.inside(cell)),
                 ("Destination is not an obstacle", cell not in self.blocked()),
                 ("Destination is adjacent", distance == 1),
                 ("Enough battery", not self.use_battery or self.battery >= MOVE_COST)],
                f"Robot moves to {cell}, battery -{MOVE_COST}")

    def apply(self, action, cell):
        conditions, effects = self.check(action, cell)
        for text, ok in conditions:
            if not ok:
                self.error = f"{action} {cell} rejected: precondition failed ({text})."
                return False
        if action == "CLEAN":
            self.dirt.remove(cell)
            self.cleaned.add(cell)
            self.battery -= CLEAN_COST if self.use_battery else 0
            self.status = "Cleaning"
        elif action == "CHARGE":
            self.battery = FULL
            self.status = "Idle"
        else:
            self.robot = cell
            self.trail.add(cell)
            self.moves += 1
            self.battery -= MOVE_COST if self.use_battery else 0
            self.status = "Moving" if action == "MOVE" else "Returning to Dock"
        self.error = ""
        self.log.append(f"{len(self.log) + 1}. {action} {cell}: {effects}")
        return True

    def step(self):
        """Execute exactly one planned action."""
        if self.index >= len(self.plan):
            self.running = False
            return False
        action, cell, target = self.plan[self.index]
        if not self.apply(action, cell):
            self.running = False
            return False
        self.index += 1
        if self.index == len(self.plan):
            self.running = False
            self.status = "Completed" if not self.dirt else "Idle"
        return True
