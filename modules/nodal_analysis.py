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

from modules import export_utils, i18n, query_state as qs, quiz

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


TEXTOS = {
    "pt": {
        "titulo": "Produção: análise nodal simplificada",
        "intro": (
            "Ajuste o reservatório (curva **IPR**) e a coluna de produção (curva "
            "**VLP**) e veja onde elas se cruzam — esse cruzamento é a vazão que "
            "o poço realmente vai produzir, não um valor que se escolhe."
        ),
        "secao_reservatorio": "**Reservatório (IPR — Vogel)**",
        "slider_pr": "Pressão de reservatório, Pr (psi)",
        "slider_qmax": "Potencial máximo, qmax/AOF (bbl/dia)",
        "slider_qmax_help": "Vazão teórica se a pressão de fundo fosse zero (Absolute Open Flow).",
        "secao_coluna": "**Coluna de produção (VLP)**",
        "slider_pwh": "Pressão de cabeça, Pwh (psi)",
        "slider_h": "Profundidade vertical até o canhoneio (ft)",
        "slider_grad": "Gradiente médio do fluido na coluna (psi/ft)",
        "slider_grad_help": "Depende do corte de água e de gás na mistura escoando. Óleo puro ~0,35-0,40 psi/ft.",
        "slider_k": "Coeficiente de perda por atrito",
        "slider_k_help": "Depende do diâmetro da coluna: tubos mais estreitos têm coeficiente maior.",
        "alerta_sem_fluxo": (
            "As curvas não se cruzam dentro da faixa de vazão do reservatório: "
            "a coluna exige mais pressão do que o reservatório consegue entregar "
            "em qualquer vazão. O poço não flui naturalmente nessas condições."
        ),
        "metrica_q": "Vazão de operação",
        "metrica_pwf": "Pwf no ponto de operação",
        "trace_ipr": "IPR (reservatório)",
        "trace_vlp": "VLP (coluna de produção)",
        "trace_ponto": "Ponto de operação",
        "eixo_vazao": "Vazão (bbl/dia)",
        "eixo_pwf": "Pressão de fundo, Pwf (psi)",
        "exp_formula": "Ver as fórmulas",
        "formula_texto": (
            "IPR pelo modelo de Vogel (reservatório saturado). VLP simplificada: "
            "carga estática da coluna de fluido mais uma perda por atrito "
            "aproximada como potência da vazão. Modelo educacional — cálculos "
            "reais de VLP usam correlações multifásicas mais completas."
        ),
        "exp_glossario": "Glossário rápido",
        "glossario": """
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
            """,
        "exp_pratica": "Por que isso importa na prática",
        "pratica": """
            Análise nodal é a ferramenta que engenheiros de produção usam
            para decidir intervenções: se a vazão de operação está baixa
            demais, dá para "puxar" o ponto de operação mudando qualquer
            um dos dois lados — aumentando o diâmetro da coluna (desloca a
            VLP para baixo, exige menos pressão), instalando gas lift ou uma
            bomba (efetivamente reduz a Pwf necessária), ou estimulando o
            reservatório com fraturamento (desloca a IPR para cima). O
            gráfico de análise nodal é exatamente onde essas decisões de
            engenharia são comparadas antes de decidir qual investir.
            """,
        "exp_quiz": "📝 Exercícios",
        "quiz_q1": "Nos valores atuais dos controles, o poço flui naturalmente?",
        "quiz_q1_opcoes": ["Sim, flui naturalmente", "Não, precisaria de elevação artificial"],
        "quiz_q1_explicacao_sim": "Vazão de operação = {q:,.0f} bbl/dia, Pwf = {pwf:,.0f} psi.",
        "quiz_q1_explicacao_nao": "A carga estática da coluna já excede a pressão de reservatório em qualquer vazão.",
        "quiz_q2": (
            "Se você aumentar o diâmetro da coluna de produção (reduzindo o "
            "coeficiente de atrito), o que acontece com a vazão de operação?"
        ),
        "quiz_q2_opcoes": ["Aumenta", "Diminui", "Não muda"],
        "quiz_q2_correta": 0,
        "quiz_q2_explicacao": (
            "Menos atrito desloca a curva VLP para baixo (exige menos Pwf para a "
            "mesma vazão), então o cruzamento com a IPR se desloca para uma vazão maior."
        ),
        "quiz_q3": "Pelo modelo de Vogel, qual a vazão (bbl/dia) para Pr=3000 psi, qmax=2000 bbl/dia e Pwf=1500 psi?",
        "quiz_q3_certo": "Certo!",
        "quiz_q3_errado": "Esperado algo perto de",
        "exp_export": "⬇️ Exportar esta sessão",
        "export_intro": "Baixe os dados desta simulação para anexar a um relatório ou tarefa.",
        "csv_botao": "⬇️ Baixar curvas IPR/VLP (CSV)",
        "pdf_botao": "⬇️ Baixar relatório (PDF)",
        "pdf_subtitulo": "Relatório de sessão de estudo — Análise nodal",
        "pdf_nao_flui": "Poço não flui naturalmente nestas condições",
        "pdf_nota": (
            "Modelo educacional simplificado: IPR de Vogel + VLP com perda por atrito "
            "aproximada como potência da vazão. Cálculos reais usam correlações "
            "multifásicas mais completas (Hagedorn-Brown, Beggs-Brill, etc.)."
        ),
    },
    "en": {
        "titulo": "Production: simplified nodal analysis",
        "intro": (
            "Adjust the reservoir (**IPR** curve) and the production string "
            "(**VLP** curve) and see where they cross — that crossing point is "
            "the rate the well will actually produce, not a value you pick."
        ),
        "secao_reservatorio": "**Reservoir (IPR — Vogel)**",
        "slider_pr": "Reservoir pressure, Pr (psi)",
        "slider_qmax": "Maximum potential, qmax/AOF (bbl/day)",
        "slider_qmax_help": "Theoretical rate if bottomhole pressure were zero (Absolute Open Flow).",
        "secao_coluna": "**Production string (VLP)**",
        "slider_pwh": "Wellhead pressure, Pwh (psi)",
        "slider_h": "True vertical depth to perforations (ft)",
        "slider_grad": "Average fluid gradient in the string (psi/ft)",
        "slider_grad_help": "Depends on water and gas cut in the flowing mixture. Pure oil ~0.35-0.40 psi/ft.",
        "slider_k": "Friction loss coefficient",
        "slider_k_help": "Depends on string diameter: narrower tubing has a higher coefficient.",
        "alerta_sem_fluxo": (
            "The curves don't cross within the reservoir's flow range: the "
            "string demands more pressure than the reservoir can deliver at any "
            "rate. The well doesn't flow naturally under these conditions."
        ),
        "metrica_q": "Operating rate",
        "metrica_pwf": "Pwf at operating point",
        "trace_ipr": "IPR (reservoir)",
        "trace_vlp": "VLP (production string)",
        "trace_ponto": "Operating point",
        "eixo_vazao": "Rate (bbl/day)",
        "eixo_pwf": "Bottomhole pressure, Pwf (psi)",
        "exp_formula": "See the formulas",
        "formula_texto": (
            "IPR using the Vogel model (saturated reservoir). Simplified VLP: "
            "static column head plus a friction loss approximated as a power of "
            "rate. Educational model — real VLP calculations use fuller "
            "multiphase correlations."
        ),
        "exp_glossario": "Quick glossary",
        "glossario": """
            - **IPR (Inflow Performance Relationship):** how much rate the
              reservoir delivers for each bottomhole pressure. A property of
              the reservoir, not the string.
            - **VLP (Vertical Lift Performance) / outflow:** how much
              bottomhole pressure is needed to lift a given rate to the
              surface. A property of the production string.
            - **Pwf:** flowing bottomhole pressure, measured at the
              perforations while the well is flowing.
            - **AOF (Absolute Open Flow) / qmax:** theoretical maximum
              reservoir rate if bottomhole pressure could reach zero.
            - **Operating point:** intersection of IPR and VLP — the only
              rate/Pwf combination that satisfies both the reservoir and the
              string at once.
            """,
        "exp_pratica": "Why this matters in practice",
        "pratica": """
            Nodal analysis is the tool production engineers use to decide on
            interventions: if the operating rate is too low, you can "pull" the
            operating point by changing either side — increasing the string
            diameter (shifts VLP down, needs less pressure), installing gas
            lift or a pump (effectively reduces required Pwf), or stimulating
            the reservoir with fracturing (shifts IPR up). The nodal analysis
            plot is exactly where these engineering decisions get compared
            before deciding which one to invest in.
            """,
        "exp_quiz": "📝 Exercises",
        "quiz_q1": "With the current control values, does the well flow naturally?",
        "quiz_q1_opcoes": ["Yes, it flows naturally", "No, it would need artificial lift"],
        "quiz_q1_explicacao_sim": "Operating rate = {q:,.0f} bbl/day, Pwf = {pwf:,.0f} psi.",
        "quiz_q1_explicacao_nao": "The string's static head already exceeds reservoir pressure at any rate.",
        "quiz_q2": (
            "If you increase the production string's diameter (reducing the "
            "friction coefficient), what happens to the operating rate?"
        ),
        "quiz_q2_opcoes": ["Increases", "Decreases", "No change"],
        "quiz_q2_correta": 0,
        "quiz_q2_explicacao": (
            "Less friction shifts the VLP curve down (needs less Pwf for the same "
            "rate), so the crossing with IPR moves to a higher rate."
        ),
        "quiz_q3": "Using the Vogel model, what's the rate (bbl/day) for Pr=3000 psi, qmax=2000 bbl/day and Pwf=1500 psi?",
        "quiz_q3_certo": "Correct!",
        "quiz_q3_errado": "Expected something close to",
        "exp_export": "⬇️ Export this session",
        "export_intro": "Download this simulation's data to attach to a report or assignment.",
        "csv_botao": "⬇️ Download IPR/VLP curves (CSV)",
        "pdf_botao": "⬇️ Download report (PDF)",
        "pdf_subtitulo": "Study session report — Nodal analysis",
        "pdf_nao_flui": "Well does not flow naturally under these conditions",
        "pdf_nota": (
            "Simplified educational model: Vogel IPR + VLP with friction loss "
            "approximated as a power of rate. Real calculations use fuller "
            "multiphase correlations (Hagedorn-Brown, Beggs-Brill, etc.)."
        ),
    },
}


def render():
    lang = i18n.get_lang()
    T = TEXTOS[lang]

    st.header(T["titulo"])
    st.markdown(T["intro"])

    col_controles, col_grafico = st.columns([1, 2])

    with col_controles:
        st.markdown(T["secao_reservatorio"])
        pr = st.slider(T["slider_pr"], 1000, 6000, qs.get_int("nod_pr", 3000), step=100)
        qmax = st.slider(
            T["slider_qmax"], 500, 5000, qs.get_int("nod_qmax", 2000), step=100,
            help=T["slider_qmax_help"],
        )

        st.markdown(T["secao_coluna"])
        pwh = st.slider(T["slider_pwh"], 100, 800, qs.get_int("nod_pwh", 200), step=25)
        profundidade = st.slider(T["slider_h"], 3000, 12000, qs.get_int("nod_h", 7000), step=250)
        gradiente_fluido = st.slider(
            T["slider_grad"], 0.20, 0.45, qs.get_float("nod_grad", 0.35), step=0.01,
            help=T["slider_grad_help"],
        )
        k_atrito = st.slider(
            T["slider_k"], 0.0002, 0.0200, qs.get_float("nod_k", 0.0020), step=0.0002,
            format="%.4f", help=T["slider_k_help"],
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
            st.error(T["alerta_sem_fluxo"])
        else:
            st.metric(T["metrica_q"], f"{q_op:,.0f} bbl/dia" if lang == "pt" else f"{q_op:,.0f} bbl/day")
            st.metric(T["metrica_pwf"], f"{pwf_op:,.0f} psi")

    with col_grafico:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=vazoes, y=pwf_ipr, name=T["trace_ipr"], line=dict(color="#0F6E56", width=2.5),
        ))
        fig.add_trace(go.Scatter(
            x=vazoes, y=pwf_vlp, name=T["trace_vlp"], line=dict(color="#D85A30", width=2.5),
        ))
        if q_op is not None:
            fig.add_trace(go.Scatter(
                x=[q_op], y=[pwf_op], name=T["trace_ponto"],
                mode="markers", marker=dict(color="#993556", size=12, symbol="x"),
            ))
        fig.update_xaxes(title=T["eixo_vazao"])
        fig.update_yaxes(title=T["eixo_pwf"])
        fig.update_layout(
            height=480,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            margin=dict(l=10, r=10, t=30, b=10),
        )
        st.plotly_chart(fig, width='stretch')

    with st.expander(T["exp_formula"]):
        st.latex(r"IPR: \quad q(P_{wf}) = q_{max} \left[1 - 0{,}2\frac{P_{wf}}{P_r} - 0{,}8\left(\frac{P_{wf}}{P_r}\right)^2\right]")
        st.latex(r"VLP: \quad P_{wf,\,necess\acute{a}ria}(q) = P_{wh} + G_{fluido} \cdot H + K_{atrito} \cdot q^{1{,}8}")
        st.markdown(T["formula_texto"])

    with st.expander(T["exp_glossario"]):
        st.markdown(T["glossario"])

    with st.expander(T["exp_pratica"]):
        st.markdown(T["pratica"])

    with st.expander(T["exp_quiz"]):
        if q_op is not None:
            correta_q1 = 0
            explicacao_q1 = T["quiz_q1_explicacao_sim"].format(q=q_op, pwf=pwf_op)
        else:
            correta_q1 = 1
            explicacao_q1 = T["quiz_q1_explicacao_nao"]
        quiz.multipla_escolha(T["quiz_q1"], T["quiz_q1_opcoes"], correta_q1, explicacao_q1, key="nod_quiz_q1")
        st.divider()
        quiz.multipla_escolha(
            T["quiz_q2"], T["quiz_q2_opcoes"], T["quiz_q2_correta"], T["quiz_q2_explicacao"],
            key="nod_quiz_q2",
        )
        st.divider()
        # A pergunta pede "qual q para um Pwf dado" — o inverso do que ipr_vogel
        # calcula (que devolve Pwf a partir de q) — por isso a fórmula direta aqui.
        x = 1500.0 / 3000.0
        resposta_q3 = 2000.0 * (1 - 0.2 * x - 0.8 * x**2)
        quiz.numerica(
            T["quiz_q3"], resposta_certa=resposta_q3, tolerancia=40,
            unidade="bbl/dia" if lang == "pt" else "bbl/day",
            key="nod_quiz_q3", casas=0,
            certo_msg=T["quiz_q3_certo"], errado_msg=T["quiz_q3_errado"],
        )

    with st.expander(T["exp_export"]):
        st.caption(T["export_intro"])
        df = pd.DataFrame({
            "vazao_bbl_dia": vazoes,
            "pwf_ipr_psi": pwf_ipr,
            "pwf_vlp_psi": pwf_vlp,
        })
        export_utils.csv_download_button(df, "openrig_nodal.csv", T["csv_botao"])

        resultados_pdf = (
            [(T["metrica_q"], f"{q_op:,.0f} bbl/dia"), (T["metrica_pwf"], f"{pwf_op:,.0f} psi")]
            if q_op is not None else [(T["metrica_q"], T["pdf_nao_flui"])]
        )
        pdf_bytes = export_utils.gerar_pdf(
            titulo=f"OpenRig — {T['titulo']}",
            subtitulo=T["pdf_subtitulo"],
            parametros=[
                (T["slider_pr"], f"{pr:,} psi"),
                (T["slider_qmax"], f"{qmax:,} bbl/dia"),
                (T["slider_pwh"], f"{pwh:,} psi"),
                (T["slider_h"], f"{profundidade:,} ft"),
                (T["slider_grad"], f"{gradiente_fluido:.2f} psi/ft"),
                (T["slider_k"], f"{k_atrito:.4f}"),
            ],
            resultados=resultados_pdf,
            nota=T["pdf_nota"],
        )
        export_utils.pdf_download_button(pdf_bytes, "openrig_nodal.pdf", T["pdf_botao"])
