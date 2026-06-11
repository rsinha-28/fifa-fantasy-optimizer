"""
optimizer.py
------------
FIFA World Cup 2026 Fantasy Squad Optimizer using PuLP.

Constraints:
  - Total squad: 15 players (11 starters + 4 subs)
  - Budget: $100M
  - Max 3 players from any one country
  - Positions in squad: 2 GKP, 4-6 DEF, 4-6 MID, 3-5 FWD (total = 15)
  - Starting 11: 1 GKP + valid formation (4-3-3 / 4-4-2 / 3-5-2 etc.)
  - Only 'fit' players selected by default

Scoring model (proxy for FIFA Fantasy points):
  - Goal scored: FWD/MID = 4 pts, DEF = 6 pts, GKP = 6 pts
  - Assist: 3 pts
  - Clean sheet: DEF/GKP = 4 pts, MID = 1 pt
  - Playing 90 mins: 2 pts
  - Form bonus: form score x 0.5
"""

import pandas as pd
import pulp

GOAL_PTS    = {"FWD": 4, "MID": 4, "DEF": 6, "GKP": 6}
ASSIST_PTS  = 3
CS_PTS      = {"FWD": 0, "MID": 1, "DEF": 4, "GKP": 4}
MINUTES_PTS = 2
FORM_WEIGHT = 0.5


def compute_expected_points(row):
    pos = row["position"]
    pts = (
        row["goals"]        * GOAL_PTS.get(pos, 4) +
        row["assists"]      * ASSIST_PTS +
        row["clean_sheets"] * CS_PTS.get(pos, 0) +
        (row["expected_minutes"] / 90) * MINUTES_PTS +
        row["form"] * FORM_WEIGHT
    )
    return round(pts, 2)


def optimize_squad(csv_path="data/players.csv",
                   budget=100.0,
                   formation=(4, 3, 3),
                   exclude_injured=True):
    df = pd.read_csv(csv_path)

    if exclude_injured:
        df = df[df["injury_status"] == "fit"].copy()

    df["expected_points"] = df.apply(compute_expected_points, axis=1)
    df = df.reset_index(drop=True)
    n = len(df)

    # Position index lists
    gkp_idx = df.index[df["position"] == "GKP"].tolist()
    def_idx = df.index[df["position"] == "DEF"].tolist()
    mid_idx = df.index[df["position"] == "MID"].tolist()
    fwd_idx = df.index[df["position"] == "FWD"].tolist()

    # Decision variables
    x = [pulp.LpVariable(f"squad_{i}", cat="Binary") for i in range(n)]
    s = [pulp.LpVariable(f"start_{i}", cat="Binary") for i in range(n)]

    prob = pulp.LpProblem("FIFA_Fantasy_Optimizer", pulp.LpMaximize)

    # Objective: maximise expected points of starting 11
    prob += pulp.lpSum(s[i] * df.loc[i, "expected_points"] for i in range(n))

    # Budget
    prob += pulp.lpSum(x[i] * df.loc[i, "price"] for i in range(n)) <= budget

    # Squad = 15, starters = 11
    prob += pulp.lpSum(x) == 15
    for i in range(n):
        prob += s[i] <= x[i]
    prob += pulp.lpSum(s) == 11

    # Squad position counts (flexible ranges so subs work for any formation)
    prob += pulp.lpSum(x[i] for i in gkp_idx) == 2
    prob += pulp.lpSum(x[i] for i in def_idx) >= 4
    prob += pulp.lpSum(x[i] for i in def_idx) <= 6
    prob += pulp.lpSum(x[i] for i in mid_idx) >= 4
    prob += pulp.lpSum(x[i] for i in mid_idx) <= 6
    prob += pulp.lpSum(x[i] for i in fwd_idx) >= 3
    prob += pulp.lpSum(x[i] for i in fwd_idx) <= 5

    # Starting 11 position counts (formation)
    n_def, n_mid, n_fwd = formation
    prob += pulp.lpSum(s[i] for i in gkp_idx) == 1
    prob += pulp.lpSum(s[i] for i in def_idx) == n_def
    prob += pulp.lpSum(s[i] for i in mid_idx) == n_mid
    prob += pulp.lpSum(s[i] for i in fwd_idx) == n_fwd

    # Max 3 players per country
    for country in df["country"].unique():
        idx = df.index[df["country"] == country].tolist()
        prob += pulp.lpSum(x[i] for i in idx) <= 3

    # Solve
    prob.solve(pulp.PULP_CBC_CMD(msg=0))

    if pulp.LpStatus[prob.status] != "Optimal":
        return {"error": f"Solver status: {pulp.LpStatus[prob.status]}"}

    squad_idx    = [i for i in range(n) if pulp.value(x[i]) == 1]
    starting_idx = [i for i in range(n) if pulp.value(s[i]) == 1]
    sub_idx      = [i for i in squad_idx if i not in starting_idx]

    starters = df.loc[starting_idx].copy()
    subs     = df.loc[sub_idx].copy()

    pos_order = {"GKP": 0, "DEF": 1, "MID": 2, "FWD": 3}
    starters["_order"] = starters["position"].map(pos_order)
    starters = starters.sort_values("_order").drop(columns="_order")
    subs["_order"] = subs["position"].map(pos_order)
    subs = subs.sort_values("_order").drop(columns="_order")

    return {
        "starters":     starters,
        "subs":         subs,
        "total_cost":   round(df.loc[squad_idx, "price"].sum(), 1),
        "total_points": round(starters["expected_points"].sum(), 2),
        "formation":    f"1-{n_def}-{n_mid}-{n_fwd}",
        "status":       "optimal",
    }


if __name__ == "__main__":
    result = optimize_squad()
    if "error" in result:
        print("❌", result["error"])
    else:
        print(f"\n✅ Optimal Squad Found!")
        print(f"   Formation : {result['formation']}")
        print(f"   Total Cost: ${result['total_cost']}M")
        print(f"   Est. Points: {result['total_points']}\n")
        cols = ["name", "country", "position", "price", "expected_points"]
        print("── STARTERS ──────────────────────────────────")
        print(result["starters"][cols].to_string(index=False))
        print("\n── SUBSTITUTES ───────────────────────────────")
        print(result["subs"][cols].to_string(index=False))
