# AutoClean AI - An Autonomous Goal-Based Robotic Cleaning Agent

University AI lab, Experiment 8: Automated Planning and Goal-Based Problem Solving.

## Overview and objectives
A simulated vacuum perceives a furnished room, identifies dirt as goals, plans, avoids obstacles and acts until the goal holds. The objectives are to demonstrate goal-based planning, BFS search, action preconditions/effects and partial ordering.

## Features
Room of 10-40 cells per side (default 25), 11 furniture/obstacle types, click and drag dirt painting, place/move/remove furniture, random room and dirt, animated and step execution, battery and dock, planning panel, precondition checker, final report.

## Stack and structure
Python 3.9+ and Streamlit.

    app.py          interface and SVG drawing
    planner.py      BFS, target selection, plan, dependencies
    environment.py  room state, preconditions, transitions
    assets/board/   small HTML/JS clickable room
    tests.py        core and control tests
    .streamlit/     dark theme

## Install and run (Windows PowerShell, inside the AutoClean-AI folder)

    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    streamlit run app.py

If activation is blocked: `Set-ExecutionPolicy -Scope Process RemoteSigned`. Run tests with `python tests.py`.

## How to use
1. In the sidebar keep "Add / remove dirt" and click or drag on the floor.
2. Press Generate Cleaning Plan and inspect the AI planning tab.
3. Press Start Cleaning (or Next Step / Execute All). Pause and Resume as needed.
4. Reset Simulation puts the robot back and restores the cleaned dirt.

For a demo of unreachable dirt, add dirt, then enclose it with walls.

## BFS
Breadth-first search explores tiles in order of distance using a queue, so the first path found to a tile is a shortest one. Obstacles are never entered. A tile missed by the search is unreachable.

## Goal-based planning
Initial state: robot, dock, obstacles, dirt, battery. Goal: no reachable dirt, robot at dock. The planner repeatedly picks the nearest reachable dirt, adds MOVE steps and a CLEAN, and updates its simulated state. With battery on, it first checks it can clean and still get home, otherwise it returns and charges. Nearest-first is greedy, so the total route is not always the shortest possible.

## Partial-order planning
Each task has one constraint, Reach before Clean. Different tasks are unordered with each other, so many linear orders are valid. The planner chooses one by distance. This represents the concept; it is not a general partial-order planner (no causal-link threat resolution).

## Logical preconditions and effects
Before every action its preconditions are tested; only if all hold are its effects applied, otherwise it is rejected with the failed condition.

| Action | Preconditions | Effects |
|---|---|---|
| MOVE | inside room, adjacent, not an obstacle, battery | position changes, -1 battery |
| CLEAN | on the tile, tile dirty, battery | dirt removed, -2 battery |
| RETURN_TO_DOCK | BFS route exists; each tile as MOVE | robot reaches dock |
| CHARGE | on the dock | battery full |

## Limitations
One robot (so the dock is never occupied by another), four-direction movement, carpet is drivable, animation is step-based and redraws each action, a furnished 40x40 room is best viewed with scrolling.
