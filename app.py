
import streamlit as st
import requests
import pandas as pd
import numpy as np
import math
from datetime import date, timedelta

# =====================================
# CONFIGURATION
# =====================================

st.set_page_config(
    page_title="Foot Predictor Pro",
    page_icon="⚽",
    layout="wide"
)

LEAGUES = {
    "Premier League": 39,
    "La Liga": 140,
    "Serie A": 135,
    "Bundesliga": 78,
    "Ligue 1": 61
}

BASE_URL = "https://v3.football.api-sports.io"

st.title("⚽ FOOT PREDICTOR PRO")
st.caption("Explorateur statistique de football et simulateur de scores")

# =====================================
# API
# =====================================

def api_request(endpoint, params, api_key):
    headers = {"x-apisports-key": api_key}

    try:
        response = requests.get(
            f"{BASE_URL}/{endpoint}",
            headers=headers,
            params=params,
            timeout=20
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errors"):
            st.error(f"Erreur API : {data['errors']}")
            return []

        return data.get("response", [])

    except requests.RequestException as error:
        st.error(f"Connexion impossible : {error}")
        return []


def current_season():
    today = date.today()
    return today.year if today.month >= 7 else today.year - 1


@st.cache_data(ttl=300)
def load_fixtures(api_key, league_id, season, start, end):
    return api_request(
        "fixtures",
        {
            "league": league_id,
            "season": season,
            "from": start,
            "to": end,
            "timezone": "Africa/Lome"
        },
        api_key
    )


# =====================================
# STATISTIQUES
# =====================================

def get_fixture_statistics(api_key, fixture_id):
    data = api_request(
        "fixtures/statistics",
        {"fixture": fixture_id},
        api_key
    )

    if len(data) < 2:
        return None

    def extract(team_data):
        result = {}
        for item in team_data.get("statistics", []):
            result[item["type"]] = item["value"]
        return result

    return {
        "home": extract(data[0]),
        "away": extract(data[1])
    }


def poisson_probability(lam, goals):
    return (
        math.exp(-lam) * (lam ** goals)
        / math.factorial(goals)
    )


def simulate_match(home_goals, away_goals):
    max_goals = 8

    home_probs = [
        poisson_probability(home_goals, i)
        for i in range(max_goals + 1)
    ]

    away_probs = [
        poisson_probability(away_goals, i)
        for i in range(max_goals + 1)
    ]

    matrix = np.outer(home_probs, away_probs)

    home_win = np.tril(matrix, -1).sum()
    draw = np.trace(matrix)
    away_win = np.triu(matrix, 1).sum()

    total = matrix.sum()

    return {
        "matrix": matrix,
        "home_win": home_win / total,
        "draw": draw / total,
        "away_win": away_win / total,
        "home_probs": home_probs,
        "away_probs": away_probs
    }


def get_average_goals(api_key, team_id, league_id, season):
    matches = api_request(
        "fixtures",
        {
            "team": team_id,
            "league": league_id,
            "season": season,
            "last": 10
        },
        api_key
    )

    scored = 0
    conceded = 0
    played = 0

    for match in matches:
        if match["fixture"]["status"]["short"] != "FT":
            continue

        home_id = match["teams"]["home"]["id"]
        goals_home = match["goals"]["home"] or 0
        goals_away = match["goals"]["away"] or 0

        if home_id == team_id:
            scored += goals_home
            conceded += goals_away
        else:
            scored += goals_away
            conceded += goals_home

        played += 1

    if played == 0:
        return None

    return scored / played, conceded / played


# =====================================
# SIDEBAR
# =====================================

st.sidebar.header("⚙️ Configuration")

api_key = st.sidebar.text_input(
    "Clé API-Football",
    type="password",
    help="Entre ta clé API-Football. Ne la partage pas."
)

mode = st.sidebar.radio(
    "Choisir le mode",
    ["⚽ Football réel", "🎮 eSoccer FIFA"]
)

# =====================================
# MODE FOOTBALL RÉEL
# =====================================

if mode == "⚽ Football réel":

    st.subheader("🏆 Grands championnats européens")

    selected_league = st.selectbox(
        "Championnat",
        list(LEAGUES.keys())
    )

    if not api_key:
        st.info(
            "Ajoute une clé API-Football dans la barre latérale "
            "pour charger automatiquement les rencontres."
        )

    else:
        league_id = LEAGUES[selected_league]
        season = current_season()

        today = date.today()
        end_date = today + timedelta(days=10)

        fixtures = load_fixtures(
            api_key,
            league_id,
            season,
            today.isoformat(),
            end_date.isoformat()
        )

        if not fixtures:
            st.warning("Aucune rencontre disponible pour cette période.")

        else:
            choices = {}

            for match in fixtures:
                home = match["teams"]["home"]["name"]
                away = match["teams"]["away"]["name"]
                fixture_id = match["fixture"]["id"]

                kickoff = match["fixture"]["date"]

                label = f"{home} - {away} | {kickoff[:16]}"

                choices[label] = match

            selected = st.selectbox(
                "Sélectionne une rencontre",
                list(choices.keys())
            )

            match = choices[selected]

            home = match["teams"]["home"]
            away = match["teams"]["away"]

            st.divider()

            col1, col2 = st.columns(2)

            with col1:
                st.metric("Équipe à domicile", home["name"])

            with col2:
                st.metric("Équipe à l'extérieur", away["name"])

            status = match["fixture"]["status"]["long"]
            st.write("Statut :", status)

            # ---------------------------------
            # ANALYSE HISTORIQUE
            # ---------------------------------

            if st.button("📊 Analyser cette rencontre"):

                with st.spinner("Analyse des statistiques..."):

                    home_avg = get_average_goals(
                        api_key,
                        home["id"],
                        league_id,
                        season
                    )

                    away_avg = get_average_goals(
                        api_key,
                        away["id"],
                        league_id,
                        season
                    )

                    if not home_avg or not away_avg:
                        st.warning(
                            "Historique insuffisant pour cette analyse."
                        )

                    else:
                        home_scored, home_conceded = home_avg
                        away_scored, away_conceded = away_avg

                        # Estimations simples basées sur les
                        # dix dernières rencontres disponibles.
                        lambda_home = (
                            home_scored + away_conceded
                        ) / 2

                        lambda_away = (
                            away_scored + home_conceded
                        ) / 2

                        result = simulate_match(
                            lambda_home,
                            lambda_away
                        )

                        st.subheader("📈 Statistiques historiques")

                        a, b = st.columns(2)

                        a.metric(
                            f"Buts marqués : {home['name']}",
                            f"{home_scored:.2f}"
                        )

                        b.metric(
                            f"Buts marqués : {away['name']}",
                            f"{away_scored:.2f}"
                        )

                        st.subheader("🎯 Simulation statistique")

                        a, b, c = st.columns(3)

                        a.metric(
                            "Victoire domicile",
                            f"{result['home_win'] * 100:.1f}%"
                        )

                        b.metric(
                            "Match nul",
                            f"{result['draw'] * 100:.1f}%"
                        )

                        c.metric(
                            "Victoire extérieur",
                            f"{result['away_win'] * 100:.1f}%"
                        )

                        st.write(
                            "Buts attendus selon le modèle :",
                            f"{lambda_home:.2f} - {lambda_away:.2f}"
                        )

                        # Matrice des scores
                        matrix = result["matrix"]

                        score_data = pd.DataFrame(
                            matrix,
                            index=[f"Domicile {i}" for i in range(9)],
                            columns=[f"Extérieur {i}" for i in range(9)]
                        )

                        st.subheader("Tableau des scores possibles")

                        st.dataframe(
                            (score_data * 100).round(2),
                            use_container_width=True
                        )

                        # Scores les plus probables
                        scores = []

                        for h in range(9):
                            for a in range(9):
                                scores.append(
                                    (h, a, matrix[h, a])
                                )

                        scores.sort(
                            key=lambda x: x[2],
                            reverse=True
                        )

                        st.subheader("Top 10 des scores simulés")

                        top_scores = pd.DataFrame([
                            {
                                "Score": f"{h} - {a}",
                                "Probabilité": f"{p * 100:.2f}%"
                            }
                            for h, a, p in scores[:10]
                        ])

                        st.dataframe(
                            top_scores,
                            use_container_width=True
                        )

                        # Statistiques des tirs
                        st.subheader("🥅 Statistiques des tirs")

                        stats = get_fixture_statistics(
                            api_key,
                            match["fixture"]["id"]
                        )

                        if stats:
                            shot_rows = []

                            for stat in [
                                "Total Shots",
                                "Shots on Goal",
                                "Shots off Goal",
                                "Blocked Shots",
                                "Corner Kicks"
                            ]:
                                shot_rows.append({
                                    "Statistique": stat,
                                    home["name"]: stats["home"].get(stat, "N/D"),
                                    away["name"]: stats["away"].get(stat, "N/D")
                                })

                            st.dataframe(
                                pd.DataFrame(shot_rows),
                                use_container_width=True
                            )

                        else:
                            st.info(
                                "Les statistiques de tirs ne sont pas "
                                "encore disponibles pour cette rencontre."
                            )

                        st.caption(
                            "Simulation mathématique indicative. "
                            "Elle ne garantit ni le score ni le résultat. "
                            "Les données des dix derniers matchs ne constituent "
                            "pas un modèle prédictif calibré."
                        )

# =====================================
# MODE ESOCCER
# =====================================

else:

    st.subheader("🎮 eSoccer FIFA")

    st.info(
        "Le mode eSoccer est prévu dans cette application, "
        "mais il nécessite une source spécialisée qui fournit "
        "les rencontres virtuelles et leurs historiques."
    )

    st.warning(
        "Aucune rencontre virtuelle ni statistique ne sera inventée. "
        "Le simulateur eSoccer sera activé lorsqu'une source fiable "
        "sera connectée."
    )

    st.write(
        "Les analyses prévues comprendront les scores historiques, "
        "les buts moyens, les tirs si disponibles et les simulations "
        "statistiques de scores."
    )

# =====================================
# FOOTER
# =====================================

st.divider()

st.caption(
    "Foot Predictor Pro — outil éducatif d'analyse statistique. "
    "Les probabilités sont des estimations et non des certitudes."
)
