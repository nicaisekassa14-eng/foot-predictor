
import streamlit as st
import requests
import pandas as pd
from datetime import date, timedelta

# ==========================================
# CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Foot Predictor Pro",
    page_icon="⚽",
    layout="wide"
)

API_URL = "https://v3.football.api-sports.io"

LEAGUES = {
    "Premier League": 39,
    "Liga": 140,
    "Serie A": 135,
    "Bundesliga": 78,
    "Ligue 1": 61,
    "Champions League": 2
}

st.title("⚽ FOOT PREDICTOR PRO")
st.caption("Tableau de bord football réel et FIFA/eSoccer")

# ==========================================
# CLE API
# ==========================================

def get_api_key():
    try:
        return st.secrets.get("API_FOOTBALL_KEY", "")
    except Exception:
        return ""

def api_request(endpoint, params=None):

    key = get_api_key()

    if not key:
        raise ValueError(
            "Clé API absente. Configure-la dans secrets.toml."
        )

    response = requests.get(
        f"{API_URL}/{endpoint}",
        headers={"x-apisports-key": key},
        params=params or {},
        timeout=25
    )

    response.raise_for_status()
    data = response.json()

    if data.get("errors"):
        raise RuntimeError(str(data["errors"]))

    return data.get("response", [])

# ==========================================
# SAISON
# ==========================================

def current_season():
    today = date.today()
    return today.year if today.month >= 7 else today.year - 1

# ==========================================
# RENCONTRES
# ==========================================

@st.cache_data(ttl=300)
def get_matches(league_id, season, start_date, end_date):

    return api_request(
        "fixtures",
        {
            "league": league_id,
            "season": season,
            "from": start_date,
            "to": end_date
        }
    )

def matches_dataframe(matches):

    rows = []

    for item in matches:

        fixture = item.get("fixture", {})
        teams = item.get("teams", {})
        goals = item.get("goals", {})

        rows.append({
            "ID": fixture.get("id"),
            "Date": fixture.get("date", "")[:16],
            "Domicile": teams.get("home", {}).get("name"),
            "Extérieur": teams.get("away", {}).get("name"),
            "Score": (
                f'{goals.get("home")} - {goals.get("away")}'
                if goals.get("home") is not None
                else "Non joué"
            ),
            "Statut": fixture.get("status", {}).get("long")
        })

    return pd.DataFrame(rows)

# ==========================================
# DETAILS ET STATISTIQUES
# ==========================================

def get_fixture_details(fixture_id):

    result = api_request(
        "fixtures",
        {"id": fixture_id}
    )

    return result[0] if result else None

def get_fixture_statistics(fixture_id):

    return api_request(
        "fixtures/statistics",
        {"fixture": fixture_id}
    )

def show_statistics(fixture_id):

    statistics = get_fixture_statistics(fixture_id)

    if not statistics:
        st.info("Aucune statistique disponible pour ce match.")
        return

    for team_data in statistics:

        team = team_data.get("team", {}).get("name", "Équipe")

        st.subheader(team)

        values = []

        for stat in team_data.get("statistics", []):

            values.append({
                "Statistique": stat.get("type"),
                "Valeur": stat.get("value")
            })

        if values:
            st.dataframe(
                pd.DataFrame(values),
                use_container_width=True,
                hide_index=True
            )

# ==========================================
# MODE FOOTBALL REEL
# ==========================================

def football_reel():

    st.header("⚽ Mode Football réel")

    competition = st.selectbox(
        "Compétition",
        list(LEAGUES.keys())
    )

    today = date.today()

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Du",
            today
        )

    with col2:
        end_date = st.date_input(
            "Au",
            today + timedelta(days=7)
        )

    if start_date > end_date:
        st.error("La date de début doit précéder la date de fin.")
        return

    if st.button("Charger les rencontres"):

        try:

            matches = get_matches(
                LEAGUES[competition],
                current_season(),
                start_date.isoformat(),
                end_date.isoformat()
            )

            if not matches:
                st.info("Aucune rencontre retournée pour cette période.")
                return

            df = matches_dataframe(matches)

            st.subheader("Rencontres disponibles")
            st.dataframe(
                df.drop(columns=["ID"]),
                use_container_width=True,
                hide_index=True
            )

            choices = {}

            for item in matches:

                fixture = item.get("fixture", {})
                teams = item.get("teams", {})

                label = (
                    teams.get("home", {}).get("name", "?")
                    + " - "
                    + teams.get("away", {}).get("name", "?")
                    + " | "
                    + fixture.get("date", "")[:16]
                )

                choices[label] = fixture.get("id")

            selected = st.selectbox(
                "Choisir une rencontre",
                list(choices.keys())
            )

            fixture_id = choices[selected]

            details = get_fixture_details(fixture_id)

            if details:

                st.subheader("Informations du match")

                fixture = details.get("fixture", {})
                teams = details.get("teams", {})
                goals = details.get("goals", {})

                st.write(
                    "Statut :",
                    fixture.get("status", {}).get("long")
                )

                st.write(
                    "Score :",
                    goals.get("home"),
                    "-",
                    goals.get("away")
                )

                st.write(
                    "Arbitre :",
                    fixture.get("referee") or "Non disponible"
                )

                if st.button(
                    "Afficher les statistiques",
                    key="stats_button"
                ):
                    show_statistics(fixture_id)

        except Exception as error:
            st.error(f"Erreur API : {error}")

# ==========================================
# MODE FIFA / ESOCCER
# ==========================================

def fifa_esoccer():

    st.header("🎮 Mode FIFA / eSoccer")

    st.info(
        "Ce module est indépendant du football réel. "
        "Il nécessite une API spécialisée pour obtenir "
        "des rencontres et statistiques virtuelles."
    )

    st.subheader("État du module")

    st.write("Source eSoccer : non connectée")
    st.write("Rencontres virtuelles : non disponibles")
    st.write("Statistiques virtuelles : en attente de source")

    st.warning(
        "Aucun match ou chiffre fictif ne sera affiché."
    )

# ==========================================
# MENU PRINCIPAL
# ==========================================

mode = st.sidebar.radio(
    "MENU PRINCIPAL",
    [
        "⚽ Football réel",
        "🎮 FIFA / eSoccer"
    ]
)

if mode == "⚽ Football réel":
    football_reel()

else:
    fifa_esoccer()

st.divider()

st.caption(
    "Foot Predictor Pro — Informations sportives "
    "et statistiques à titre pédagogique."
)
