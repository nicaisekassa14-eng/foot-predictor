import math
import streamlit as st

st.set_page_config(page_title="Foot Predictor Pro", layout="centered")

st.title("Foot Predictor — Analyse & Règle Fixe")

# 1. SÉLECTEUR STRICT DE MODE
mode = st.radio(
    "Sélectionne le mode de match :",
    ["⚽ Football Réel", "🎮 eSoccer FIFA"],
    horizontal=True,
)

is_esoccer = mode == "🎮 eSoccer FIFA"

# 2. Entrées : équipes + cotes
col_e1, col_e2 = st.columns(2)
team_1 = (
    col_e1.text_input(
        "Équipe Domicile (1)", value="Arsenal"
    ).strip()
    or "Équipe 1"
)
team_2 = (
    col_e2.text_input("Équipe Extérieur (2)", value="Chelsea").strip()
    or "Équipe 2"
)

c1, c2, c3 = st.columns(3)
cote_1 = c1.number_input(
    "Cote 1", min_value=1.01, max_value=100.0, value=1.85, step=0.05
)
cote_x = c2.number_input(
    "Cote N", min_value=1.01, max_value=100.0, value=3.60, step=0.05
)
cote_2 = c3.number_input(
    "Cote 2", min_value=1.01, max_value=100.0, value=4.20, step=0.05
)


def poisson_pmf(k: int, lam: float) -> float:
  return math.exp(-lam) * (lam**k) / math.factorial(k)


def team_bias(name: str) -> float:
  digest = hashlib.md5(name.lower().encode("utf-8")).hexdigest()
  val = int(digest[:4], 16) / 65535.0
  return (val - 0.5) * 0.20


# 3. Probabilités implicites sans marge
inv_1, inv_x, inv_2 = (
    1.0 / cote_1,
    1.0 / cote_x,
    1.0 / cote_2,
)
total_inv = inv_1 + inv_x + inv_2
p1, px, p2 = inv_1 / total_inv, inv_x / total_inv, inv_2 / total_inv

# 4. Estimation des buts attendus (λ) ADAPTÉE AU MODE
ratio_12 = (p1 + 0.5 * px) / (p2 + 0.5 * px)

if is_esoccer:
  total_goals_base = 4.8 + (0.45 - px) * 1.5
  total_goals = max(3.5, min(7.5, total_goals_base))
  adj_x = 0.2
else:
  total_goals_base = 2.55 + (0.45 - px) * 1.2
  total_goals = max(1.6, min(3.5, total_goals_base))
  adj_x = 0.5

lam_1 = max(
    0.5,
    total_goals * (ratio_12 / (1.0 + ratio_12 * adj_x)) + team_bias(team_1),
)
lam_2 = max(
    0.5,
    total_goals
    * (1.0 / (1.0 + ratio_12 * adj_x))
    + team_bias(team_2),
)

# 5. Matrice de scores (0 à 8 buts pour couvrir les scores FIFA)
max_goals = 8 if is_esoccer else 6
score_probs = {}
prob_home_win = 0.0
prob_draw = 0.0
prob_away_win = 0.0
prob_over_25 = 0.0
prob_over_35 = 0.0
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

    if i + j >= 3:
      prob_over_25 += p_ij
    if i + j >= 4:
      prob_over_35 += p_ij
    if i >= 1 and j >= 1:
      prob_btts += p_ij

best_score, best_score_prob = max(score_probs.items(), key=lambda kv: kv[1])

# 6. Règle fixe de décision (Gestion stricte des nuls)
if best_score[0] == best_score[1]:

  winner_label = f"Match Nul Probable ({best_score[0]}-{best_score[1]})"
  winner_prob = prob_draw
  dc_label = f"Nul ou Score Égal • {best_score[0]}-{best_score[1]}"
  dc_prob = prob_draw
  is_draw_case = True
elif prob_home_win >= prob_away_win:
  winner_label = f"Victoire {team_1}"
  winner_prob = prob_home_win
  dc_label = (
      f"Double Chance 1X ({team_1} ou Nul)"
      if not is_esoccer
      else f"Victoire Sèche {team_1}"
  )
  dc_prob = prob_home_win if is_esoccer else (prob_home_win + prob_draw)
  is_draw_case = False
else:
  winner_label = f"Victoire {team_2}"
  winner_prob = prob_away_win
  dc_label = (
      f"Double Chance X2 (Nul ou {team_2})"
      if not is_esoccer
      else f"Victoire Sèche {team_2}"
  )
  dc_prob = prob_away_win if is_esoccer else (prob_away_win + prob_draw)
  is_draw_case = False

# Règle Buts stricte selon le mode
if is_esoccer:
  if prob_over_35 >= 0.60:
    goals_rule = "Plus de 3.5 buts (Over FIFA)"
    goals_prob = prob_over_35
  elif prob_over_25 >= 0.75:
    goals_rule = "Plus de 2.5 buts (Sécurité FIFA)"
    goals_prob = prob_over_25
  else:
    goals_rule = "BTTS (Les deux marquent)"
    goals_prob = prob_btts
else:
  if prob_over_25 >= 0.55:
    goals_rule = "Plus de 2.5 buts"
    goals_prob = prob_over_25
  else:
    goals_rule = "Moins de 3.5 buts"
    goals_prob = 1.0 - prob_over_25

conf_score = max(dc_prob, winner_prob) * 100
if conf_score >= 70:
  badge = "🟢 CONFIANCE HAUTE"
elif conf_score >= 55:
  badge = "🟡 CONFIANCE MOYENNE"
else:
  badge = "🔴 CONFIANCE FAIBLE"

# 7. Affichage en cartes propres
st.divider()
st.subheader(
    f"{mode.replace('⚽ ', '').replace('🎮 ', '')} • {team_1} vs {team_2}"
)

with st.container(border=True):
  st.caption(f"RÈGLE FIXE ({mode}) • {badge}")
  if is_draw_case:
    st.warning(f"### {dc_label}")
  else:
    st.markdown(f"### {dc_label}")

  m1, m2, m3 = st.columns(3)
  m1.metric("Tendance", winner_label)
  m2.metric("Score probable", f"{best_score[0]} - {best_score[1]}")
  m3.metric("Proba score", f"{best_score_prob * 100:.1f}%")
  st.progress(min(max(dc_prob, 0.0), 1.0))
  st.write(
      f"**Règle Buts :** {goals_rule} ({goals_prob * 100:.1f}%)"
  )

with st.container(border=True):
  st.caption("DÉTAIL MARCHÉ & MÉCANIQUE POISSON")
  c_a, c_b, c_c = st.columns(3)
  c_a.metric(f"1 • {team_1}", f"{p1 * 100:.1f}%", f"λ = {lam_1:.2f}")
  c_b.metric("N • Match Nul", f"{px * 100:.1f}%", f"Cote {cote_x:.2f}")
  c_c.metric(f"2 • {team_2}", f"{p2 * 100:.1f}%", f"λ = {lam_2:.2f}")
