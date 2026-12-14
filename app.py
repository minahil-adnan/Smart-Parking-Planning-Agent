import os, subprocess, sys
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from parking_agent import RULES, HERE, Vehicle, plan, alternatives, show
from mmc_map import load_world

st.set_page_config(page_title="MMC Smart Parking", layout="wide")
ss = st.session_state

def reset():
    ss.world, ss.real = load_world()
    ss.here, ss.plan, ss.log, ss.done, ss.path = ss.world.entrance, None, [], None, [ss.world.entrance]

if "world" not in ss:
    reset()
w = ss.world

def replan(v):
    old = show(ss.plan["actions"]) if ss.plan else None
    ss.plan = plan(w, v, start=ss.here)
    new = show(ss.plan["actions"]) if ss.plan else "NO VALID PLAN"
    ss.log.append(f"Old plan: {old}" if old else "First plan")
    ss.log.append(f"Plan from {ss.here}: {new}")

def draw():
    fig, ax = plt.subplots(figsize=(9, 6))
    for a, b, one in w.roads:
        (x1, y1), (x2, y2) = w.nodes[a], w.nodes[b]
        blocked = frozenset((a, b)) in w.blocked
        ax.plot([x1, x2], [y1, y2], "--" if blocked else "-", color="black" if blocked else "#b8c2cc", lw=2, zorder=1)
    route = ss.path + [a[2] for a in (ss.plan["actions"] if ss.plan else []) if a[0] == "drive"]
    ax.plot(*zip(*[w.nodes[n] for n in route]), color="#1565c0", lw=4, zorder=2)
    for sid, s in w.slots.items():
        x, y = w.nodes[s["node"]]
        color = "#c62828" if sid in w.occupied else "#f9a825" if s["reserved"] else "#2e7d32"
        ax.scatter(x, y, s=150, color=color, zorder=3)
        ax.annotate(sid, (x, y), xytext=(6, -12 if sid == "S10" else 6), textcoords="offset points")
    for name, (x, y) in w.destinations.items():
        ax.scatter(x, y, marker="s", color="#6a1b9a", zorder=3)
        ax.annotate(name, (x, y), color="#6a1b9a")
    ax.scatter(*w.nodes[w.entrance], marker="^", s=200, color="black", zorder=4)
    ax.annotate("Entrance", w.nodes[w.entrance], xytext=(0, -16), textcoords="offset points")
    ax.scatter(*w.nodes[ss.here], marker="*", s=350, color="#00b8d4", zorder=5)
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xlabel("metres east"); ax.set_ylabel("metres north")
    return fig

st.title("Smart Parking Planning Agent")
st.write("MMC General Hospital, Peshawar")
if not ss.real:
    st.warning("Showing a SAMPLE map. Put mmc_parking_roads.geojson in the dataset folder, then press Reset.")

home, rules, tests, data = st.tabs(["Home", "Rules", "Tests", "Dataset"])
with home:
    c1, c2, c3 = st.columns(3)
    kind = c1.selectbox("Vehicle", ["car", "motorcycle", "ev"])
    permits = c2.multiselect("Permits", ["staff", "accessible"])
    dest = c3.selectbox("Destination", list(w.destinations))
    v = Vehicle(kind, frozenset(permits), dest)
    if ss.get("vehicle") != v:            # new inputs start a new trip
        if "vehicle" in ss:
            reset(); w = ss.world
        ss.vehicle = v

    b1, b2, b3 = st.columns(3)
    if b1.button("Plan route", type="primary", disabled=bool(ss.done)):
        replan(v)
    if b2.button("Next step", disabled=not ss.plan or bool(ss.done)):
        act = ss.plan["actions"].pop(0)
        ss.log.append("Action: " + show([act]))
        if act[0] == "park":
            ss.done = act[1]; w.occupied.add(act[1]); ss.plan = None
        else:
            ss.here = act[2]; ss.path.append(act[2])
        st.rerun()
    if b3.button("Reset"):
        reset(); st.rerun()

    e1, e2 = st.columns(2)
    ahead = [f"{a[1]}-{a[2]}" for a in (ss.plan["actions"] if ss.plan else []) if a[0] == "drive"]
    road = e1.selectbox("Road on the route", ahead)
    if e1.button("Block this road", disabled=not ahead):
        w.block(*road.split("-")); ss.log.append(f"EVENT: road {road} blocked"); replan(v); st.rerun()
    slot = e2.selectbox("Parking slot", [s for s in w.slots if s not in w.occupied])
    if e2.button("Mark slot occupied", disabled=bool(ss.done) or slot is None):
        w.occupied.add(slot); ss.log.append(f"EVENT: {slot} occupied")
        if ss.plan:
            replan(v)
        st.rerun()

    if ss.done:
        st.success(f"Goal reached: parked in {ss.done}")
    elif ss.plan:
        st.info(f"Target {ss.plan['slot']} | cost {ss.plan['cost']} | {show(ss.plan['actions'])}")
    elif ss.log:
        st.error("No valid parking space is reachable. Press Reset to start again.")

    left, right = st.columns([3, 2])
    fig = draw(); left.pyplot(fig); plt.close(fig)
    left.caption("Green free, yellow reserved, red occupied, blue route, star = vehicle, dashed = blocked")
    right.subheader("State")
    right.write({"at": ss.here, "parked": ss.done, "blocked": [sorted(x) for x in w.blocked], "occupied": sorted(w.occupied)})
    right.write("Goal: parked in a free slot that matches the vehicle and permits.")

    st.subheader("Alternative and rejected slots")
    rows = [{"Slot": s, "Cost": p["cost"] if p else None, "Status": why or "valid"}
            for s, p, why in alternatives(w, v, ss.here)]
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.subheader("Log")
    st.code("\n".join(ss.log) or "Press Plan route to begin.")
    st.download_button("Download log", "\n".join(ss.log), "parking_log.txt")

with rules:
    st.table(pd.DataFrame(RULES.items(), columns=["ID", "Rule"]))
    st.markdown("**drive(x,y)**: needs at(x), an open road x to y. Effect: at(y), not at(x).\n\n"
                "**park(s)**: needs at(node of s), s free and suitable. Effect: parked(s), occupied(s).")
with tests:
    st.write("The tests use the fixed sample map (map.json), so expected results stay the same.")
    if st.button("Run test cases"):
        r = subprocess.run([sys.executable, "test_parking.py"], cwd=HERE, capture_output=True, text=True)
        st.code(r.stderr)
with data:
    st.write("Source: OpenStreetMap contributors, via Overpass Turbo." if ss.real else "Current map: hand-made sample.")
    st.write("Assumed, not from OSM: parking slots, their types and reservations, and destination positions.")
    st.write(f"Road points: {len(w.nodes)}, road segments: {len(w.roads)}")
    st.dataframe(pd.DataFrame([{"Slot": k, **s} for k, s in w.slots.items()]), hide_index=True)
    st.write("Scenario table (sample map)")
    st.dataframe(pd.read_csv(os.path.join(HERE, "scenarios.csv")), hide_index=True)
