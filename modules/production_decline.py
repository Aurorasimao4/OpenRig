"""
Módulo de produção: curva de declínio de Arps.

Conceito ensinado:
    A vazão de produção de um poço de petróleo cai ao longo do tempo. Arps
    (1945) descreveu esse comportamento com 3 modelos, controlados por um
    parâmetro "b" (fator de declínio):

        b = 0         -> declínio exponencial (queda constante em % ao mês)
        0 < b < 1     -> declínio hiperbólico (o mais comum na prática)
        b = 1         -> declínio harmônico (o mais lento dos três)

    O estudante mexe na vazão inicial, na taxa de declínio e no fator b, e
    vê como a curva muda e quando o poço atinge a vazão econômica limite
    (a partir da qual já não compensa mais operar o poço).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules import query_state as qs


def vazao_arps(qi: float, di: float, b: float, tempos: np.ndarray) -> np.ndarray:
    """
    Calcula a vazão ao longo do tempo pelo modelo generalizado de Arps.

    qi: vazão inicial (bbl/dia)
    di: taxa de declínio inicial (fração ao ano, ex: 0.30 = 30%/ano)
    b: fator de declínio (0 = exponencial, 1 = harmônico, entre 0 e 1 = hiperbólico)
    tempos: array de tempo em anos
    """
    if b == 0:
        return qi * np.exp(-di * tempos)
    return qi / np.power(1 + b * di * tempos, 1 / b)


def tempo_ate_limite(qi: float, di: float, b: float, vazao_limite: float) -> float | None:
    """Estima em quantos anos a produção atinge a vazão econômica limite."""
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
    st.header("Produção: curva de declínio (Arps)")
    st.markdown(
        "Ajuste a vazão inicial, a taxa de declínio e o fator **b** e veja "
        "como a produção do poço cai ao longo dos anos em cada modelo."
    )

    col_controles, col_grafico = st.columns([1, 2])

    with col_controles:
        qi = st.slider(
            "Vazão inicial (bbl/dia)", 100, 5000, qs.get_int("dec_qi", 1200), step=50
        )
        di_percent = st.slider(
            "Taxa de declínio inicial (% ao ano)", 5, 80, qs.get_int("dec_di", 30), step=1,
            help="Quão rápido a produção cai logo no início da vida do poço.",
        )
        di = di_percent / 100
        vazao_limite = st.slider(
            "Vazão econômica limite (bbl/dia)", 10, 500, qs.get_int("dec_qlim", 100), step=10,
            help="Abaixo disso, o poço deixa de ser economicamente viável.",
        )
        horizonte = st.slider(
            "Horizonte de análise (anos)", 5, 40, qs.get_int("dec_hz", 20)
        )
        qs.set_params(dec_qi=qi, dec_di=di_percent, dec_qlim=vazao_limite, dec_hz=horizonte)
        qs.share_caption()

    tempos = np.linspace(0, horizonte, 300)

    modelos = {
        "Exponencial (b=0)": (0.0, "#378ADD"),
        "Hiperbólico (b=0.5)": (0.5, "#0F6E56"),
        "Harmônico (b=1)": (1.0, "#D85A30"),
    }

    with col_grafico:
        fig = go.Figure()
        for nome, (b, cor) in modelos.items():
            vazoes = vazao_arps(qi, di, b, tempos)
            fig.add_trace(go.Scatter(x=tempos, y=vazoes, name=nome, line=dict(color=cor, width=2.5)))

        fig.add_hline(
            y=vazao_limite, line=dict(color="#888780", dash="dot"),
            annotation_text="vazão econômica limite",
        )
        fig.update_xaxes(title="Tempo (anos)")
        fig.update_yaxes(title="Vazão (bbl/dia)")
        fig.update_layout(
            height=460,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            margin=dict(l=10, r=10, t=30, b=10),
        )
        st.plotly_chart(fig, width='stretch')

    with col_controles:
        st.markdown("**Quando cada modelo atinge o limite econômico:**")
        linhas = []
        for nome, (b, _) in modelos.items():
            anos = tempo_ate_limite(qi, di, b, vazao_limite)
            texto = f"{anos:.1f} anos" if anos is not None else "não atinge no período"
            linhas.append({"Modelo": nome, "Tempo até o limite": texto})
        st.dataframe(pd.DataFrame(linhas), hide_index=True, width='stretch')

    with st.expander("Ver as fórmulas"):
        st.latex(r"q(t) = q_i \cdot e^{-D_i t} \quad \text{(exponencial, } b=0 \text{)}")
        st.latex(r"q(t) = \frac{q_i}{(1 + b D_i t)^{1/b}} \quad \text{(hiperbólico/harmônico)}")

    with st.expander("Glossário rápido"):
        st.markdown(
            """
            - **Vazão inicial (qi):** produção do poço logo no início, no
              chamado "pico" de produção.
            - **Taxa de declínio (Di):** velocidade com que a vazão cai no
              início da vida do poço, normalmente expressa em % ao ano.
            - **Fator b:** controla o formato da curva. Quanto mais próximo
              de 1, mais devagar a produção cai com o tempo.
            - **Vazão econômica limite:** vazão mínima que ainda cobre os
              custos de operar o poço. Abaixo disso, o poço é abandonado ou
              tem sua produção interrompida.
            - **EUR (Estimated Ultimate Recovery):** volume total que se
              espera recuperar do poço ao longo de toda a sua vida, calculado
              integrando a curva de declínio até a vazão limite.
            """
        )

    with st.expander("Por que isso importa na prática"):
        st.markdown(
            """
            A escolha do modelo de declínio certo (exponencial, hiperbólico
            ou harmônico) afeta diretamente a estimativa de reservas
            recuperáveis de um poço — e essa estimativa entra em decisões de
            investimento, avaliação de ativos e planejamento de novos poços.
            Usar um modelo hiperbólico quando o comportamento real do poço é
            mais próximo do exponencial, por exemplo, tende a superestimar a
            produção futura. Por isso, engenheiros de reservatório costumam
            ajustar os três modelos aos dados históricos reais de produção
            antes de escolher qual usar para prever o futuro do poço.
            """
        )
