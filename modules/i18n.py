"""
Suporte a idioma (PT/EN) do OpenRig.

O idioma escolhido fica salvo no session_state (persiste ao trocar de
módulo) e também é espelhado na URL (?lang=en), pelo mesmo motivo dos
cenários compartilháveis em modules/query_state.py: um link enviado por um
professor deve abrir já no idioma certo, não só no cenário certo.
"""

import streamlit as st

IDIOMAS = {"pt": "Português", "en": "English"}
PADRAO = "pt"


def get_lang() -> str:
    """Idioma atual da sessão, inicializando a partir da URL na primeira leitura."""
    if "lang" not in st.session_state:
        lang_url = st.query_params.get("lang", PADRAO)
        st.session_state["lang"] = lang_url if lang_url in IDIOMAS else PADRAO
    return st.session_state["lang"]


def language_selector() -> str:
    """Desenha o seletor de idioma na sidebar e devolve o idioma atualmente ativo."""
    atual = get_lang()
    chaves = list(IDIOMAS.keys())
    escolha = st.sidebar.selectbox(
        "Idioma / Language", chaves, index=chaves.index(atual),
        format_func=lambda k: IDIOMAS[k], label_visibility="collapsed",
    )
    st.session_state["lang"] = escolha
    st.query_params["lang"] = escolha
    return escolha
