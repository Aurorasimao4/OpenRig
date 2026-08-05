"""
Pequeno framework de exercícios com correção automática, reutilizado por
todos os módulos.

Dois tipos de pergunta:
    - múltipla escolha: compara a opção escolhida com o índice correto;
    - resposta numérica: compara o valor digitado com a resposta certa,
      dentro de uma margem de tolerância (útil para perguntas de "calcule
      a partir da fórmula", onde não existe uma opção certa única a marcar).

A correção aparece assim que o aluno responde — sem precisar de um botão
de "enviar" separado. Cada pergunta guarda seu próprio estado via `key`,
então isso funciona bem mesmo com perguntas cujo enunciado usa os valores
atuais dos sliders do módulo (perguntas "dinâmicas").
"""

import streamlit as st


def multipla_escolha(
    pergunta: str, opcoes: list[str], correta: int, explicacao: str, key: str
) -> None:
    st.markdown(f"**{pergunta}**")
    resposta = st.radio(
        pergunta, opcoes, key=key, index=None, label_visibility="collapsed",
    )
    if resposta is None:
        return
    if opcoes.index(resposta) == correta:
        st.success(f"✅ {explicacao}")
    else:
        st.error(f"❌ {explicacao}")


def numerica(
    pergunta: str,
    resposta_certa: float,
    tolerancia: float,
    unidade: str,
    key: str,
    rotulo_input: str = "Sua resposta",
    casas: int = 1,
    certo_msg: str = "Certo!",
    errado_msg: str = "Esperado algo perto de",
) -> None:
    st.markdown(f"**{pergunta}**")
    resposta = st.number_input(
        f"{rotulo_input} ({unidade})", value=None, key=key, format=f"%.{casas}f",
    )
    if resposta is None:
        return
    if abs(resposta - resposta_certa) <= tolerancia:
        st.success(f"✅ {certo_msg} (≈ {resposta_certa:.{casas}f} {unidade})")
    else:
        st.error(f"❌ {errado_msg} {resposta_certa:.{casas}f} {unidade}.")
