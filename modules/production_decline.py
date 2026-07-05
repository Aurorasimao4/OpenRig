"""
Modulo de produção: curva de declinio de Arps.

Conceito ensinado:
    A vazao de produção de um poco de petróleo cai ao longo do tempo. Arps
    (1945) descreveu esse comportamento com 3 modelos, controlados por um
    parametro "b" (fator de declinio):

        b = 0        -> declinio exponencial (queda constante em % ao mes)
        0 < b < 1     -> declinio hiperbolico (o mais comum na pratica)
        b = 1         -> declinio harmonico (o mais lento dos tres)

    O estudante mexe na vazao inicial, na taxa de declinio e no fator b, e
    ve como a curva muda e quando o poco atinge a vazao economica limite
    (a partir da qual ja nao compensa mais operar o poco).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def vazao_arps(qi: float, di: float, b: float, tempos: np.ndarray) -> np.ndarray:
    """
    Calcula a vazao ao longo do tempo pelo modelo generalizado de Arps.

    qi: vazao inicial (bbl/dia)
    di: taxa de declinio inicial (fração ao ano, ex: 0.30 = 30%/ano)
    b: fator de declinio (0 = exponencial, 1 = harmonico, entre 0 e 1 = hiperbolico)
    tempos: array de tempo em anos
    """
    if b == 0:
        return qi * np.exp(-di * tempos)
    return qi / np.power(1 + b * di * tempos, 1 / b)


def tempo_ate_limite(qi: float, di: float, b: float, vazao_limite: float) -> float | None:
    """Estima em quantos anos a produção atinge a vazao economica limite."""
    if vazao_limite >= qi:
        return 0.0
    if b == 0:
        if di <= 0:
            return None
        return float(np.log(qi / vazao_limite) / di)
    razao = qi / vazao_limite
    if razao <= 1:
        return 0.0
    return float((razao ** b - 1) / (b * di))


def render():
    st.header("produção: curva de declinio (Arps)")
    st.markdown(
        "Ajuste a vazao inicial, a taxa de declinio e o fator **b** e veja "
        "como a produção do poco cai ao longo dos anos em cada modelo."
    )

    col_controles, col_grafico = st.columns([1, 2])

    with col_controles:
        qi = st.slider("Vazao inicial (bbl/dia)", 100, 5000, 1200, step=50)
        di = st.slider(
            "Taxa de declinio inicial (% ao ano)", 5, 80, 30, step=1,
            help="Quao rapido a produção cai logo no inicio da vida do poco.",
        ) / 100
        vazao_limite = st.slider(
            "Vazao economica limite (bbl/dia)", 10, 500, 100, step=10,
            help="Abaixo disso, o poco deixa de ser economicamente viavel.",
        )
        horizonte = st.slider("Horizonte de analise (anos)", 5, 40, 20)

    tempos = np.linspace(0, horizonte, 300)

    modelos = {
        "Exponencial (b=0)": (0.0, "#378ADD"),
        "Hiperbolico (b=0.5)": (0.5, "#0F6E56"),
        "Harmonico (b=1)": (1.0, "#D85A30"),
    }

    with col_grafico:
        fig = go.Figure()
        for nome, (b, cor) in modelos.items():
            vazoes = vazao_arps(qi, di, b, tempos)
            fig.add_trace(go.Scatter(x=tempos, y=vazoes, name=nome, line=dict(color=cor, width=2.5)))

        fig.add_hline(
            y=vazao_limite, line=dict(color="#888780", dash="dot"),
            annotation_text="vazao economica limite",
        )
        fig.update_xaxes(title="Tempo (anos)")
        fig.update_yaxes(title="Vazao (bbl/dia)")
        fig.update_layout(
            height=460,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            margin=dict(l=10, r=10, t=30, b=10),
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_controles:
        st.markdown("**Quando cada modelo atinge o limite economico:**")
        linhas = []
        for nome, (b, _) in modelos.items():
            anos = tempo_ate_limite(qi, di, b, vazao_limite)
            texto = f"{anos:.1f} anos" if anos is not None else "nao atinge no periodo"
            linhas.append({"Modelo": nome, "Tempo ate o limite": texto})
        st.dataframe(pd.DataFrame(linhas), hide_index=True, use_container_width=True)

    with st.expander("Ver as formulas"):
        st.latex(r"q(t) = q_i \cdot e^{-D_i t} \quad \text{(exponencial, } b=0 \text{)}")
        st.latex(r"q(t) = \frac{q_i}{(1 + b D_i t)^{1/b}} \quad \text{(hiperbolico/harmonico)}")
