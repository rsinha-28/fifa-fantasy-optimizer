# ⚽ FIFA World Cup 2026 Fantasy Squad Optimizer

A Streamlit app that recommends the best 15-player fantasy football squad 
within your budget using constrained optimization (PuLP).

---

## 🚀 Quick Start (Step by Step)

### Step 1 — Set up the environment (Anaconda Prompt)
```bash
conda create -n fifa-optimizer python=3.10 -y
conda activate fifa-optimizer
pip install -r requirements.txt
```

### Step 2 — Test it immediately (sample data included)
```bash
streamlit run app.py
```
The app will open in your browser at http://localhost:8501

---

## 📡 Optional: Get Real Player Data

The file `data/players.csv` already has ~50 real players as sample data.
To get a full squad list from the API:

1. Sign up free at https://www.api-football.com (100 calls/day)
2. Copy your API key
3. Run:
```bash
python fetch_players.py --api_key YOUR_KEY_HERE
```
4. Open `data/players.csv` and fill in the `price` column from:
   https://play.fifa.com/fantasy

---

## 📁 Project Structure

```
fifa-optimizer/
├── data/
│   └── players.csv          ← Player data (edit prices here!)
├── fetch_players.py         ← Pulls real squad data from API-Football
├── optimizer.py             ← PuLP optimization logic
├── app.py                   ← Streamlit UI
├── requirements.txt         ← Python dependencies
└── README.md
```

---

## ⚙️ How the Optimizer Works

It's a **constrained optimization problem** — like packing the best items 
in a bag without going over the weight limit.

**Constraints:**
- Budget ≤ $100M
- Squad = 15 players (11 starters + 4 subs)
- Positions: 2 GKP, 5 DEF, 5 MID, 3 FWD
- Max 3 players per country
- Valid formation (e.g. 4-3-3, 4-4-2, 3-5-2)

**Scoring model (estimated points):**
- Goal: 4 pts (FWD/MID), 6 pts (DEF/GKP)
- Assist: 3 pts
- Clean sheet: 4 pts (DEF/GKP), 1 pt (MID)
- Playing ~90 mins: 2 pts
- Form bonus: form score × 0.5

---

## 📊 Updating During the Tournament

After each matchday, update `data/players.csv`:
- Update `goals`, `assists`, `clean_sheets` columns
- Change `injury_status` to `doubt` or `injured` for players who got hurt
- Update `form` scores based on performance

The optimizer will automatically recalculate recommended squads.

---

## 🌐 Deploy to Streamlit Cloud

1. Push this folder to a GitHub repo
2. Go to https://share.streamlit.io
3. Connect your repo and set `app.py` as the main file
4. Deploy!
