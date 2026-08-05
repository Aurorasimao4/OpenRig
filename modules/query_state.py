"""
Sincronização de estado com os parâmetros da URL ("cenários compartilháveis").

Cada módulo lê os valores iniciais dos sliders a partir da URL (se presentes)
e, a cada render, escreve os valores atuais de volta na URL. Na prática isso
significa que a barra de endereço do navegador está sempre refletindo o
cenário exato que o usuário está vendo — um professor pode montar um cenário
específico e mandar o link direto para a turma, sem precisar de login nem
backend algum.

Cada módulo usa um prefixo curto nas chaves (ex: "hid_" para o módulo de
hidrostática) para não colidir com os parâmetros dos outros módulos.
"""

import streamlit as st


def get_float(key: str, default: float) -> float:
    """Lê um valor float da URL, com fallback seguro para o default."""
    valor = st.query_params.get(key)
    if valor is None:
        return default
    try:
        return float(valor)
    except (TypeError, ValueError):
        return default


def get_int(key: str, default: int) -> int:
    """Lê um valor int da URL, com fallback seguro para o default."""
    valor = st.query_params.get(key)
    if valor is None:
        return default
    try:
        return int(float(valor))
    except (TypeError, ValueError):
        return default


def set_params(**kwargs) -> None:
    """Escreve os valores atuais na URL (sem apagar parâmetros de outros módulos)."""
    for chave, valor in kwargs.items():
        st.query_params[chave] = str(valor)


def share_caption() -> None:
    """Aviso padrão de que o cenário atual está salvo na URL."""
    st.caption(
        "🔗 Este cenário fica salvo na URL — copie o link da barra de "
        "endereço para partilhar exatamente estes valores."
    )
