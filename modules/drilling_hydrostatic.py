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

from modules import export_utils, i18n, query_state as qs, quiz

CONSTANTE_GRADIENTE = 0.052  # psi por ft, por ppg de peso de lama

# Ordem fixa das situações possíveis — usada tanto para classificar quanto
# para montar a pergunta de múltipla escolha do quiz (o índice da situação
# atual é a resposta certa).
SITUACOES = ["seguro", "risco_kick", "risco_perda_circulacao"]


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


TEXTOS = {
    "pt": {
        "titulo": "Perfuração: pressão hidrostática e peso de lama",
        "intro": (
            "Ajuste o **peso de lama** e a **profundidade** e veja se o poço fica "
            "numa janela segura de perfuração, entre a pressão de poros e a "
            "pressão de fratura da formação."
        ),
        "slider_prof": "Profundidade do poço (ft)",
        "slider_mw": "Peso de lama (ppg)",
        "slider_pp": "Gradiente de pressão de poros (ppg equivalente)",
        "slider_pp_help": "Pressão natural do fluido dentro da formação, em peso de lama equivalente.",
        "slider_fp": "Gradiente de pressão de fratura (ppg equivalente)",
        "slider_fp_help": "Pressão que, se ultrapassada, racha a formação.",
        "alerta_kick": (
            "Risco de KICK: o peso de lama está abaixo da pressão de poros. "
            "Fluido da formação pode invadir o poço."
        ),
        "alerta_perda": (
            "Risco de PERDA DE CIRCULAÇÃO: o peso de lama está acima da "
            "pressão de fratura. A formação pode rachar e a lama se perde."
        ),
        "alerta_seguro": "Janela segura: a pressão do poço está entre poros e fratura.",
        "metrica": "Pressão hidrostática no fundo (psi)",
        "trace_poros": "Pressão de poros",
        "trace_fratura": "Pressão de fratura",
        "trace_poco": "Pressão do poço (lama)",
        "eixo_prof": "Profundidade (ft)",
        "eixo_pressao": "Pressão (psi)",
        "exp_formula": "Ver a fórmula e um exemplo passo a passo",
        "formula_texto": "Com o peso de lama atual ({mw:.1f} ppg) e a profundidade atual ({prof:,} ft):",
        "exp_glossario": "Glossário rápido",
        "glossario": """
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
            """,
        "exp_pratica": "Por que isso importa na prática",
        "pratica": """
            Na indústria, a janela operacional (a distância entre pressão de
            poros e pressão de fratura) costuma ser bem mais estreita do que
            os estudantes imaginam no início — em poços profundos, às vezes
            é de apenas 0,5 a 1,0 ppg de diferença. Isso explica por que o
            controle de peso de lama é monitorado constantemente durante a
            perfuração, e por que decisões sobre profundidade de
            assentamento de revestimento (onde a coluna de perfuração muda
            de diâmetro) são planejadas exatamente para não deixar essa
            janela fechar antes de chegar à próxima etapa do poço.
            """,
        "exp_quiz": "📝 Exercícios",
        "quiz_situacoes": ["Zona segura", "Risco de kick", "Risco de perda de circulação"],
        "quiz_q1": "Nos valores atuais dos controles, em que situação está o poço?",
        "quiz_q1_explicacao": (
            "A pressão do poço no fundo é {p_poco:,.0f} psi, contra {p_poros:,.0f} psi "
            "de poros e {p_fratura:,.0f} psi de fratura."
        ),
        "quiz_q2": (
            "Se a pressão de poros da formação aumentar, o que precisa acontecer com "
            "o peso de lama para manter a janela segura?"
        ),
        "quiz_q2_opcoes": ["Aumentar", "Diminuir", "Não precisa mudar"],
        "quiz_q2_correta": 0,
        "quiz_q2_explicacao": (
            "A pressão de poros é o \"piso\" da janela operacional — se ela sobe, o peso "
            "de lama precisa subir junto para não cair em risco de kick."
        ),
        "quiz_q3": "Qual a pressão hidrostática (psi) para peso de lama = 10,0 ppg e profundidade = 5000 ft?",
        "quiz_q3_certo": "Certo!",
        "quiz_q3_errado": "Esperado algo perto de",
        "exp_export": "⬇️ Exportar esta sessão",
        "export_intro": "Baixe os dados desta simulação para anexar a um relatório ou tarefa.",
        "csv_botao": "⬇️ Baixar dados do gráfico (CSV)",
        "pdf_botao": "⬇️ Baixar relatório (PDF)",
        "pdf_subtitulo": "Relatório de sessão de estudo — Pressão hidrostática",
        "pdf_situacao_rotulo": "Situação",
        "pdf_situacao": {
            "seguro": "Zona segura",
            "risco_kick": "Risco de kick",
            "risco_perda_circulacao": "Risco de perda de circulação",
        },
        "pdf_nota": "Modelo educacional — fórmula padrão da indústria em unidades de campo (0,052 psi/ft por ppg).",
    },
    "en": {
        "titulo": "Drilling: hydrostatic pressure and mud weight",
        "intro": (
            "Adjust the **mud weight** and the **depth** and see whether the well stays "
            "within a safe drilling window, between the pore pressure and the "
            "fracture pressure of the formation."
        ),
        "slider_prof": "Well depth (ft)",
        "slider_mw": "Mud weight (ppg)",
        "slider_pp": "Pore pressure gradient (ppg equivalent)",
        "slider_pp_help": "Natural pressure of the fluid inside the formation, in equivalent mud weight.",
        "slider_fp": "Fracture pressure gradient (ppg equivalent)",
        "slider_fp_help": "Pressure above which the formation fractures.",
        "alerta_kick": (
            "KICK risk: mud weight is below pore pressure. "
            "Formation fluid may flow into the well."
        ),
        "alerta_perda": (
            "LOST CIRCULATION risk: mud weight is above fracture pressure. "
            "The formation may fracture and mud is lost into it."
        ),
        "alerta_seguro": "Safe window: wellbore pressure sits between pore and fracture pressure.",
        "metrica": "Bottomhole hydrostatic pressure (psi)",
        "trace_poros": "Pore pressure",
        "trace_fratura": "Fracture pressure",
        "trace_poco": "Wellbore pressure (mud)",
        "eixo_prof": "Depth (ft)",
        "eixo_pressao": "Pressure (psi)",
        "exp_formula": "See the formula and a step-by-step example",
        "formula_texto": "With the current mud weight ({mw:.1f} ppg) and current depth ({prof:,} ft):",
        "exp_glossario": "Quick glossary",
        "glossario": """
            - **Mud weight:** density of the drilling fluid, measured in ppg
              (pounds per gallon). The heavier the mud, the more pressure it
              exerts at a given depth.
            - **Pore pressure:** natural pressure of the fluid contained in the
              formation's rock pores. It's the "floor" of the operating window.
            - **Fracture pressure:** pressure above which the formation rock
              fractures. It's the "ceiling" of the operating window.
            - **Kick:** unwanted influx of formation fluid into the well, because
              mud pressure fell below pore pressure.
            - **Lost circulation:** loss of mud into the formation, because mud
              pressure exceeded fracture pressure.
            """,
        "exp_pratica": "Why this matters in practice",
        "pratica": """
            In the industry, the operating window (the gap between pore pressure
            and fracture pressure) tends to be much narrower than students expect
            at first — in deep wells, it's sometimes only 0.5 to 1.0 ppg wide.
            That's why mud weight control is monitored constantly during
            drilling, and why casing setting depth decisions (where the drilling
            string changes diameter) are planned specifically so that window
            doesn't close before reaching the next stage of the well.
            """,
        "exp_quiz": "📝 Exercises",
        "quiz_situacoes": ["Safe zone", "Kick risk", "Lost circulation risk"],
        "quiz_q1": "With the current control values, what situation is the well in?",
        "quiz_q1_explicacao": (
            "Bottomhole wellbore pressure is {p_poco:,.0f} psi, against {p_poros:,.0f} psi "
            "of pore pressure and {p_fratura:,.0f} psi of fracture pressure."
        ),
        "quiz_q2": (
            "If the formation's pore pressure increases, what needs to happen to "
            "the mud weight to keep the window safe?"
        ),
        "quiz_q2_opcoes": ["Increase", "Decrease", "No change needed"],
        "quiz_q2_correta": 0,
        "quiz_q2_explicacao": (
            "Pore pressure is the \"floor\" of the operating window — if it rises, mud "
            "weight must rise with it or the well falls into kick risk."
        ),
        "quiz_q3": "What's the hydrostatic pressure (psi) for mud weight = 10.0 ppg and depth = 5000 ft?",
        "quiz_q3_certo": "Correct!",
        "quiz_q3_errado": "Expected something close to",
        "exp_export": "⬇️ Export this session",
        "export_intro": "Download this simulation's data to attach to a report or assignment.",
        "csv_botao": "⬇️ Download chart data (CSV)",
        "pdf_botao": "⬇️ Download report (PDF)",
        "pdf_subtitulo": "Study session report — Hydrostatic pressure",
        "pdf_situacao_rotulo": "Situation",
        "pdf_situacao": {
            "seguro": "Safe zone",
            "risco_kick": "Kick risk",
            "risco_perda_circulacao": "Lost circulation risk",
        },
        "pdf_nota": "Educational model — standard industry field-unit formula (0.052 psi/ft per ppg).",
    },
}


def render():
    lang = i18n.get_lang()
    T = TEXTOS[lang]

    st.header(T["titulo"])
    st.markdown(T["intro"])

    col_controles, col_grafico = st.columns([1, 2])

    with col_controles:
        profundidade_max = st.slider(
            T["slider_prof"], min_value=1000, max_value=15000,
            value=qs.get_int("hid_prof", 8000), step=500,
        )
        peso_lama = st.slider(
            T["slider_mw"], min_value=8.0, max_value=18.0,
            value=qs.get_float("hid_mw", 11.0), step=0.1,
        )
        gradiente_poros = st.slider(
            T["slider_pp"], min_value=8.0, max_value=14.0,
            value=qs.get_float("hid_pp", 9.5), step=0.1, help=T["slider_pp_help"],
        )
        gradiente_fratura = st.slider(
            T["slider_fp"], min_value=12.0, max_value=20.0,
            value=qs.get_float("hid_fp", 15.0), step=0.1, help=T["slider_fp_help"],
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

    situacao = classificar_janela(pressao_poco[-1], pressao_poros[-1], pressao_fratura[-1])

    with col_controles:
        if situacao == "risco_kick":
            st.error(T["alerta_kick"])
        elif situacao == "risco_perda_circulacao":
            st.error(T["alerta_perda"])
        else:
            st.success(T["alerta_seguro"])

        st.metric(T["metrica"], f"{pressao_poco[-1]:,.0f}")

    with col_grafico:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=pressao_poros, y=profundidades, name=T["trace_poros"],
            line=dict(color="#D85A30", dash="dash"),
        ))
        fig.add_trace(go.Scatter(
            x=pressao_fratura, y=profundidades, name=T["trace_fratura"],
            line=dict(color="#993556", dash="dash"),
        ))
        fig.add_trace(go.Scatter(
            x=pressao_poco, y=profundidades, name=T["trace_poco"],
            line=dict(color="#0F6E56", width=3),
        ))
        fig.update_yaxes(autorange="reversed", title=T["eixo_prof"])
        fig.update_xaxes(title=T["eixo_pressao"])
        fig.update_layout(
            height=480,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            margin=dict(l=10, r=10, t=30, b=10),
        )
        st.plotly_chart(fig, width='stretch')

    with st.expander(T["exp_formula"]):
        st.latex(r"P_{hidrostática} = 0{,}052 \times PL_{(ppg)} \times H_{(ft)}")
        st.markdown(
            T["formula_texto"].format(mw=peso_lama, prof=profundidade_max)
            + f"\n\n`P = 0.052 x {peso_lama:.1f} x {profundidade_max:,} = ` **{pressao_poco[-1]:,.0f} psi**"
        )

    with st.expander(T["exp_glossario"]):
        st.markdown(T["glossario"])

    with st.expander(T["exp_pratica"]):
        st.markdown(T["pratica"])

    with st.expander(T["exp_quiz"]):
        correta_q1 = SITUACOES.index(situacao)
        quiz.multipla_escolha(
            T["quiz_q1"], T["quiz_situacoes"], correta_q1,
            T["quiz_q1_explicacao"].format(
                p_poco=pressao_poco[-1], p_poros=pressao_poros[-1], p_fratura=pressao_fratura[-1],
            ),
            key="hid_quiz_q1",
        )
        st.divider()
        quiz.multipla_escolha(
            T["quiz_q2"], T["quiz_q2_opcoes"], T["quiz_q2_correta"], T["quiz_q2_explicacao"],
            key="hid_quiz_q2",
        )
        st.divider()
        quiz.numerica(
            T["quiz_q3"], resposta_certa=pressao_hidrostatica(10.0, 5000), tolerancia=25,
            unidade="psi", key="hid_quiz_q3", casas=0,
            certo_msg=T["quiz_q3_certo"], errado_msg=T["quiz_q3_errado"],
        )

    with st.expander(T["exp_export"]):
        st.caption(T["export_intro"])
        df = pd.DataFrame({
            "profundidade_ft": profundidades,
            "pressao_poco_psi": pressao_poco,
            "pressao_poros_psi": pressao_poros,
            "pressao_fratura_psi": pressao_fratura,
        })
        export_utils.csv_download_button(df, "openrig_hidrostatica.csv", T["csv_botao"])

        pdf_bytes = export_utils.gerar_pdf(
            titulo=f"OpenRig — {T['titulo']}",
            subtitulo=T["pdf_subtitulo"],
            parametros=[
                (T["slider_prof"], f"{profundidade_max:,} ft"),
                (T["slider_mw"], f"{peso_lama:.1f} ppg"),
                (T["slider_pp"], f"{gradiente_poros:.1f} ppg"),
                (T["slider_fp"], f"{gradiente_fratura:.1f} ppg"),
            ],
            resultados=[
                (T["metrica"], f"{pressao_poco[-1]:,.0f} psi"),
                (T["pdf_situacao_rotulo"], T["pdf_situacao"][situacao]),
            ],
            nota=T["pdf_nota"],
        )
        export_utils.pdf_download_button(pdf_bytes, "openrig_hidrostatica.pdf", T["pdf_botao"])
