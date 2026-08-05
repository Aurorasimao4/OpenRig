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

from modules import drilling_hydrostatic, home, kick_tolerance, nodal_analysis, production_decline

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

MODULOS = {
    "Início": home,
    "Perfuração — pressão hidrostática e peso de lama": drilling_hydrostatic,
    "Perfuração — kick tolerance": kick_tolerance,
    "Produção — curva de declínio (Arps)": production_decline,
    "Produção — análise nodal (simplificada)": nodal_analysis,
}

# Slug curto de cada módulo para a URL (?modulo=kick-tolerance), assim um link
# compartilhado abre direto na página certa, não sempre no Início.
MODULO_SLUGS = {
    "Início": "inicio",
    "Perfuração — pressão hidrostática e peso de lama": "hidrostatica",
    "Perfuração — kick tolerance": "kick-tolerance",
    "Produção — curva de declínio (Arps)": "declinio",
    "Produção — análise nodal (simplificada)": "nodal",
}
SLUG_PARA_MODULO = {slug: nome for nome, slug in MODULO_SLUGS.items()}


def main():
    st.html(CUSTOM_CSS)

    st.sidebar.title("🛢️ OpenRig")
    st.sidebar.caption("Engenharia de petróleo, simulada em Python — de graça e de código aberto.")

    slug_atual = st.query_params.get("modulo")
    modulo_inicial = SLUG_PARA_MODULO.get(slug_atual, "Início")
    indice_inicial = list(MODULOS.keys()).index(modulo_inicial)

    escolha = st.sidebar.radio("Navegar", list(MODULOS.keys()), index=indice_inicial)
    st.query_params["modulo"] = MODULO_SLUGS[escolha]
    st.sidebar.divider()
    st.sidebar.markdown(
        "Feito para estudantes sem acesso a softwares comerciais caros. "
        "Código aberto — sinta-se livre para estudar, adaptar e contribuir."
    )

    MODULOS[escolha].render()


if __name__ == "__main__":
    main()
