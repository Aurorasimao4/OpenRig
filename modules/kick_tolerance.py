"""
Modulo de perfuração: kick tolerance (tolerancia a kick).

Conceito ensinado:
    Kick tolerance e o MAIOR volume de influxo (kick) que o poco aguenta
    receber e ainda ser circulado para fora com seguranca, sem fraturar a
    formação no sapato do revestimento (o ponto mais fraco exposto).

    Ideia central, contra-intuitiva para quem esta aprendendo: aumentar o
    peso de lama reduz a chance de o poco entrar em kick, MAS tambem reduz
    a MARGEM disponivel ate a pressao de fratura (a MAASP). Ou seja, um
    poco com lama mais pesada, se receber um kick, tolera um volume MENOR
    antes de fraturar a formação no sapato. Existe um trade-off, nao uma
    resposta unica de "quanto mais pesado, melhor".

Modelo usado (simplificado, para fins didaticos):
    MAASP (psi) = 0.052 * (grad_fratura_sapato - peso_lama) * profundidade_sapato

    Assumindo o kick posicionado no sapato (pior caso), o volume maximo que
    pode ser tolerado antes de MAASP ser excedida e:

    Kick tolerance (bbl) = MAASP / (0.052 * (peso_lama - grad_kick)) / capacidade_anular

    Este e um modelo educacional simplificado (metodo do "pit gain maximo").
    Calculos reais de kick tolerance na industria tambem consideram expansao
    de gas, migração, temperatura e geometria detalhada do poco.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def maasp(grad_fratura: float, peso_lama: float, profundidade_sapato: float) -> float:
    """Maximum Allowable Annular Surface Pressure, em psi."""
    return 0.052 * (grad_fratura - peso_lama) * profundidade_sapato


def kick_tolerance_bbl(
    grad_fratura: float,
    peso_lama: float,
    profundidade_sapato: float,
    grad_kick: float,
    capacidade_anular: float,
) -> float:
    """Volume maximo de kick tolerado (bbl), assumindo kick posicionado no sapato."""
    margem = maasp(grad_fratura, peso_lama, profundidade_sapato)
    if margem <= 0 or peso_lama <= grad_kick:
        return 0.0
    altura_ft = margem / (0.052 * (peso_lama - grad_kick))
    return altura_ft * capacidade_anular


def render():
    st.header("Perfuração: kick tolerance")
    st.markdown(
        "Quanto de influxo (kick) o poco aguenta receber antes de arriscar "
        "fraturar a formação no sapato do revestimento? Mexa no peso de lama "
        "e veja a tolerancia mudar — nem sempre para o lado que parece obvio."
    )

    col_controles, col_resultado = st.columns([1, 2])

    with col_controles:
        profundidade_sapato = st.slider(
            "Profundidade do sapato do revestimento (ft)",
            1000, 12000, 6000, step=250,
        )
        peso_lama = st.slider("Peso de lama atual (ppg)", 8.0, 18.0, 12.0, step=0.1)
        grad_fratura = st.slider(
            "Gradiente de fratura no sapato (ppg equivalente)",
            10.0, 20.0, 15.5, step=0.1,
        )
        grad_kick = st.slider(
            "Gradiente do fluido de kick (ppg)", 1.0, 9.0, 2.0, step=0.5,
            help="Gas ~ 2 ppg. Influxo de agua salgada pode ser bem mais denso.",
        )
        capacidade_anular = st.slider(
            "Capacidade anular (bbl por ft)", 0.02, 0.20, 0.08, step=0.01,
            help="Depende do diametro do poco e do comando/coluna de perfuração.",
        )

    margem_atual = maasp(grad_fratura, peso_lama, profundidade_sapato)
    tolerancia_atual = kick_tolerance_bbl(
        grad_fratura, peso_lama, profundidade_sapato, grad_kick, capacidade_anular
    )

    with col_controles:
        if margem_atual <= 0:
            st.error(
                "MAASP negativa: o peso de lama atual ja excede a pressao de "
                "fratura no sapato. O poco esta em perda de circulação, nao em kick."
            )
        else:
            st.metric("MAASP (margem ate a fratura)", f"{margem_atual:,.0f} psi")
            st.metric("Kick tolerance estimado", f"{tolerancia_atual:,.1f} bbl")

    # Sensibilidade: como a tolerancia muda com o peso de lama
    pesos = np.linspace(8.0, min(grad_fratura - 0.2, 17.9), 60)
    tolerancias = [
        kick_tolerance_bbl(grad_fratura, w, profundidade_sapato, grad_kick, capacidade_anular)
        for w in pesos
    ]

    with col_resultado:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=pesos, y=tolerancias, name="Kick tolerance",
            line=dict(color="#0F6E56", width=2.5), fill="tozeroy",
        ))
        fig.add_vline(
            x=peso_lama, line=dict(color="#993556", dash="dash"),
            annotation_text="peso de lama atual",
        )
        fig.update_xaxes(title="Peso de lama (ppg)")
        fig.update_yaxes(title="Kick tolerance (bbl)")
        fig.update_layout(
            height=420,
            margin=dict(l=10, r=10, t=30, b=10),
            title=dict(
                text="Como a tolerancia a kick muda com o peso de lama",
                font=dict(size=14),
            ),
        )
        st.plotly_chart(fig, use_container_width=True)

        st.caption(
            "Repare: subir o peso de lama reduz a chance de um kick acontecer, "
            "mas tambem reduz o volume que o poco aguenta tolerar se um kick "
            "ocorrer mesmo assim. E por isso que engenheiros de perfuração nao "
            "simplesmente maximizam o peso de lama."
        )

    with st.expander("Ver as formulas"):
        st.latex(r"MAASP = 0{,}052 \times (FG - MW) \times H_{sapato}")
        st.latex(
            r"KT_{(bbl)} = \dfrac{MAASP}{0{,}052 \times (MW - \rho_{kick})} \times Ca_{(bbl/ft)}"
        )
        st.markdown(
            "Este e um modelo simplificado para fins didaticos (metodo do pit "
            "gain maximo, assumindo o kick posicionado no sapato). Calculos "
            "reais de engenharia tambem consideram expansao de gas durante a "
            "circulação, migração do kick e a geometria completa do poco."
        )