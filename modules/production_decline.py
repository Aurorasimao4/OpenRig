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

from modules import export_utils, i18n, query_state as qs, quiz

# Ordem fixa dos três modelos: chave interna -> (b, cor). Os nomes exibidos
# vêm de TEXTOS[lang]["modelos"], na mesma ordem.
MODELOS = {"exp": (0.0, "#378ADD"), "hip": (0.5, "#0F6E56"), "harm": (1.0, "#D85A30")}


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


TEXTOS = {
    "pt": {
        "titulo": "Produção: curva de declínio (Arps)",
        "intro": (
            "Ajuste a vazão inicial, a taxa de declínio e o fator **b** e veja "
            "como a produção do poço cai ao longo dos anos em cada modelo."
        ),
        "slider_qi": "Vazão inicial (bbl/dia)",
        "slider_di": "Taxa de declínio inicial (% ao ano)",
        "slider_di_help": "Quão rápido a produção cai logo no início da vida do poço.",
        "slider_qlim": "Vazão econômica limite (bbl/dia)",
        "slider_qlim_help": "Abaixo disso, o poço deixa de ser economicamente viável.",
        "slider_hz": "Horizonte de análise (anos)",
        "modelos": {"exp": "Exponencial (b=0)", "hip": "Hiperbólico (b=0.5)", "harm": "Harmônico (b=1)"},
        "hline_texto": "vazão econômica limite",
        "eixo_tempo": "Tempo (anos)",
        "eixo_vazao": "Vazão (bbl/dia)",
        "tabela_titulo": "**Quando cada modelo atinge o limite econômico:**",
        "tabela_col_modelo": "Modelo",
        "tabela_col_tempo": "Tempo até o limite",
        "nao_atinge": "não atinge no período",
        "anos_sufixo": "anos",
        "exp_formula": "Ver as fórmulas",
        "exp_glossario": "Glossário rápido",
        "glossario": """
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
            """,
        "exp_pratica": "Por que isso importa na prática",
        "pratica": """
            A escolha do modelo de declínio certo (exponencial, hiperbólico
            ou harmônico) afeta diretamente a estimativa de reservas
            recuperáveis de um poço — e essa estimativa entra em decisões de
            investimento, avaliação de ativos e planejamento de novos poços.
            Usar um modelo hiperbólico quando o comportamento real do poço é
            mais próximo do exponencial, por exemplo, tende a superestimar a
            produção futura. Por isso, engenheiros de reservatório costumam
            ajustar os três modelos aos dados históricos reais de produção
            antes de escolher qual usar para prever o futuro do poço.
            """,
        "exp_quiz": "📝 Exercícios",
        "quiz_q1": "Para os mesmos qi e Di, qual dos três modelos leva mais tempo para atingir o limite econômico?",
        "quiz_q1_correta": 2,
        "quiz_q1_explicacao": (
            "O harmônico (b=1) é o mais lento dos três a declinar — por isso, para "
            "atingir o mesmo limite, ele demora mais que o hiperbólico e o exponencial."
        ),
        "quiz_q2": "Nos valores atuais dos controles, quantos dos três modelos já atingem o limite econômico dentro do horizonte escolhido?",
        "quiz_q2_opcoes": ["Nenhum", "Só o exponencial", "Exponencial e hiperbólico", "Os três modelos"],
        "quiz_q2_explicacao": (
            "O exponencial declina mais rápido, depois o hiperbólico, depois o "
            "harmônico — por isso, se algum atinge o limite, é sempre nessa ordem."
        ),
        "quiz_q3": "Qual a vazão (bbl/dia) em t=2 anos pelo modelo exponencial, com qi=1000 bbl/dia e Di=30%/ano?",
        "quiz_q3_certo": "Certo!",
        "quiz_q3_errado": "Esperado algo perto de",
        "exp_export": "⬇️ Exportar esta sessão",
        "export_intro": "Baixe os dados desta simulação para anexar a um relatório ou tarefa.",
        "csv_botao": "⬇️ Baixar curvas de declínio (CSV)",
        "pdf_botao": "⬇️ Baixar relatório (PDF)",
        "pdf_subtitulo": "Relatório de sessão de estudo — Curva de declínio (Arps)",
        "pdf_nota": "Modelo clássico de Arps (1945) para declínio de produção em poços de petróleo.",
    },
    "en": {
        "titulo": "Production: decline curve (Arps)",
        "intro": (
            "Adjust the initial rate, the decline rate and the **b** factor and see "
            "how the well's production falls over the years in each model."
        ),
        "slider_qi": "Initial rate (bbl/day)",
        "slider_di": "Initial decline rate (% per year)",
        "slider_di_help": "How fast production falls early in the well's life.",
        "slider_qlim": "Economic limit rate (bbl/day)",
        "slider_qlim_help": "Below this, the well stops being economically viable.",
        "slider_hz": "Analysis horizon (years)",
        "modelos": {"exp": "Exponential (b=0)", "hip": "Hyperbolic (b=0.5)", "harm": "Harmonic (b=1)"},
        "hline_texto": "economic limit rate",
        "eixo_tempo": "Time (years)",
        "eixo_vazao": "Rate (bbl/day)",
        "tabela_titulo": "**When each model reaches the economic limit:**",
        "tabela_col_modelo": "Model",
        "tabela_col_tempo": "Time to limit",
        "nao_atinge": "not reached in the period",
        "anos_sufixo": "years",
        "exp_formula": "See the formulas",
        "exp_glossario": "Quick glossary",
        "glossario": """
            - **Initial rate (qi):** the well's production right at the start,
              the so-called production "peak".
            - **Decline rate (Di):** how fast the rate falls early in the
              well's life, usually expressed as % per year.
            - **b factor:** controls the shape of the curve. The closer to 1,
              the slower production falls over time.
            - **Economic limit rate:** the minimum rate that still covers the
              cost of operating the well. Below this, the well is abandoned or
              shut in.
            - **EUR (Estimated Ultimate Recovery):** total volume expected to
              be recovered from the well over its whole life, calculated by
              integrating the decline curve down to the limit rate.
            """,
        "exp_pratica": "Why this matters in practice",
        "pratica": """
            Choosing the right decline model (exponential, hyperbolic or
            harmonic) directly affects the estimate of a well's recoverable
            reserves — and that estimate feeds into investment decisions, asset
            valuation and new-well planning. Using a hyperbolic model when the
            well's real behavior is closer to exponential, for example, tends
            to overestimate future production. That's why reservoir engineers
            usually fit all three models to real historical production data
            before choosing which one to use to forecast the well's future.
            """,
        "exp_quiz": "📝 Exercises",
        "quiz_q1": "For the same qi and Di, which of the three models takes longest to reach the economic limit?",
        "quiz_q1_correta": 2,
        "quiz_q1_explicacao": (
            "Harmonic (b=1) is the slowest of the three to decline — so it takes "
            "longer than hyperbolic and exponential to hit the same limit."
        ),
        "quiz_q2": "With the current control values, how many of the three models reach the economic limit within the chosen horizon?",
        "quiz_q2_opcoes": ["None", "Only exponential", "Exponential and hyperbolic", "All three"],
        "quiz_q2_explicacao": (
            "Exponential declines fastest, then hyperbolic, then harmonic — so "
            "whichever ones reach the limit always do so in that order."
        ),
        "quiz_q3": "What's the rate (bbl/day) at t=2 years under the exponential model, with qi=1000 bbl/day and Di=30%/year?",
        "quiz_q3_certo": "Correct!",
        "quiz_q3_errado": "Expected something close to",
        "exp_export": "⬇️ Export this session",
        "export_intro": "Download this simulation's data to attach to a report or assignment.",
        "csv_botao": "⬇️ Download decline curves (CSV)",
        "pdf_botao": "⬇️ Download report (PDF)",
        "pdf_subtitulo": "Study session report — Decline curve (Arps)",
        "pdf_nota": "Classic Arps (1945) model for oil well production decline.",
    },
}


def render():
    lang = i18n.get_lang()
    T = TEXTOS[lang]

    st.header(T["titulo"])
    st.markdown(T["intro"])

    col_controles, col_grafico = st.columns([1, 2])

    with col_controles:
        qi = st.slider(T["slider_qi"], 100, 5000, qs.get_int("dec_qi", 1200), step=50)
        di_percent = st.slider(
            T["slider_di"], 5, 80, qs.get_int("dec_di", 30), step=1, help=T["slider_di_help"],
        )
        di = di_percent / 100
        vazao_limite = st.slider(
            T["slider_qlim"], 10, 500, qs.get_int("dec_qlim", 100), step=10, help=T["slider_qlim_help"],
        )
        horizonte = st.slider(T["slider_hz"], 5, 40, qs.get_int("dec_hz", 20))
        qs.set_params(dec_qi=qi, dec_di=di_percent, dec_qlim=vazao_limite, dec_hz=horizonte)
        qs.share_caption()

    tempos = np.linspace(0, horizonte, 300)
    nomes_modelos = T["modelos"]

    with col_grafico:
        fig = go.Figure()
        for chave, (b, cor) in MODELOS.items():
            vazoes = vazao_arps(qi, di, b, tempos)
            fig.add_trace(go.Scatter(x=tempos, y=vazoes, name=nomes_modelos[chave], line=dict(color=cor, width=2.5)))

        fig.add_hline(
            y=vazao_limite, line=dict(color="#888780", dash="dot"),
            annotation_text=T["hline_texto"],
        )
        fig.update_xaxes(title=T["eixo_tempo"])
        fig.update_yaxes(title=T["eixo_vazao"])
        fig.update_layout(
            height=460,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            margin=dict(l=10, r=10, t=30, b=10),
        )
        st.plotly_chart(fig, width='stretch')

    tempos_ate_limite = {
        chave: tempo_ate_limite(qi, di, b, vazao_limite) for chave, (b, _) in MODELOS.items()
    }

    with col_controles:
        st.markdown(T["tabela_titulo"])
        linhas = []
        for chave in MODELOS:
            anos = tempos_ate_limite[chave]
            texto = f"{anos:.1f} {T['anos_sufixo']}" if anos is not None else T["nao_atinge"]
            linhas.append({T["tabela_col_modelo"]: nomes_modelos[chave], T["tabela_col_tempo"]: texto})
        st.dataframe(pd.DataFrame(linhas), hide_index=True, width='stretch')

    with st.expander(T["exp_formula"]):
        st.latex(r"q(t) = q_i \cdot e^{-D_i t} \quad \text{(exponencial, } b=0 \text{)}")
        st.latex(r"q(t) = \frac{q_i}{(1 + b D_i t)^{1/b}} \quad \text{(hiperbólico/harmônico)}")

    with st.expander(T["exp_glossario"]):
        st.markdown(T["glossario"])

    with st.expander(T["exp_pratica"]):
        st.markdown(T["pratica"])

    with st.expander(T["exp_quiz"]):
        quiz.multipla_escolha(
            T["quiz_q1"], list(nomes_modelos.values()), T["quiz_q1_correta"], T["quiz_q1_explicacao"],
            key="dec_quiz_q1",
        )
        st.divider()
        num_atingem = sum(
            1 for chave in MODELOS
            if tempos_ate_limite[chave] is not None and tempos_ate_limite[chave] <= horizonte
        )
        quiz.multipla_escolha(
            T["quiz_q2"], T["quiz_q2_opcoes"], num_atingem, T["quiz_q2_explicacao"],
            key="dec_quiz_q2",
        )
        st.divider()
        quiz.numerica(
            T["quiz_q3"], resposta_certa=float(vazao_arps(1000, 0.30, 0.0, np.array([2.0]))[0]),
            tolerancia=15, unidade="bbl/dia" if lang == "pt" else "bbl/day",
            key="dec_quiz_q3", casas=0,
            certo_msg=T["quiz_q3_certo"], errado_msg=T["quiz_q3_errado"],
        )

    with st.expander(T["exp_export"]):
        st.caption(T["export_intro"])
        df = pd.DataFrame({"tempo_anos": tempos})
        for chave, (b, _) in MODELOS.items():
            df[f"vazao_{chave}_bbl_dia"] = vazao_arps(qi, di, b, tempos)
        export_utils.csv_download_button(df, "openrig_declinio.csv", T["csv_botao"])

        pdf_bytes = export_utils.gerar_pdf(
            titulo=f"OpenRig — {T['titulo']}",
            subtitulo=T["pdf_subtitulo"],
            parametros=[
                (T["slider_qi"], f"{qi:,} bbl/dia"),
                (T["slider_di"], f"{di_percent}% /ano"),
                (T["slider_qlim"], f"{vazao_limite:,} bbl/dia"),
                (T["slider_hz"], f"{horizonte} anos"),
            ],
            resultados=[
                (nomes_modelos[chave], f"{tempos_ate_limite[chave]:.1f} anos" if tempos_ate_limite[chave] is not None else T["nao_atinge"])
                for chave in MODELOS
            ],
            nota=T["pdf_nota"],
        )
        export_utils.pdf_download_button(pdf_bytes, "openrig_declinio.pdf", T["pdf_botao"])
