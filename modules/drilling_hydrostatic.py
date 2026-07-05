"""
Modulo de perfuração: pressao hidrostatica e peso de lama.

Conceito ensinado:
    A coluna de fluido de perfuração (lama) dentro do poco gera uma pressao
    contra as paredes da formação. Essa pressao precisa ficar entre a pressao
    de poros (senao ha influxo de fluido da formação -> "kick") e a pressao
    de fratura (senao a formação racha e perdemos lama -> "perda de circulação").

    O engenheiro controla essa pressao ajustando o PESO DE LAMA (densidade
    do fluido). Este simulador deixa o estudante mexer no peso de lama e na
    profundidade, e ver na hora se o poco esta em zona segura, em risco de
    kick ou em risco de perda de circulação.

Formulas (unidades de campo, comuns na industria):
    Pressao hidrostatica (psi) = 0.052 * peso_lama(ppg) * profundidade(ft)

    0.052 e a constante de conversao padrao da industria (psi/ft por ppg).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

CONSTANTE_GRADIENTE = 0.052  # psi por ft, por ppg de peso de lama


def pressao_hidrostatica(peso_lama_ppg: float, profundidade_ft: float) -> float:
    """Calcula a pressao hidrostatica da coluna de lama em psi."""
    return CONSTANTE_GRADIENTE * peso_lama_ppg * profundidade_ft


def gradiente_para_peso_equivalente(gradiente_psi_ft: float) -> float:
    """Converte um gradiente de pressao (psi/ft) para peso de lama equivalente (ppg)."""
    return gradiente_psi_ft / CONSTANTE_GRADIENTE


def classificar_janela(pressao_poco: float, pressao_poros: float, pressao_fratura: float) -> str:
    """Classifica a situação do poco comparando as tres pressoes."""
    if pressao_poco < pressao_poros:
        return "risco_kick"
    if pressao_poco > pressao_fratura:
        return "risco_perda_circulação"
    return "seguro"


def render():
    st.header("Perfuração: pressao hidrostatica e peso de lama")
    st.markdown(
        "Ajuste o **peso de lama** e a **profundidade** e veja se o poco fica "
        "numa janela segura de perfuração, entre a pressao de poros e a "
        "pressao de fratura da formação."
    )

    col_controles, col_grafico = st.columns([1, 2])

    with col_controles:
        profundidade_max = st.slider(
            "Profundidade do poco (ft)", min_value=1000, max_value=15000, value=8000, step=500
        )
        peso_lama = st.slider(
            "Peso de lama (ppg)", min_value=8.0, max_value=18.0, value=11.0, step=0.1
        )
        gradiente_poros = st.slider(
            "Gradiente de pressao de poros (ppg equivalente)",
            min_value=8.0, max_value=14.0, value=9.5, step=0.1,
            help="Pressao natural do fluido dentro da formação, em peso de lama equivalente.",
        )
        gradiente_fratura = st.slider(
            "Gradiente de pressao de fratura (ppg equivalente)",
            min_value=12.0, max_value=20.0, value=15.0, step=0.1,
            help="Pressao que, se ultrapassada, racha a formação.",
        )

    profundidades = np.linspace(0, profundidade_max, 200)
    pressao_poco = CONSTANTE_GRADIENTE * peso_lama * profundidades
    pressao_poros = CONSTANTE_GRADIENTE * gradiente_poros * profundidades
    pressao_fratura = CONSTANTE_GRADIENTE * gradiente_fratura * profundidades

    situação = classificar_janela(
        pressao_poco[-1], pressao_poros[-1], pressao_fratura[-1]
    )

    with col_controles:
        if situação == "risco_kick":
            st.error(
                "Risco de KICK: o peso de lama esta abaixo da pressao de poros. "
                "Fluido da formação pode invadir o poco."
            )
        elif situação == "risco_perda_circulação":
            st.error(
                "Risco de PERDA DE CIRCULAção: o peso de lama esta acima da "
                "pressao de fratura. A formação pode rachar e a lama se perde."
            )
        else:
            st.success("Janela segura: a pressao do poco esta entre poros e fratura.")

        st.metric("Pressao hidrostatica no fundo (psi)", f"{pressao_poco[-1]:,.0f}")

    with col_grafico:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=pressao_poros, y=profundidades, name="Pressao de poros",
            line=dict(color="#D85A30", dash="dash"),
        ))
        fig.add_trace(go.Scatter(
            x=pressao_fratura, y=profundidades, name="Pressao de fratura",
            line=dict(color="#993556", dash="dash"),
        ))
        fig.add_trace(go.Scatter(
            x=pressao_poco, y=profundidades, name="Pressao do poco (lama)",
            line=dict(color="#0F6E56", width=3),
        ))
        fig.update_yaxes(autorange="reversed", title="Profundidade (ft)")
        fig.update_xaxes(title="Pressao (psi)")
        fig.update_layout(
            height=480,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            margin=dict(l=10, r=10, t=30, b=10),
        )
        st.plotly_chart(fig, use_container_width=True)

    with st.expander("Ver a formula e um exemplo passo a passo"):
        st.latex(r"P_{hidrostatica} = 0{,}052 \times PL_{(ppg)} \times H_{(ft)}")
        st.markdown(
            f"""
            Com o peso de lama atual ({peso_lama:.1f} ppg) e a profundidade atual
            ({profundidade_max:,} ft):

            `P = 0.052 x {peso_lama:.1f} x {profundidade_max:,} = `
            **{pressao_poco[-1]:,.0f} psi**
            """
        )
