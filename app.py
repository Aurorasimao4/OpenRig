"""
OpenRig - Simulador educacional de engenharia de petróleo.

Um app Streamlit com módulos independentes, cada um ensinando um conceito
de perfuração ou produção através de uma simulação interativa. Pensado para
estudantes que nao tem acesso a softwares comerciais caros (Petrel, etc.)
mas querem construir intuição sobre os conceitos fundamentais.

Para rodar localmente:
    pip install -r requirements.txt
    streamlit run app.py

Para adicionar um novo modulo:
    1. Criar um arquivo em modules/nome_do_modulo.py com uma função render()
    2. Importar aqui embaixo e adicionar uma entrada no dicionario MODULOS
"""

from modules import kick_tolerance, production_decline
import streamlit as st

from modules import drilling_hydrostatic

st.set_page_config(
    page_title="OpenRig - Simulador de Engenharia de petróleo",
    page_icon=":material/oil_barrel:",
    layout="wide",
)

MODULOS = {
    "Perfuração — pressao hidrostatica e peso de lama": drilling_hydrostatic,
    "Perfuração — kick tolerance": kick_tolerance,
    "produção — curva de declinio (Arps)": production_decline,
}


def main():
    st.sidebar.title("OpensRig - Simulador de petróleo")
    st.sidebar.caption("Ferramenta educacional de engenharia de petróleo, feita em Python.")

    escolha = st.sidebar.radio("Escolha um modulo", list(MODULOS.keys()))
    st.sidebar.divider()
    st.sidebar.markdown(
        "Feito para estudantes sem acesso a softwares comerciais caros. "
        "Codigo aberto — sinta-se livre para estudar, adaptar e contribuir."
    )

    MODULOS[escolha].render()


if __name__ == "__main__":
    main()
