"""
Módulo de perfuração: pressão hidrostática e peso de lama.

Conceito ensinado:
    A coluna de fluido de perfuração (lama) dentro do poço gera uma pressão
    contra as paredes da formação. Essa pressão precisa ficar entre a pressão
    de poros (senão há influxo de fluido da formação -> "kick") e a pressão
    de fratura (senão a formação racha e perdemos lama -> "perda de circulação").

    O engenheiro controla essa pressão ajustando o PESO DE LAMA (densidade
    do fluido). Este simulador deixa o estudante mexer no peso de lama e na
    profundidade, e ver na hora se o poço está em zona segura, em risco de
    kick ou em risco de perda de circulação.

Fórmulas (unidades de campo, comuns na indústria):
    Pressão hidrostática (psi) = 0.052 * peso_lama(ppg) * profundidade(ft)

    0.052 é a constante de conversão padrão da indústria (psi/ft por ppg).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules import query_state as qs

CONSTANTE_GRADIENTE = 0.052  # psi por ft, por ppg de peso de lama


def pressao_hidrostatica(peso_lama_ppg: float, profundidade_ft: float) -> float:
    """Calcula a pressão hidrostática da coluna de lama em psi."""
    return CONSTANTE_GRADIENTE * peso_lama_ppg * profundidade_ft


def gradiente_para_peso_equivalente(gradiente_psi_ft: float) -> float:
    """Converte um gradiente de pressão (psi/ft) para peso de lama equivalente (ppg)."""
    return gradiente_psi_ft / CONSTANTE_GRADIENTE


def classificar_janela(pressao_poco: float, pressao_poros: float, pressao_fratura: float) -> str:
    """Classifica a situação do poço comparando as três pressões."""
    if pressao_poco < pressao_poros:
        return "risco_kick"
    if pressao_poco > pressao_fratura:
        return "risco_perda_circulacao"
    return "seguro"


def render():
    st.header("Perfuração: pressão hidrostática e peso de lama")
    st.markdown(
        "Ajuste o **peso de lama** e a **profundidade** e veja se o poço fica "
        "numa janela segura de perfuração, entre a pressão de poros e a "
        "pressão de fratura da formação."
    )

    col_controles, col_grafico = st.columns([1, 2])

    with col_controles:
        profundidade_max = st.slider(
            "Profundidade do poço (ft)", min_value=1000, max_value=15000,
            value=qs.get_int("hid_prof", 8000), step=500,
        )
        peso_lama = st.slider(
            "Peso de lama (ppg)", min_value=8.0, max_value=18.0,
            value=qs.get_float("hid_mw", 11.0), step=0.1,
        )
        gradiente_poros = st.slider(
            "Gradiente de pressão de poros (ppg equivalente)",
            min_value=8.0, max_value=14.0, value=qs.get_float("hid_pp", 9.5), step=0.1,
            help="Pressão natural do fluido dentro da formação, em peso de lama equivalente.",
        )
        gradiente_fratura = st.slider(
            "Gradiente de pressão de fratura (ppg equivalente)",
            min_value=12.0, max_value=20.0, value=qs.get_float("hid_fp", 15.0), step=0.1,
            help="Pressão que, se ultrapassada, racha a formação.",
        )
        qs.set_params(
            hid_prof=profundidade_max, hid_mw=peso_lama,
            hid_pp=gradiente_poros, hid_fp=gradiente_fratura,
        )
        qs.share_caption()

    profundidades = np.linspace(0, profundidade_max, 200)
    pressao_poco = CONSTANTE_GRADIENTE * peso_lama * profundidades
    pressao_poros = CONSTANTE_GRADIENTE * gradiente_poros * profundidades
    pressao_fratura = CONSTANTE_GRADIENTE * gradiente_fratura * profundidades

    situacao = classificar_janela(
        pressao_poco[-1], pressao_poros[-1], pressao_fratura[-1]
    )

    with col_controles:
        if situacao == "risco_kick":
            st.error(
                "Risco de KICK: o peso de lama está abaixo da pressão de poros. "
                "Fluido da formação pode invadir o poço."
            )
        elif situacao == "risco_perda_circulacao":
            st.error(
                "Risco de PERDA DE CIRCULAÇÃO: o peso de lama está acima da "
                "pressão de fratura. A formação pode rachar e a lama se perde."
            )
        else:
            st.success("Janela segura: a pressão do poço está entre poros e fratura.")

        st.metric("Pressão hidrostática no fundo (psi)", f"{pressao_poco[-1]:,.0f}")

    with col_grafico:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=pressao_poros, y=profundidades, name="Pressão de poros",
            line=dict(color="#D85A30", dash="dash"),
        ))
        fig.add_trace(go.Scatter(
            x=pressao_fratura, y=profundidades, name="Pressão de fratura",
            line=dict(color="#993556", dash="dash"),
        ))
        fig.add_trace(go.Scatter(
            x=pressao_poco, y=profundidades, name="Pressão do poço (lama)",
            line=dict(color="#0F6E56", width=3),
        ))
        fig.update_yaxes(autorange="reversed", title="Profundidade (ft)")
        fig.update_xaxes(title="Pressão (psi)")
        fig.update_layout(
            height=480,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            margin=dict(l=10, r=10, t=30, b=10),
        )
        st.plotly_chart(fig, width='stretch')

    with st.expander("Ver a fórmula e um exemplo passo a passo"):
        st.latex(r"P_{hidrostática} = 0{,}052 \times PL_{(ppg)} \times H_{(ft)}")
        st.markdown(
            f"""
            Com o peso de lama atual ({peso_lama:.1f} ppg) e a profundidade atual
            ({profundidade_max:,} ft):

            `P = 0.052 x {peso_lama:.1f} x {profundidade_max:,} = `
            **{pressao_poco[-1]:,.0f} psi**
            """
        )

    with st.expander("Glossário rápido"):
        st.markdown(
            """
            - **Peso de lama:** densidade do fluido de perfuração, medida em ppg
              (libras por galão). Quanto mais pesada a lama, maior a pressão que
              ela exerce a uma dada profundidade.
            - **Pressão de poros:** pressão natural do fluido contido nos poros
              da rocha da formação. É o "piso" da janela operacional.
            - **Pressão de fratura:** pressão a partir da qual a rocha da
              formação racha. É o "teto" da janela operacional.
            - **Kick:** influxo indesejado de fluido da formação para dentro do
              poço, porque a pressão da lama ficou abaixo da pressão de poros.
            - **Perda de circulação:** perda de lama para dentro da formação,
              porque a pressão da lama ultrapassou a pressão de fratura.
            """
        )

    with st.expander("Por que isso importa na prática"):
        st.markdown(
            """
            Na indústria, a janela operacional (a distância entre pressão de
            poros e pressão de fratura) costuma ser bem mais estreita do que
            os estudantes imaginam no início — em poços profundos, às vezes
            é de apenas 0,5 a 1,0 ppg de diferença. Isso explica por que o
            controle de peso de lama é monitorado constantemente durante a
            perfuração, e por que decisões sobre profundidade de
            assentamento de revestimento (onde a coluna de perfuração muda
            de diâmetro) são planejadas exatamente para não deixar essa
            janela fechar antes de chegar à próxima etapa do poço.
            """
        )
