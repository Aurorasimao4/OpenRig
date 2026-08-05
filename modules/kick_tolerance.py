"""
Módulo de perfuração: kick tolerance (tolerância a kick).

Conceito ensinado:
    Kick tolerance é o MAIOR volume de influxo (kick) que o poço aguenta
    receber e ainda ser circulado para fora com segurança, sem fraturar a
    formação no sapato do revestimento (o ponto mais fraco exposto).

    Ideia central, contraintuitiva para quem está aprendendo: aumentar o
    peso de lama reduz a chance de o poço entrar em kick, MAS também reduz
    a MARGEM disponível até a pressão de fratura (a MAASP). Ou seja, um
    poço com lama mais pesada, se receber um kick, tolera um volume MENOR
    antes de fraturar a formação no sapato. Existe um trade-off, não uma
    resposta única de "quanto mais pesado, melhor".

Modelo usado (simplificado, para fins didáticos):
    MAASP (psi) = 0.052 * (grad_fratura_sapato - peso_lama) * profundidade_sapato

    Assumindo o kick posicionado no sapato (pior caso), o volume máximo que
    pode ser tolerado antes de MAASP ser excedida é:

    Kick tolerance (bbl) = MAASP / (0.052 * (peso_lama - grad_kick)) / capacidade_anular

    Este é um modelo educacional simplificado (método do "pit gain máximo").
    Cálculos reais de kick tolerance na indústria também consideram expansão
    de gás, migração, temperatura e geometria detalhada do poço.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules import query_state as qs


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
    """Volume máximo de kick tolerado (bbl), assumindo kick posicionado no sapato."""
    margem = maasp(grad_fratura, peso_lama, profundidade_sapato)
    if margem <= 0 or peso_lama <= grad_kick:
        return 0.0
    altura_ft = margem / (0.052 * (peso_lama - grad_kick))
    return altura_ft * capacidade_anular


def render():
    st.header("Perfuração: kick tolerance")
    st.markdown(
        "Quanto de influxo (kick) o poço aguenta receber antes de arriscar "
        "fraturar a formação no sapato do revestimento? Mexa no peso de lama "
        "e veja a tolerância mudar — nem sempre para o lado que parece óbvio."
    )

    col_controles, col_resultado = st.columns([1, 2])

    with col_controles:
        profundidade_sapato = st.slider(
            "Profundidade do sapato do revestimento (ft)",
            1000, 12000, qs.get_int("kt_shoe", 6000), step=250,
        )
        peso_lama = st.slider(
            "Peso de lama atual (ppg)", 8.0, 18.0, qs.get_float("kt_mw", 12.0), step=0.1
        )
        grad_fratura = st.slider(
            "Gradiente de fratura no sapato (ppg equivalente)",
            10.0, 20.0, qs.get_float("kt_fg", 15.5), step=0.1,
        )
        grad_kick = st.slider(
            "Gradiente do fluido de kick (ppg)", 1.0, 9.0, qs.get_float("kt_kg", 2.0), step=0.5,
            help="Gás ~ 2 ppg. Influxo de água salgada pode ser bem mais denso.",
        )
        capacidade_anular = st.slider(
            "Capacidade anular (bbl por ft)", 0.02, 0.20, qs.get_float("kt_cap", 0.08), step=0.01,
            help="Depende do diâmetro do poço e do comando/coluna de perfuração.",
        )
        qs.set_params(
            kt_shoe=profundidade_sapato, kt_mw=peso_lama, kt_fg=grad_fratura,
            kt_kg=grad_kick, kt_cap=capacidade_anular,
        )
        qs.share_caption()

    margem_atual = maasp(grad_fratura, peso_lama, profundidade_sapato)
    tolerancia_atual = kick_tolerance_bbl(
        grad_fratura, peso_lama, profundidade_sapato, grad_kick, capacidade_anular
    )

    with col_controles:
        if margem_atual <= 0:
            st.error(
                "MAASP negativa: o peso de lama atual já excede a pressão de "
                "fratura no sapato. O poço está em perda de circulação, não em kick."
            )
        else:
            st.metric("MAASP (margem até a fratura)", f"{margem_atual:,.0f} psi")
            st.metric("Kick tolerance estimado", f"{tolerancia_atual:,.1f} bbl")

    # Sensibilidade: como a tolerância muda com o peso de lama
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
                text="Como a tolerância a kick muda com o peso de lama",
                font=dict(size=14),
            ),
        )
        st.plotly_chart(fig, width='stretch')

        st.caption(
            "Repare: subir o peso de lama reduz a chance de um kick acontecer, "
            "mas também reduz o volume que o poço aguenta tolerar se um kick "
            "ocorrer mesmo assim. É por isso que engenheiros de perfuração não "
            "simplesmente maximizam o peso de lama."
        )

    with st.expander("Ver as fórmulas"):
        st.latex(r"MAASP = 0{,}052 \times (FG - MW) \times H_{sapato}")
        st.latex(
            r"KT_{(bbl)} = \dfrac{MAASP}{0{,}052 \times (MW - \rho_{kick})} \times Ca_{(bbl/ft)}"
        )
        st.markdown(
            "Este é um modelo simplificado para fins didáticos (método do pit "
            "gain máximo, assumindo o kick posicionado no sapato). Cálculos "
            "reais de engenharia também consideram expansão de gás durante a "
            "circulação, migração do kick e a geometria completa do poço."
        )

    with st.expander("Glossário rápido"):
        st.markdown(
            """
            - **MAASP (Maximum Allowable Annular Surface Pressure):** a maior
              pressão adicional que pode aparecer na superfície do anular sem
              fraturar a formação no sapato.
            - **Sapato do revestimento:** ponto onde termina a última coluna
              de revestimento cimentada — normalmente o trecho mais fraco de
              formação exposta abaixo dele, e por isso a referência para o
              cálculo de kick tolerance.
            - **Gradiente do fluido de kick:** densidade do fluido que invadiu
              o poço. Gás tem gradiente baixo (~2 ppg); água salgada ou óleo
              têm gradientes mais próximos ao da lama.
            - **Pit gain:** aumento no volume de fluido nos tanques de lama na
              superfície, o primeiro sinal visível de que um kick está
              entrando no poço.
            """
        )

    with st.expander("Por que isso importa na prática"):
        st.markdown(
            """
            Antes de descer cada coluna de revestimento, engenheiros de
            perfuração calculam o kick tolerance esperado na próxima fase do
            poço — se o valor calculado for baixo demais para os padrões de
            segurança da operação, a profundidade de assentamento do sapato
            precisa ser revista, mesmo que isso signifique um poço mais caro
            ou mais lento de construir. É uma decisão que equilibra custo,
            tempo e segurança, e este módulo simplifica esse mesmo raciocínio
            para deixar a intuição mais concreta.
            """
        )
