"""
OpenRig — simulador educacional de engenharia de petróleo.

Um app Streamlit com módulos independentes, cada um ensinando um conceito
de perfuração ou produção através de uma simulação interativa. Pensado para
estudantes que não têm acesso a softwares comerciais caros (Petrel, etc.)
mas querem construir intuição sobre os conceitos fundamentais.

Para rodar localmente:
    pip install -r requirements.txt
    streamlit run app.py

Para adicionar um novo módulo:
    1. Criar um arquivo em modules/nome_do_modulo.py com uma função render()
    2. Importar aqui embaixo e adicionar uma entrada no dicionário MODULOS
"""

import streamlit as st

from modules import (
    drilling_hydrostatic,
    home,
    i18n,
    kick_tolerance,
    nodal_analysis,
    production_decline,
    well_control,
)

st.set_page_config(
    page_title="OpenRig",
    page_icon=":material/oil_barrel:",
    layout="wide",
)

# Identidade visual: paleta consistente com os gráficos dos módulos
# (teal para seguro/positivo, coral/bordô para alerta, navy de fundo)
CUSTOM_CSS = """
<style>
    section[data-testid="stSidebar"] {
        border-right: 1px solid rgba(255,255,255,0.08);
    }
    section[data-testid="stSidebar"] h1 {
        font-size: 22px !important;
        margin-bottom: 0 !important;
    }
    div[data-testid="stMetricValue"] {
        color: #0F6E56;
    }
    .stRadio [role="radiogroup"] label {
        padding: 4px 0;
    }
</style>
"""

# IDs estáveis de cada módulo: usados na URL (?modulo=kick-tolerance) e para
# escolher o texto certo em MODULO_LABELS. Ficam fixos independente do
# idioma, então um link compartilhado nunca quebra ao trocar de idioma.
MODULE_IDS = ["inicio", "hidrostatica", "kick-tolerance", "declinio", "nodal"]

MODULE_RENDERERS = {
    "inicio": home,
    "hidrostatica": drilling_hydrostatic,
    "kick-tolerance": kick_tolerance,
    "declinio": production_decline,
    "nodal": nodal_analysis,
}

MODULE_LABELS = {
    "pt": {
        "inicio": "Início",
        "hidrostatica": "Perfuração — pressão hidrostática e peso de lama",
        "kick-tolerance": "Perfuração — kick tolerance",
        "declinio": "Produção — curva de declínio (Arps)",
        "nodal": "Produção — análise nodal (simplificada)",
    },
    "en": {
        "inicio": "Home",
        "hidrostatica": "Drilling — hydrostatic pressure and mud weight",
        "kick-tolerance": "Drilling — kick tolerance",
        "declinio": "Production — decline curve (Arps)",
        "nodal": "Production — nodal analysis (simplified)",
    },
}

CHROME_TEXT = {
    "pt": {
        "caption": "Engenharia de petróleo, simulada em Python — de graça e de código aberto.",
        "nav_label": "Navegar",
        "footer": (
            "Feito para estudantes sem acesso a softwares comerciais caros. "
            "Código aberto — sinta-se livre para estudar, adaptar e contribuir."
        ),
    },
    "en": {
        "caption": "Petroleum engineering, simulated in Python — free and open source.",
        "nav_label": "Navigate",
        "footer": (
            "Made for students without access to expensive commercial software. "
            "Open source — feel free to study, adapt and contribute."
        ),
    },
}


def main():
    st.html(CUSTOM_CSS)

    lang = i18n.language_selector()
    texto = CHROME_TEXT[lang]

    st.sidebar.title("🛢️ OpenRig")
    st.sidebar.caption(texto["caption"])

    modulo_atual = st.query_params.get("modulo")
    if modulo_atual not in MODULE_IDS:
        modulo_atual = "inicio"
    indice_inicial = MODULE_IDS.index(modulo_atual)

    escolha = st.sidebar.radio(
        texto["nav_label"], MODULE_IDS, index=indice_inicial,
        format_func=lambda mid: MODULE_LABELS[lang][mid],
    )
    st.query_params["modulo"] = escolha
    st.sidebar.divider()
    st.sidebar.markdown(texto["footer"])

    MODULE_RENDERERS[escolha].render()


if __name__ == "__main__":
    main()
