"""AutoClean AI dashboard."""
import random
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from environment import Room, FURNITURE, FULL
from planner import make_plan, dependencies

st.set_page_config(page_title="AutoClean AI", layout="wide")
board = components.declare_component("board", path=str(Path(__file__).parent / "assets" / "board"))
if "room" not in st.session_state:
    st.session_state.room = Room()
    st.session_state.last_click = 0
    st.session_state.picked = None
room = st.session_state.room

COLORS = {"Sofa": "#3f7f93", "Bed": "#5b6fa8", "Dining table": "#80492a", "Chair": "#a56a3a",
          "Wardrobe": "#5d3b2c", "Bookshelf": "#6e4a2f", "Coffee table": "#b98552",
          "Carpet": "#9a4f55", "Cabinet": "#71808c", "Plant": "#a4553a", "Wall": "#d5d8dc"}


def rect(x, y, w, h, fill, radius=3, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" {extra}/>'


def circle(x, y, r, fill):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'


def furniture(item, p):
    kind, r, c, h, w = item
    x, y, w, h = c * p + 1, r * p + 1, w * p - 2, h * p - 2
    s = rect(x, y, w, h, COLORS[kind], 5, 'stroke="#2b1d12"')
    if kind == "Sofa":
        s += rect(x + 4, y + 4, w - 8, h * .3, "#2d5f70")
        for i in range(3):
            s += rect(x + 5 + i * (w - 10) / 3, y + h * .42, (w - 10) / 3 - 2, h * .5, "#5a9db0", 6)
    elif kind == "Bed":
        s += rect(x + 5, y + 5, w - 10, h * .2, "#f1efe8", 7) + rect(x + 3, y + h * .34, w - 6, h * .63, "#8fa3d6")
    elif kind == "Carpet":
        s += rect(x + 6, y + 6, w - 12, h - 12, "none", 3, 'stroke="#e6c28f" stroke-width="3" stroke-dasharray="7 4"')
    elif kind == "Plant":
        for dx, dy in ((.3, .35), (.7, .35), (.5, .7), (.5, .4)):
            s += circle(x + w * dx, y + h * dy, p * .27, "#3f9a55")
    elif kind == "Chair":
        s += rect(x + 2, y + 2, w - 4, h * .22, "#5d3b2c")
    elif kind == "Bookshelf":
        for i in range(int(max(w, h) // 6)):
            color = ["#d9a441", "#4f8fba", "#b4534b", "#6aa37b"][i % 4]
            if w >= h:
                s += rect(x + 3 + i * 6, y + 3, 4, h - 6, color, 1)
            else:
                s += rect(x + 3, y + 3 + i * 6, w - 6, 4, color, 1)
    elif kind in ("Wardrobe", "Cabinet"):
        s += rect(x + 4, y + 4, w / 2 - 5, h - 8, "none", 2, 'stroke="#d8c3a5"')
        s += rect(x + w / 2 + 1, y + 4, w / 2 - 5, h - 8, "none", 2, 'stroke="#d8c3a5"')
        s += circle(x + w / 2 - 4, y + h / 2, 2, "#f1d37a") + circle(x + w / 2 + 4, y + h / 2, 2, "#f1d37a")
    elif kind != "Wall":
        s += rect(x + 5, y + 5, w - 10, h - 10, "none", 6, 'stroke="#e0b98a" stroke-width="2"')
    return s + f"<title>{kind}</title>"



def draw(p):
    n = room.size * p
    s = (
        f'<svg width="{n + 16}" height="{n + 16}">'
        f'<defs><pattern id="wood" width="{p * 4}" height="{p}" '
        f'patternUnits="userSpaceOnUse">'
        f'{rect(0, 0, p * 4, p, "#c99a66", 0)}'
        f'<path d="M0 0H{p * 4}M{p * 2} 0V{p}" '
        f'stroke="#a87945"/></pattern></defs>'
        f'{rect(0, 0, n + 16, n + 16, "#46515d")}'
        f'<g transform="translate(8,8)">'
        f'{rect(0, 0, n, n, "url(#wood)", 0)}'
    )

    # Previously travelled route
    for r, c in room.trail:
        s += rect(c * p, r * p, p, p, "#4fd1a5", 0, 'opacity=".28"')

    # Furniture
    for item in sorted(room.items, key=lambda i: i[0] != "Carpet"):
        s += f"<g>{furniture(item, p)}</g>"

    # Charging dock
    r, c = room.dock
    s += rect(
        c * p + 1, r * p + 1, p - 2, p - 2,
        "#173b32", 4, 'stroke="#4fd1a5" stroke-width="3"'
    )

    # Planned route
    ahead = [room.robot] + [step[1] for step in room.plan[room.index:]]
    points = " ".join(
        f"{c * p + p / 2},{r * p + p / 2}"
        for r, c in ahead
    )
    s += (
        f'<polyline points="{points}" fill="none" '
        f'stroke="#1668d6" stroke-width="3" '
        f'stroke-dasharray="6 4" opacity=".8"/>'
    )

    # Dirt particles
    for r, c in room.dirt:
        rng = random.Random(r * 100 + c)
        for i in range(7):
            s += circle(
                (c + rng.uniform(.15, .85)) * p,
                (r + rng.uniform(.15, .85)) * p,
                rng.uniform(.06, .13) * p,
                "#3b2a1a"
            )

    # Robot - outside the dirt loop
    r, c = room.robot
    x, y = c * p + p / 2, r * p + p / 2

    for direction in (-1, 1):
        bx, by = x + direction * p * .4, y - p * .34
        s += (
            f'<path d="M{bx - p * .18} {by}h{p * .36}'
            f'M{bx} {by - p * .18}v{p * .36}" '
            f'stroke="#111" stroke-width="2"/>'
        )

    s += circle(x, y, p * .46, "#2b333d")
    s += (
        f'<path d="M{x - p * .38} {y}a{p * .38} {p * .38} '
        f'0 0 1 {p * .76} 0" fill="none" '
        f'stroke="#4fd1a5" stroke-width="{p * .1}"/>'
    )
    s += circle(x, y, p * .18, "#dfe6ee")
    s += circle(x, y, p * .07, "#4aa3ff")
    s += rect(x - p * .18, y + p * .24, p * .36, p * .09, "#8a96a3", 1)

    return s + "</g></svg>"



# ---------- Editor ----------
side = st.sidebar
side.header("Environment editor")
tool = side.selectbox("Tool (click the room)", ["Add / remove dirt", "Remove furniture", "Move furniture"] + list(FURNITURE))
rotate = side.checkbox("Rotate furniture when placing")
zoom = side.slider("Zoom (cell size)", 16, 40, 24)
speed = side.slider("Seconds per action", 0.05, 1.0, 0.15)
use_battery = side.checkbox("Battery management", value=room.use_battery)
if use_battery != room.use_battery:
    room.use_battery = use_battery
    room.invalidate()
count = side.number_input("Random dirt amount", 1, 200, 20)
if side.button("Generate Random Dirt"):
    room.random_dirt(count)
    room.invalidate()
if side.button("Clear All Dirt"):
    room.dirt = set()
    room.invalidate()
if side.button("Generate Random Room"):
    room.random_layout()
size = side.number_input("Room size", 10, 40, room.size)
if side.button("Resize Room"):
    room.resize(size)
    side.caption("Furniture that no longer fits was removed.")
if side.button("Reset Environment"):
    st.session_state.room = Room()
    st.rerun()

# ---------- Simulation controls ----------
st.title("AutoClean AI")
st.write("**An Autonomous Goal-Based Robotic Cleaning Agent.** It senses the room, plans with BFS and cleans every reachable dirty tile.")
names = ["Generate Cleaning Plan", "Start Cleaning", "Pause", "Resume", "Next Step", "Execute All",
         "Reset Simulation", "Return to Charging Dock"]
clicked = {}
columns = st.columns(4)
for i, name in enumerate(names):
    clicked[name] = columns[i % 4].button(name)

finished = room.index >= len(room.plan)
if clicked["Generate Cleaning Plan"]:
    make_plan(room)
elif clicked["Start Cleaning"]:
    if finished:
        make_plan(room)
    room.running = bool(room.plan)
elif clicked["Pause"] and room.running:
    room.running, room.status = False, "Paused"
elif clicked["Resume"] and room.index < len(room.plan):
    room.running, room.status = True, "Moving"
elif clicked["Next Step"]:
    if finished:
        make_plan(room)
    room.running = False
    room.step()
elif clicked["Execute All"]:
    if finished:
        make_plan(room)
    while room.step():
        pass
elif clicked["Reset Simulation"]:
    room.reset_run()
elif clicked["Return to Charging Dock"]:
    make_plan(room, clean=False)
    room.running = bool(room.plan)

# ---------- Metrics and room ----------
total = len(room.dirt) + len(room.cleaned)
progress = len(room.cleaned) / total if total else 0.0
values = [("Robot status", room.status), ("Room", f"{room.size} x {room.size}"),
          ("Dirty locations", total), ("Cleaned", len(room.cleaned)), ("Remaining", len(room.dirt)),
          ("Progress", f"{progress:.0%}"), ("Battery", f"{room.battery / FULL:.0%}"), ("Moves", room.moves)]
columns = st.columns(4)
for i, (label, value) in enumerate(values):
    columns[i % 4].metric(label, value)
st.progress(progress)
if room.error:
    st.error(room.error)
if total == 0:
    st.info("No dirt yet. Choose 'Add / remove dirt' and click or drag on the floor.")

event = board(svg=draw(zoom), size=room.size, px=zoom, key="board", default=None)
if event and event["id"] != st.session_state.last_click:
    st.session_state.last_click = event["id"]
    cells = [tuple(cell) for cell in event["cells"]]
    first = cells[0]
    message = ""
    if tool == "Add / remove dirt":
        adding = first not in room.dirt
        for cell in cells:
            if not adding:
                room.dirt.discard(cell)
            elif room.free(cell):
                room.dirt.add(cell)
                room.cleaned.discard(cell)
            else:
                message = "Dirt cannot be placed inside furniture or walls."
    elif tool == "Remove furniture":
        item = room.item_at(first)
        if item:
            room.items.remove(item)
        else:
            message = "There is no furniture on that tile."
    elif tool == "Move furniture":
        picked = st.session_state.picked
        if picked in room.items:
            room.items.remove(picked)
            kind, r, c, h, w = picked
            if not room.place(kind, first[0], first[1], (h, w) != FURNITURE[kind]):
                room.items.append(picked)
                message = "It does not fit there."
            st.session_state.picked = None
        else:
            st.session_state.picked = room.item_at(first)
            st.toast("Now click the new top-left tile.")
    elif not room.place(tool, first[0], first[1], rotate):
        message = "Invalid placement: outside the room or overlapping."
    room.invalidate()
    room.error = message
    st.rerun()

# ---------- AI planning and execution ----------
current = room.plan[room.index] if room.index < len(room.plan) else None
plan_tab, run_tab, logic_tab, report_tab = st.tabs(["AI planning", "Execution monitor", "Logical inference", "Final report"])
with plan_tab:
    st.write(f"**Initial state:** robot {room.robot}, dock {room.dock}, battery {room.battery}/{FULL}, "
             f"{len(room.blocked())} obstacle tiles, {len(room.dirt)} dirty tiles.")
    st.write("**Goal state:** every reachable dirty tile is clean and the robot is back on the dock.")
    with st.expander("Furniture and obstacle positions (type, row, column, height, width)"):
        st.write(room.items)
    if room.report:
        rep = room.report
        st.write("**Detected dirt:**", str(rep["detected"]))
        st.write("**Reachable:**", str(sorted(set(rep["detected"]) - set(rep["unreachable"]))))
        st.write("**Unreachable:**", str(rep["unreachable"]))
        st.write("**Skipped for low battery:**", str(rep["no_battery"]))
        st.write("**Selected target:**", str(current[2]) if current else "None")
        st.write("**Action sequence**")
        st.dataframe([{"#": i + 1, "Action": a, "Tile": str(cell), "Done": i < room.index}
                      for i, (a, cell, t) in enumerate(room.plan)], height=250)
        st.write("**Task dependencies (partial order)**")
        st.caption("Each Reach must come before its Clean. Separate tasks are independent, so any order "
                   "between them is valid. BFS distance picks one such order. Battery limits can add charging trips.")
        dot = "digraph { rankdir=LR; "
        for a, b in dependencies(rep["order"][:8]):
            dot += f'"{a}" -> "{b}"; '
        st.graphviz_chart(dot + "}")
        if len(rep["order"]) > 8:
            st.caption("Graph shows the first 8 tasks.")
    else:
        st.info("Press Generate Cleaning Plan.")
with run_tab:
    st.write(f"**Current action:** {current[0] + ' ' + str(current[1]) if current else 'None'} (next to run)")
    st.write(f"**Position:** {room.robot}  |  **Target:** {current[2] if current else 'None'}  |  "
             f"**Step:** {room.index} of {len(room.plan)}  |  **Battery:** {room.battery}/{FULL}")
    st.code("\n".join(reversed(room.log[-100:])) or "No actions yet.")
with logic_tab:
    a, b, c = st.columns(3)
    action = a.selectbox("Action", ["MOVE", "CLEAN", "RETURN_TO_DOCK", "CHARGE"])
    row = b.number_input("Row", -1, 40, room.robot[0])
    col = c.number_input("Column", -1, 40, room.robot[1])
    conditions, effects = room.check(action, (row, col))
    for text, ok in conditions:
        st.write(f"{'PASS' if ok else 'FAIL'}: {text}")
    st.write(f"**Effects if valid:** {effects}")
    st.caption("RETURN_TO_DOCK is planned with BFS and checked one tile at a time, like MOVE.")
    if st.button("Try this action"):
        room.invalidate()
        if room.apply(action, (row, col)):
            st.success(f"Done. Robot {room.robot}, battery {room.battery}, dirt left {len(room.dirt)}. Press a control to refresh the room.")
        else:
            st.error(room.error)
with report_tab:
    if room.report and finished:
        stuck = len(room.report["unreachable"])
        low = len(room.report["no_battery"])
        if not room.dirt:
            st.success("Goal achieved: all dirt is clean.")
        else:
            st.warning(f"Incomplete: {len(room.dirt)} dirty, {stuck} unreachable, {low} skipped for low battery.")
        blocked = room.blocked()
        skirted = set()
        for r, c in room.trail:
            for cell in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if cell in blocked:
                    skirted.add(cell)
        st.table({"Result": {"Detected": str(total), "Cleaned": str(len(room.cleaned)),
                             "Remaining": str(len(room.dirt)), "Unreachable": str(stuck),
                             "Movements": str(room.moves), "Obstacle tiles driven past": str(len(skirted)),
                             "Progress": f"{progress:.0%}",
                             "Returned to dock": "Yes" if room.robot == room.dock else "No"}})
    else:
        st.info("The report appears when a plan has finished.")

if room.running:
    time.sleep(speed)
    if room.running:  # check again: Pause may have been clicked during the wait
        room.step()
        st.rerun()