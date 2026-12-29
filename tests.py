from streamlit.testing.v1 import AppTest
from environment import Room
from planner import bfs, path_to, make_plan


def empty(size=25):
    room = Room(size)
    room.items = []
    return room


room = empty()
assert len(path_to(bfs(room, (0, 0)), (5, 5))) == 10                      # 1
room.items = [("Wall", 0, 2, 5, 1)]
path = path_to(bfs(room, (0, 0)), (0, 4))
assert len(path) > 4 and not set(path) & room.blocked()                   # 2
room.items = [("Wall", 0, 2, 25, 1)]
assert path_to(bfs(room, (0, 0)), (0, 4)) is None                         # 3
room.robot = (0, 1)
assert not room.apply("MOVE", (0, 2))                                     # 4
room.robot = (0, 0)
assert not room.apply("MOVE", (-1, 0))                                    # 5
room.dirt = {(0, 0)}
assert room.apply("CLEAN", (0, 0)) and not room.dirt                      # 6

room = Room()
room.random_dirt(20)
make_plan(room)
assert room.plan                                                          # 7
assert room.step() and room.index == 1                                    # 10
while room.step():                                                        # 8, 11
    pass
assert not room.dirt and room.robot == room.dock and not room.error        # 14

room = empty(40)
room.random_dirt(200)
make_plan(room)
while room.step():
    pass
assert not room.dirt and room.battery >= 0                                # 12 (with recharging)
room.random_dirt(3)
make_plan(room)
room.resize(30)
assert not room.plan                                                      # 13

app = AppTest.from_file("app.py", default_timeout=60).run()
app.session_state.room.random_dirt(5)


def press(name):
    next(b for b in app.button if b.label == name).click().run()
    assert not app.exception, app.exception
    return app.session_state.room


assert press("Generate Cleaning Plan").plan
assert press("Next Step").index == 1
press("Reset Simulation")
assert not press("Execute All").dirt
press("Reset Simulation")
assert not press("Start Cleaning").dirt                                   # animated run
press("Pause")
press("Resume")
press("Return to Charging Dock")
for name in ["Generate Random Dirt", "Clear All Dirt", "Generate Random Room", "Resize Room", "Reset Environment"]:
    press(name)
room = press("Generate Random Dirt")                                      # 9: pause/resume mid-plan
make_plan(room)
room.step()
room.running, room.status = False, "Paused"
press("Resume")
assert not app.session_state.room.dirt
print("All tests passed")
