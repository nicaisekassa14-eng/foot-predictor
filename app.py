import math
import streamlit as st

st.set_page_config(page_title="Foot Predictor", layout="centered")
st.title("Foot Predictor - Poisson")

mode = st.selectbox("Mode", ["Football", "eSoccer"])

default_home_xg = 1.5 if mode == "Football" else 2.2
default_away_xg = 1.1 if mode == "Football" else 1.8

home_team = st.text_input("Equipe domicile", "Equipe Domicile")
away_team = st.text_input("Equipe exterieur", "Equipe Exterieur")

col1, col2 = st.columns(2)
with col1:
    lambda_home = st.number_input(
        "Buts attendus domicile", min_value=0.1, max_value=8.0, value=default_home_xg, step=0.1
    )
with col2:
    lambda_away = st.number_input(
        "Buts attendus exterieur", min_value=0.1, max_value=8.0, value=default_away_xg, step=0.1
    )

def poisson_prob(k, lam):
    return (math.exp(-lam) * (lam ** k)) / math.factorial(k)

max_goals = 7
home_win = 0.0
draw = 0.0
away_win = 0.0

over_15 = 0.0
over_25 = 0.0
over_35 = 0.0
btts_yes = 0.0

scores = []

for h in range(max_goals):
    for a in range(max_goals):
        p = poisson_prob(h, lambda_home) * poisson_prob(a, lambda_away)
        scores.append((f"{h}-{a}", p))

        if h > a:
            home_win += p
        elif h == a:
            draw += p
        else:
            away_win += p

        total_goals = h + a
        if total_goals > 1:
            over_15 += p
        if total_goals > 2:
            over_25 += p
        if total_goals > 3:
            over_35 += p

        if h >= 1 and a >= 1:
            btts_yes += p

st.subheader("Probabilités 1X2")
st.write(f"Victoire {home_team} (1) : {home_win * 100:.1f}%")
st.write(f"Nul (X) : {draw * 100:.1f}%")
st.write(f"Victoire {away_team} (2) : {away_win * 100:.1f}%")

st.subheader("Buts & BTTS")
c1, c2 = st.columns(2)
with c1:
    st.write(f"Over 1.5 : {over_15 * 100:.1f}%")
    st.write(f"Over 2.5 : {over_25 * 100:.1f}%")
    st.write(f"Over 3.5 : {over_35 * 100:.1f}%")
with c2:
    st.write(f"BTTS Oui : {btts_yes * 100:.1f}%")
    st.write(f"BTTS Non : {(1.0 - btts_yes) * 100:.1f}%")

st.subheader("Scores exacts les plus probables")
top_scores = sorted(scores, key=lambda x: x[1], reverse=True)[:6]
st.table([{"Score": s, "Probabilité": f"{p * 100:.1f}%"} for s, p in top_scores])
