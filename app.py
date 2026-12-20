import streamlit as st

st.title(
    "Analyse de Pronostics - Cotes Bookmaker"
)

# 1. Saisie des cotes col1, col2, col3 = st.columns(3)
with col1:
    cote_1 = st.number_input(
        "Cote Victoire Domicile (1)", min_value=1.01, value=2.10, step=0.05
    )
with col2:
    cote_x = st.number_input(
        "Cote Nul (X)", min_value=1.01, value=3.40, step=0.05
    )
with col3:
    cote_2 = st.number_input(
        "Cote Victoire Extérieur (2)", min_value=1.01, value=3.60, step=0.05
    )


# Fonction pour calculer la probabilité implicite
def get_implied_prob(cote):
    return (1 / cote) * 100


# 2. Calcul des probabilités
prob_1 = get_implied_prob(cote_1)
prob_x = get_implied_prob(cote_x)
prob_2 = get_implied_prob(cote_2)

# Normalisation (pour retirer la marge du bookmaker et sommer à 100%)
total_prob = prob_1 + prob_x + prob_2
norm_1 = (prob_1 / total_prob) * 100
norm_x = (prob_x / total_prob) * 100
norm_2 = (prob_2 / total_prob) * 100

st.subheader("Pronostics Implicites")

# 3. Affichage sous forme de cartes (style MaroProno)


def afficher_carte(nom, prob, cote, couleur_confiance):
    with st.container(border=True):
        col_t, col_b = st.columns([2, 1])
        with col_t:
            st.markdown(f"**PRONOSTIC • RÉSULTAT FINAL**")
            st.markdown(f"### {nom}")
            st.write(
                f"Probabilité réelle estimée : **{prob:.1f}%** (sans marge)"
            )
        with col_b:
            st.metric(label="Cote", value=f"{cote}")
            st.markdown(
                f'<span style="color:{couleur_confiance}; font-weight:bold;">Confiance basée sur la valeur</span>',
                unsafe_allow_html=True,
            )


# Exemple d'affichage pour la victoire à domicile
afficher_carte("Victoire Domicile", norm_1, cote_1, "#2e7d32")

# Exemple pour le nul
afficher_carte("Match Nul", norm_x, cote_x, "#5d4037")

# Exemple pour la victoire à l'extérieur
afficher_carte("Victoire Extérieur", norm_2, cote_2, "#1565c0")
