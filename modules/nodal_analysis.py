"""
Módulo de produção: análise nodal simplificada.

Conceito ensinado:
    Análise nodal é como a engenharia de produção decide a vazão real que um
    poço vai entregar: cruzando duas curvas que descrevem o mesmo poço de
    pontos de vista opostos.

        IPR (Inflow Performance Relationship):
            quanto o RESERVATÓRIO consegue entregar de vazão para cada
            pressão de fundo (Pwf) — quanto menor a Pwf, mais vazão o
            reservatório empurra, até o limite físico do reservatório.

        VLP/outflow (Vertical Lift Performance):
            quanta pressão de fundo (Pwf) é NECESSÁRIA para erguer uma dada
            vazão até a superfície através da coluna de produção — quanto
            maior a vazão, mais pressão se perde por atrito no tubo, então
            mais Pwf é exigida.

    O ponto onde as duas curvas se cruzam é o único ponto fisicamente
    possível: a vazão que o reservatório entrega é exatamente a vazão que a
    coluna consegue erguer com a Pwf disponível naquele ponto. Esse é o
    "ponto de operação natural" do poço.

Modelos usados (simplificados, para fins didáticos):
    IPR — equação de Vogel (clássica para reservatórios saturados,
    abaixo do ponto de bolha):

        q(Pwf) = q_max * [1 - 0,2*(Pwf/Pr) - 0,8*(Pwf/Pr)^2]

    VLP — modelo simplificado (carga estática da coluna + perda por
    atrito aproximada como uma potência da vazão):

        Pwf_necessária(q) = Pwh + G_fluido * H + K_atrito * q^1.8

    Isto é uma simplificação didática. Cálculos reais de VLP na indústria
    usam correlações multifásicas (Hagedorn-Brown, Beggs-Brill, etc.) que
    tratam a mistura de óleo, água e gás escoando junto na coluna — bem
    mais complexas do que este modelo de potência única.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules import query_state as qs

EXPOENTE_ATRITO = 1.8  # expoente típico de perda de carga turbulenta em tubulação


def ipr_vogel(q: np.ndarray, pr: float, qmax: float) -> np.ndarray:
    """Pwf (psi) necessária para o reservatório entregar a vazão q, pelo modelo de Vogel."""
    q = np.clip(q, 0.0, qmax)
    razao = np.clip(1.0 - q / qmax, 0.0, 1.0)
    x = (-0.2 + np.sqrt(0.04 + 3.2 * razao)) / 1.6
    return pr * x


def vlp_simplificada(
    q: np.ndarray, pwh: float, gradiente_fluido: float, profundidade: float, k_atrito: float
) -> np.ndarray:
    """Pwf (psi) exigida na coluna para erguer a vazão q até a superfície."""
    carga_estatica = pwh + gradiente_fluido * profundidade
    perda_atrito = k_atrito * np.power(q, EXPOENTE_ATRITO)
    return carga_estatica + perda_atrito


def ponto_operacao(
    pr: float, qmax: float, pwh: float, gradiente_fluido: float,
    profundidade: float, k_atrito: float, n_pontos: int = 600,
) -> tuple[float, float] | tuple[None, None]:
    """Encontra a interseção (vazão, Pwf) entre IPR e VLP por interpolação linear."""
    vazoes = np.linspace(0.0, qmax, n_pontos)
    pwf_ipr = ipr_vogel(vazoes, pr, qmax)
    pwf_vlp = vlp_simplificada(vazoes, pwh, gradiente_fluido, profundidade, k_atrito)
    diffs = pwf_ipr - pwf_vlp

    mudancas = np.where(np.diff(np.sign(diffs)) != 0)[0]
    if len(mudancas) == 0:
        return None, None

    i = mudancas[0]
    d0, d1 = diffs[i], diffs[i + 1]
    fracao = d0 / (d0 - d1)
    q_op = vazoes[i] + fracao * (vazoes[i + 1] - vazoes[i])
    pwf_op = float(np.interp(q_op, vazoes, pwf_vlp))
    return float(q_op), pwf_op


def render():
    st.header("Produção: análise nodal simplificada")
    st.markdown(
        "Ajuste o reservatório (curva **IPR**) e a coluna de produção (curva "
        "**VLP**) e veja onde elas se cruzam — esse cruzamento é a vazão que "
        "o poço realmente vai produzir, não um valor que se escolhe."
    )

    col_controles, col_grafico = st.columns([1, 2])

    with col_controles:
        st.markdown("**Reservatório (IPR — Vogel)**")
        pr = st.slider(
            "Pressão de reservatório, Pr (psi)", 1000, 6000,
            qs.get_int("nod_pr", 3000), step=100,
        )
        qmax = st.slider(
            "Potencial máximo, qmax/AOF (bbl/dia)", 500, 5000,
            qs.get_int("nod_qmax", 2000), step=100,
            help="Vazão teórica se a pressão de fundo fosse zero (Absolute Open Flow).",
        )

        st.markdown("**Coluna de produção (VLP)**")
        pwh = st.slider(
            "Pressão de cabeça, Pwh (psi)", 100, 800,
            qs.get_int("nod_pwh", 200), step=25,
        )
        profundidade = st.slider(
            "Profundidade vertical até o canhoneio (ft)", 3000, 12000,
            qs.get_int("nod_h", 7000), step=250,
        )
        gradiente_fluido = st.slider(
            "Gradiente médio do fluido na coluna (psi/ft)", 0.20, 0.45,
            qs.get_float("nod_grad", 0.35), step=0.01,
            help="Depende do corte de água e de gás na mistura escoando. Óleo puro ~0,35-0,40 psi/ft.",
        )
        k_atrito = st.slider(
            "Coeficiente de perda por atrito", 0.0002, 0.0200,
            qs.get_float("nod_k", 0.0020), step=0.0002, format="%.4f",
            help="Depende do diâmetro da coluna: tubos mais estreitos têm coeficiente maior.",
        )
        qs.set_params(
            nod_pr=pr, nod_qmax=qmax, nod_pwh=pwh, nod_h=profundidade,
            nod_grad=gradiente_fluido, nod_k=k_atrito,
        )
        qs.share_caption()

    vazoes = np.linspace(0.0, qmax, 300)
    pwf_ipr = ipr_vogel(vazoes, pr, qmax)
    pwf_vlp = vlp_simplificada(vazoes, pwh, gradiente_fluido, profundidade, k_atrito)
    q_op, pwf_op = ponto_operacao(pr, qmax, pwh, gradiente_fluido, profundidade, k_atrito)

    with col_controles:
        if q_op is None:
            st.error(
                "As curvas não se cruzam dentro da faixa de vazão do reservatório: "
                "a coluna exige mais pressão do que o reservatório consegue entregar "
                "em qualquer vazão. O poço não flui naturalmente nessas condições."
            )
        else:
            st.metric("Vazão de operação", f"{q_op:,.0f} bbl/dia")
            st.metric("Pwf no ponto de operação", f"{pwf_op:,.0f} psi")

    with col_grafico:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=vazoes, y=pwf_ipr, name="IPR (reservatório)",
            line=dict(color="#0F6E56", width=2.5),
        ))
        fig.add_trace(go.Scatter(
            x=vazoes, y=pwf_vlp, name="VLP (coluna de produção)",
            line=dict(color="#D85A30", width=2.5),
        ))
        if q_op is not None:
            fig.add_trace(go.Scatter(
                x=[q_op], y=[pwf_op], name="Ponto de operação",
                mode="markers", marker=dict(color="#993556", size=12, symbol="x"),
            ))
        fig.update_xaxes(title="Vazão (bbl/dia)")
        fig.update_yaxes(title="Pressão de fundo, Pwf (psi)")
        fig.update_layout(
            height=480,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            margin=dict(l=10, r=10, t=30, b=10),
        )
        st.plotly_chart(fig, width='stretch')

    with st.expander("Ver as fórmulas"):
        st.latex(r"IPR: \quad q(P_{wf}) = q_{max} \left[1 - 0{,}2\frac{P_{wf}}{P_r} - 0{,}8\left(\frac{P_{wf}}{P_r}\right)^2\right]")
        st.latex(r"VLP: \quad P_{wf,\,necess\acute{a}ria}(q) = P_{wh} + G_{fluido} \cdot H + K_{atrito} \cdot q^{1{,}8}")
        st.markdown(
            "IPR pelo modelo de Vogel (reservatório saturado). VLP simplificada: "
            "carga estática da coluna de fluido mais uma perda por atrito "
            "aproximada como potência da vazão. Modelo educacional — cálculos "
            "reais de VLP usam correlações multifásicas mais completas."
        )

    with st.expander("Glossário rápido"):
        st.markdown(
            """
            - **IPR (Inflow Performance Relationship):** quanto o reservatório
              entrega de vazão para cada pressão de fundo. É uma propriedade
              do reservatório, não da coluna.
            - **VLP (Vertical Lift Performance) / outflow:** quanta pressão
              de fundo é necessária para erguer uma dada vazão até a
              superfície. É uma propriedade da coluna de produção.
            - **Pwf:** pressão de fundo do poço, medida no canhoneio, com o
              poço fluindo (flowing bottomhole pressure).
            - **AOF (Absolute Open Flow) / qmax:** vazão teórica máxima do
              reservatório se a pressão de fundo pudesse chegar a zero.
            - **Ponto de operação:** interseção entre IPR e VLP — a única
              combinação de vazão e Pwf que satisfaz reservatório e coluna
              ao mesmo tempo.
            """
        )

    with st.expander("Por que isso importa na prática"):
        st.markdown(
            """
            Análise nodal é a ferramenta que engenheiros de produção usam
            para decidir intervenções: se a vazão de operação está baixa
            demais, dá para "puxar" o ponto de operação mudando qualquer
            um dos dois lados — aumentando o diâmetro da coluna (desloca a
            VLP para baixo, exige menos pressão), instalando gas lift ou uma
            bomba (efetivamente reduz a Pwf necessária), ou estimulando o
            reservatório com fraturamento (desloca a IPR para cima). O
            gráfico de análise nodal é exatamente onde essas decisões de
            engenharia são comparadas antes de decidir qual investir.
            """
        )
