"""
app.py
------
Streamlit UI for the FIFA World Cup 2026 Fantasy Squad Optimizer.
Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
from optimizer import optimize_squad

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FIFA 2026 Fantasy Optimizer",
    page_icon="⚽",
    layout="wide"
)

# ── Header ────────────────────────────────────────────────────────────────────
st.title("⚽ FIFA World Cup 2026 Fantasy Optimizer")
st.caption("Pick the best 15-player squad within your budget using smart optimization.")

st.divider()

# ── Sidebar controls ──────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Squad Settings")

    budget = st.slider("💰 Budget ($M)", min_value=80.0, max_value=105.0,
                       value=100.0, step=0.5)

    st.subheader("Formation (Starting 11)")
    formation_label = st.selectbox("Choose Formation", [
        "4-3-3", "4-4-2", "3-5-2", "4-5-1", "3-4-3"
    ])
    formation_map = {
        "4-3-3": (4, 3, 3),
        "4-4-2": (4, 4, 2),
        "3-5-2": (3, 5, 2),
        "4-5-1": (4, 5, 1),
        "3-4-3": (3, 4, 3),
    }
    formation = formation_map[formation_label]

    exclude_injured = st.toggle("Exclude injured players", value=True)

    st.divider()
    st.subheader("🔍 Filter by Country")
    df_all = pd.read_csv("data/players.csv")
    all_countries = sorted(df_all["country"].unique().tolist())
    selected_countries = st.multiselect(
        "Only include these countries (leave blank = all)",
        options=all_countries
    )

    run_btn = st.button("🚀 Optimize My Squad!", use_container_width=True, type="primary")

# ── Main content ──────────────────────────────────────────────────────────────
if run_btn:
    # Apply country filter by temporarily modifying a filtered CSV
    df_filtered = df_all.copy()
    if selected_countries:
        df_filtered = df_filtered[df_filtered["country"].isin(selected_countries)]
        if len(df_filtered) < 20:
            st.error("Not enough players with current filters. Please select more countries.")
            st.stop()
        df_filtered.to_csv("data/players_filtered.csv", index=False)
        csv_path = "data/players_filtered.csv"
    else:
        csv_path = "data/players.csv"

    with st.spinner("🔄 Running optimizer..."):
        result = optimize_squad(csv_path, budget=budget, formation=formation,
                                exclude_injured=exclude_injured)

    if "error" in result:
        st.error(f"Optimization failed: {result['error']}")
    else:
        # ── Summary metrics ──────────────────────────────────────────────────
        col1, col2, col3 = st.columns(3)
        col1.metric("💰 Total Cost", f"${result['total_cost']}M",
                    delta=f"${round(budget - result['total_cost'], 1)}M remaining")
        col2.metric("📈 Est. Points", result["total_points"])
        col3.metric("🧩 Formation", result["formation"])

        st.divider()

        # ── Starters ─────────────────────────────────────────────────────────
        st.subheader("🟢 Starting XI")
        starters = result["starters"].copy()
        starters["price"] = starters["price"].apply(lambda x: f"${x}M")
        starters["form"]  = starters["form"].apply(lambda x: f"{x}/10")
        starters["expected_points"] = starters["expected_points"].apply(lambda x: f"{x} pts")
        starters = starters.rename(columns={
            "name": "Player", "country": "Country", "position": "Pos",
            "price": "Price", "form": "Form",
            "goals": "Goals", "assists": "Assists",
            "expected_points": "Est. Points"
        })
        display_cols = ["Player", "Country", "Pos", "Price", "Form",
                        "Goals", "Assists", "Est. Points"]

        # Colour rows by position
        def colour_pos(val):
            colours = {"GKP": "#FFC300", "DEF": "#28B463", "MID": "#2E86C1", "FWD": "#E74C3C"}
            return f"background-color: {colours.get(val, 'white')}; color: white; font-weight: bold"

        styled = starters[display_cols].style.map(colour_pos, subset=["Pos"])
        st.dataframe(styled, use_container_width=True, hide_index=True)

        # ── Subs ─────────────────────────────────────────────────────────────
        st.subheader("🔵 Substitutes")
        subs = result["subs"].copy()
        subs["price"] = subs["price"].apply(lambda x: f"${x}M")
        subs = subs.rename(columns={
            "name": "Player", "country": "Country", "position": "Pos",
            "price": "Price", "form": "Form",
            "goals": "Goals", "assists": "Assists"
        })
        st.dataframe(subs[["Player", "Country", "Pos", "Price", "Form",
                            "Goals", "Assists"]],
                     use_container_width=True, hide_index=True)

        st.divider()

        # ── Country breakdown ─────────────────────────────────────────────────
        st.subheader("🌍 Country Breakdown")
        all_selected = pd.concat([result["starters"], result["subs"]])
        country_counts = all_selected.groupby("country").size().reset_index(name="Players")
        st.bar_chart(country_counts.set_index("country"))

else:
    # Landing state
    st.info("👈 Configure your settings in the sidebar, then click **Optimize My Squad!**")

    st.subheader("📋 Current Player Pool")
    df_preview = pd.read_csv("data/players.csv")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Players", len(df_preview))
    col2.metric("Countries", df_preview["country"].nunique())
    col3.metric("Fit Players", len(df_preview[df_preview["injury_status"] == "fit"]))
    col4.metric("Avg Price", f"${df_preview['price'].mean():.1f}M")

    st.dataframe(df_preview.sort_values("form", ascending=False),
                 use_container_width=True, hide_index=True)
