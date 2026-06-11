"""
fetch_players.py
----------------
Fetches real World Cup 2026 squad data from API-Football (free tier).
Run this ONCE before the tournament starts to get real player names.

Setup: Get your free API key at https://www.api-football.com (100 calls/day free)
Usage: python fetch_players.py --api_key YOUR_KEY_HERE
"""

import requests
import pandas as pd
import argparse
import time
import os

# FIFA World Cup 2026 constants on API-Football
LEAGUE_ID = 1       # FIFA World Cup
SEASON    = 2026
BASE_URL  = "https://v3.football.api-sports.io"

# Teams we want to fetch squads for (top fantasy-relevant nations)
TOP_TEAMS = {
    "France": 2,
    "Brazil": 6,
    "England": 10,
    "Argentina": 26,
    "Spain": 9,
    "Germany": 25,
    "Portugal": 27,
    "Netherlands": 1118,
    "Belgium": 1,
    "Uruguay": 16,
    "Morocco": 5,
    "USA": 2415,
}

# Default price and form by position (used until fantasy prices are known)
DEFAULT_PRICE = {"Attacker": 8.0, "Midfielder": 7.5, "Defender": 6.0, "Goalkeeper": 5.5}
DEFAULT_FORM  = {"Attacker": 7.0, "Midfielder": 7.0, "Defender": 6.5, "Goalkeeper": 6.5}

POSITION_MAP = {
    "Attacker":   "FWD",
    "Midfielder": "MID",
    "Defender":   "DEF",
    "Goalkeeper": "GKP",
}


def get_headers(api_key):
    return {
        "x-apisports-key": api_key,
        "x-apisports-host": "v3.football.api-sports.io"
    }


def fetch_squad(team_id, team_name, api_key):
    """Fetch the squad for a given team from API-Football."""
    url = f"{BASE_URL}/players/squads"
    params = {"team": team_id}
    resp = requests.get(url, headers=get_headers(api_key), params=params, timeout=10)

    if resp.status_code != 200:
        print(f"  ⚠️  HTTP {resp.status_code} for {team_name}")
        return []

    data = resp.json()
    if not data.get("response"):
        print(f"  ⚠️  No data returned for {team_name}")
        return []

    players = []
    for player in data["response"][0]["players"]:
        pos_raw = player.get("position", "Midfielder")
        pos     = POSITION_MAP.get(pos_raw, "MID")
        players.append({
            "name":             player["name"],
            "country":          team_name,
            "position":         pos,
            "price":            DEFAULT_PRICE.get(pos_raw, 7.0),
            "form":             DEFAULT_FORM.get(pos_raw, 7.0),
            "goals":            0,
            "assists":          0,
            "clean_sheets":     0,
            "expected_minutes": 90 if pos in ("GKP", "DEF") else 80,
            "injury_status":    "fit",
        })
    return players


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api_key", required=True, help="Your API-Football key")
    parser.add_argument("--output",  default="data/players.csv")
    args = parser.parse_args()

    all_players = []
    print("🔄 Fetching squads from API-Football...\n")

    for team_name, team_id in TOP_TEAMS.items():
        print(f"  Fetching {team_name}...", end=" ")
        players = fetch_squad(team_id, team_name, args.api_key)
        all_players.extend(players)
        print(f"✅ {len(players)} players")
        time.sleep(0.5)   # be polite to the free API

    df = pd.DataFrame(all_players)
    os.makedirs("data", exist_ok=True)
    df.to_csv(args.output, index=False)

    print(f"\n✅ Saved {len(df)} players to {args.output}")
    print("\n📌 Next step: Open data/players.csv and fill in the 'price' column")
    print("   from the official FIFA Fantasy site: https://play.fifa.com/fantasy")


if __name__ == "__main__":
    main()
