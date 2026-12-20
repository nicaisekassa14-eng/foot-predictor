import hashlib
import math
import streamlit as st

st.set_page_config(page_title="Foot Predictor Pro", layout="centered")
st.title("Foot Predictor — Analyse, Score & Règle Fixe")

# 1. Entrées : équipes + cotes
col_e1, col_e2 = st.columns(2)
team_1 = col_e1.text_input("Équipe Domicile (1)", value="Arsenal").strip() or "Équipe 1"
team_2 = col_e2.text_input("Équipe Extérieur (2)", value="Chelsea").strip() or "Équipe 2"

c1, c2, c3 = st.columns(3)
cote_1 = c1.number_input("Cote 1", min_value=1.01, max_value=100.0, value=1.85, step=0.05)
cote_x = c2.number_input("Cote N", min_value=1.01, max_value=100.0, value=3.60, step=0.05)
cote_2 = c3.number_input("Cote 2", min_value=1.01, max_value=100.0, value=4.20, step=0.05)


def poisson_pmf(k: int, lam: float) -> float:
    return math.exp(-lam) * (lam ** k) / math.factorial(k)


def team_bias(name: str) -> float:
    """Ajustement déterministe léger (-0.12 à +0.12) basé sur le nom de l'équipe."""
    digest = hashlib.md5(name.lower().encode("utf-8")).hexdigest()
    val = int(digest[:4], 16) / 65535.0
    return (val - 0.5) * 0.24


# 2. Probabilités implicites sans marge (règle fixe)
inv_1, inv_x, inv_2 = 1.0 / cote_1, 1.0 / cote_x, 1.0 / cote_2
total_inv = inv_1 + inv_x + inv_2
p1, px, p2 = inv_1 / total_inv, inv_x / total_inv, inv_2 / total_inv

# 3. Estimation des buts attendus (lambda) à partir du marché + biais fixe
# Plus p1 est élevé vs p2, plus lambda_1 monte par rapport à lambda_2
ratio_12 = (p1 + 0.5 * px) / (p2 + 0.5 * px)
total_goals_base = 2.65 + (0.45 - px) * 1.4
total_goals = max(1.6, min(3.8, total_goals_base))

lam_1 = max(0.25, total_goals * (ratio_12 / (1.0 + ratio_12)) + team_bias(team_1))
lam_2 = max(0.25, total_goals * (1.0 / (1.0 + ratio_12)) + team_bias(team_2))

# 4. Matrice de scores (0 à 6 buts)
max_goals = 6
score_probs = {}
prob_home_win = 0.0
prob_draw = 0.0
prob_away_win = 0.0
prob_over_15 = 0.0
prob_under_35 = 0.0
prob_btts = 0.0

for i in range(max_goals + 1):
    pi = poisson_pmf(i, lam_1)
    for j in range(max_goals + 1):
        pj = poisson_pmf(j, lam_2)
        p_ij = pi * pj
        score_probs[(i, j)] = p_ij

        if i > j:
            prob_home_win += p_ij
        elif i == j:
            prob_draw += p_ij
        else:
            prob_away_win += p_ij

        if i + j >= 2:
            prob_over_15 += p_ij
        if i + j <= 3:
            prob_under_35 += p_ij
        if i >= 1 and j >= 1:
            prob_btts += p_ij

best_score, best_score_prob = max(score_probs.items(), key=lambda kv: kv[1])

# 5. Règle fixe de décision (Double Chance + Buts)
if prob_home_win >= prob_away_win:
    winner_label = f"Victoire {team_1}"
    winner_prob = prob_home_win
    dc_label = f"Double Chance 1X ({team_1} ou Nul)"
    dc_prob = prob_home_win + prob_draw
else:
    winner_label = f"Victoire {team_2}"
    winner_prob = prob_away_win
    dc_label = f"Double Chance X2 (Nul ou {team_2})"
    dc_prob = prob_away_win + prob_draw

if prob_over_15 >= 0.72:
    goals_rule = "Plus de 1.5 buts"
    goals_prob = prob_over_15
elif prob_under_35 >= 0.72:
    goals_rule = "Moins de 3.5 buts"
    goals_prob = prob_under_35
else:
    goals_rule = "BTTS / Match ouvert" if prob_btts >= 0.5 else "Prudence buts"
    goals_prob = max(prob_btts, 1.0 - prob_btts)

conf_score = max(dc_prob, winner_prob) * 100
if conf_score >= 75:
    badge = "🟢 CONFIANCE HAUTE"
elif conf_score >= 60:
    badge = "🟡 CONFIANCE MOYENNE"
else:
    badge = "🔴 CONFIANCE FAIBLE"

# 6. Affichage en cartes propres (zéro HTML brut)
st.divider()
st.subheader(f"{team_1} vs {team_2}")

with st.container(border=True):
    st.caption(f"RÈGLE FIXE • {badge}")
    st.markdown(f"### {dc_label}")
    m1, m2, m3 = st.columns(3)
    m1.metric("Tendance 1X2", winner_label)
    m2.metric("Score probable", f"{best_score[0]} - {best_score[1]}")
    m3.metric("Proba score", f"{best_score_prob * 100:.1f}%")
    st.progress(min(max(dc_prob, 0.0), 1.0))
    st.write(f"**Règle buts :** {goals_rule} ({goals_prob * 100:.1f}%)")

with st.container(border=True):
    st.caption("DÉTAIL MARCHÉ SANS MARGE & xG ESTIMÉS")
    c_a, c_b, c_c = st.columns(3)
    c_a.metric(f"1 • {team_1}", f"{p1 * 100:.1f}%", f"λ = {lam_1:.2f}")
    c_b.metric("N • Match Nul", f"{px * 100:.1f}%", f"Cote {cote_x:.2f}")
    c_c.metric(f"2 • {team_2}", f"{p2 * 100:.1f}%", f"λ = {lam_2:.2f}")
