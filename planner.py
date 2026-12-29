"""BFS pathfinding and goal-based planning. A plan is a list of (action, cell, target)."""
from collections import deque
from environment import FULL, MOVE_COST, CLEAN_COST


def bfs(room, start):
    """Return {reachable cell: previous cell}, searching outwards from start."""
    blocked = room.blocked()
    parent = {start: None}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        for nxt in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if room.inside(nxt) and nxt not in blocked and nxt not in parent:
                parent[nxt] = (r, c)
                queue.append(nxt)
    return parent


def path_to(parent, goal):
    """Cells to visit after the start, or None if the goal is unreachable."""
    if goal not in parent:
        return None
    path = []
    while parent[goal] is not None:
        path.append(goal)
        goal = parent[goal]
    path.reverse()
    return path


def make_plan(room, clean=True, go_home=True):
    room.invalidate()
    pos, battery = room.robot, room.battery
    reach = bfs(room, pos)
    todo = set(room.dirt) if clean else set()
    report = {"detected": sorted(room.dirt), "unreachable": sorted(todo - set(reach)),
              "no_battery": [], "order": []}
    todo &= set(reach)
    plan = []
    while todo:
        parent = bfs(room, pos)
        # parent keeps BFS discovery order, so the first dirty cell is the nearest
        target = next(cell for cell in parent if cell in todo)
        path = path_to(parent, target)
        if room.use_battery:
            back = path_to(bfs(room, target), room.dock)
            need = None
            if back is not None:
                need = (len(path) + len(back)) * MOVE_COST + CLEAN_COST
            if need is None or need > battery:
                home = path_to(parent, room.dock)
                if home is not None and len(home) * MOVE_COST <= battery and (home or battery < FULL):
                    plan += [("RETURN_TO_DOCK", cell, room.dock) for cell in home]
                    plan.append(("CHARGE", room.dock, room.dock))
                    pos, battery = room.dock, FULL
                else:
                    report["no_battery"].append(target)
                    todo.remove(target)
                continue
            battery -= len(path) * MOVE_COST + CLEAN_COST
        plan += [("MOVE", cell, target) for cell in path]
        plan.append(("CLEAN", target, target))
        report["order"].append(target)
        todo.remove(target)
        pos = target
    if go_home and (plan or pos != room.dock):
        home = path_to(bfs(room, pos), room.dock)
        if home is None or (room.use_battery and len(home) * MOVE_COST > battery):
            room.error = "No safe route back to the dock."
        elif home:
            plan += [("RETURN_TO_DOCK", cell, room.dock) for cell in home]
            plan.append(("CHARGE", room.dock, room.dock))
    room.plan, room.report = plan, report
    if plan:
        room.status = "Planning"


def dependencies(order):
    """Partial order: each task needs Reach before Clean; tasks do not depend on each other."""
    edges = []
    for number, cell in enumerate(order, 1):
        reach, clean = f"Reach {number} {cell}", f"Clean {number} {cell}"
        edges += [("Start", reach), (reach, clean), (clean, "Goal")]
    return edges
