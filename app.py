import math
import streamlit as st

st.set_page_config(page_title="Foot Predictor", layout="centered")
st.title("Foot Predictor - Poisson")

home_team = st.text_input("Equipe domicile", "Equipe Domicile")
away_team = st.text_input("Equipe exterieur", "Equipe Exterieur")

col1, col2 = st.columns(2)
with col1:
    lambda_home = st.number_input("Buts attendus domicile", min_value=0.1, max_value=8.0, value=1.5, step=0.1)
with col2:
    lambda_away = st.number_input("Buts attendus exterieur", min_value=0.1, max_value=8.0, value=1.1, step=0.1)

def poisson_prob(k, lam):
    return (math.exp(-lam) * (lam ** k)) / math.factorial(k)

max_goals = 6
home_win = 0.0
draw = 0.0
away_win = 0.0

for h in range(max_goals):
    for a in range(max_goals):
        p = poisson_prob(h, lambda_home) * poisson_prob(a, lambda_away)
        if h > a:
            home_win += p
        elif h == a:
            draw += p
        else:
            away_win += p

st.subheader("Probabilites 1X2")
st.write(f"Victoire {home_team} (1) : {home_win * 100:.1f}%")
st.write(f"Nul (X) : {draw * 100:.1f}%")
st.write(f"Victoire {away_team} (2) : {away_win * 100:.1f}%")
