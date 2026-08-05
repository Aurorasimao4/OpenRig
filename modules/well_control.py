"""
Módulo de perfuração: well control — kill sheet (método do perfurador).

Conceito ensinado:
    Depois que um kick é detectado e o poço é fechado (shut-in), a equipe de
    perfuração lê duas pressões na superfície:

        SIDPP (Shut-In Drill Pipe Pressure): pressão na coluna de perfuração
        SICP  (Shut-In Casing Pressure): pressão no anular

    A partir do SIDPP, calcula-se o peso de lama de matar (KMW) — o peso de
    lama necessário para, sozinho, equilibrar a pressão da formação sem
    precisar de nenhuma pressão extra na superfície.

    O poço é então morto circulando pelo método do perfurador (Driller's
    Method): mantém-se a pressão de fundo constante controlando a pressão no
    drill pipe, que decresce linearmente de um valor inicial (ICP) até um
    valor final (FCP) conforme a lama de matar, mais pesada, avança da
    superfície até a broca e vai substituindo a lama original na coluna.

Modelo usado (simplificado, para fins didáticos — método do perfurador):
    KMW (ppg) = MW_atual + SIDPP / (0,052 * TVD)

    ICP (psi) = Pressão de bomba lenta (SCR) + SIDPP

    FCP (psi) = Pressão de bomba lenta (SCR) * (KMW / MW_atual)

    Entre ICP e FCP, a pressão no drill pipe decresce linearmente conforme a
    fração da coluna já preenchida com lama de matar.

    Isto é o "kill sheet" clássico ensinado em treinamento introdutório de
    well control (IWCF/IADC). Operações reais também acompanham o
    comportamento da pressão de casing, a margem de viagem (trip margin) e
    ajustes para geometria e compressibilidade do poço.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules import export_utils, i18n, query_state as qs, quiz


def peso_lama_morte(peso_lama_atual: float, sidpp: float, profundidade_vertical: float) -> float:
    """Kill Mud Weight (KMW, ppg): peso de lama que sozinho equilibra a formação."""
    return peso_lama_atual + sidpp / (0.052 * profundidade_vertical)


def pressao_inicial_circulacao(pressao_bomba_lenta: float, sidpp: float) -> float:
    """Initial Circulating Pressure (ICP, psi): pressão no drill pipe no início da matança."""
    return pressao_bomba_lenta + sidpp


def pressao_final_circulacao(pressao_bomba_lenta: float, kmw: float, peso_lama_atual: float) -> float:
    """Final Circulating Pressure (FCP, psi): pressão no drill pipe quando a lama de matar chega à broca."""
    return pressao_bomba_lenta * (kmw / peso_lama_atual)


def cronograma_pressao_dp(fracao: np.ndarray, icp: float, fcp: float) -> np.ndarray:
    """Pressão no drill pipe (psi) ao longo da circulação, interpolando linearmente de ICP a FCP."""
    return icp + (fcp - icp) * fracao


TEXTOS = {
    "pt": {
        "titulo": "Perfuração: well control — kill sheet",
        "intro": (
            "Depois de um kick detectado e o poço fechado, use o **SIDPP** para "
            "calcular o peso de lama de matar e o cronograma de pressão no drill "
            "pipe pelo método do perfurador — a forma clássica de matar um poço "
            "mantendo a pressão de fundo constante."
        ),
        "slider_mw": "Peso de lama atual, MW (ppg)",
        "slider_tvd": "Profundidade vertical verdadeira, TVD (ft)",
        "slider_sidpp": "SIDPP — pressão de fecho no drill pipe (psi)",
        "slider_sidpp_help": "Lida no manômetro do drill pipe logo após fechar o poço (BOP).",
        "slider_sicp": "SICP — pressão de fecho no casing (psi)",
        "slider_sicp_help": "Lida no manômetro do anular. Normalmente maior que o SIDPP.",
        "slider_scr": "Pressão de bomba lenta, SCR (psi)",
        "slider_scr_help": "Pressão de circulação medida antes do kick, na vazão reduzida usada para matar o poço.",
        "info_sem_kick": "SIDPP = 0: nenhum kick detectado nestes valores — KMW é igual ao peso de lama atual.",
        "metrica_kmw": "Peso de lama de matar (KMW)",
        "metrica_aumento": "Aumento de peso necessário",
        "metrica_icp": "ICP (pressão inicial de circulação)",
        "metrica_fcp": "FCP (pressão final de circulação)",
        "trace_dp": "Pressão no drill pipe",
        "eixo_fracao": "Fração da coluna preenchida com lama de matar (%)",
        "eixo_pressao": "Pressão no drill pipe (psi)",
        "titulo_grafico": "Cronograma de pressão — método do perfurador",
        "caption_grafico": (
            "A pressão no drill pipe começa em ICP e cai linearmente até FCP "
            "conforme a lama de matar, mais pesada, substitui a lama original "
            "dentro da coluna — isso mantém a pressão de fundo constante o tempo todo."
        ),
        "exp_formula": "Ver as fórmulas",
        "formula_texto": (
            "Método do perfurador (Driller's Method), simplificado para fins didáticos. "
            "Operações reais também acompanham a pressão de casing, a margem de viagem "
            "e ajustes de geometria e compressibilidade do poço."
        ),
        "exp_glossario": "Glossário rápido",
        "glossario": """
            - **SIDPP (Shut-In Drill Pipe Pressure):** pressão lida no drill
              pipe logo após fechar o poço. Reflete diretamente o quanto a
              pressão de formação excede a pressão da lama atual.
            - **SICP (Shut-In Casing Pressure):** pressão lida no anular após
              o fecho. Costuma ser maior que o SIDPP porque o kick (geralmente
              menos denso que a lama) já subiu parte do anular.
            - **KMW (Kill Mud Weight):** peso de lama necessário para, sozinho,
              equilibrar a pressão de formação, sem pressão extra na superfície.
            - **ICP / FCP (Initial/Final Circulating Pressure):** pressões no
              drill pipe no início e no fim da circulação de matança.
            - **Método do perfurador:** mata-se o poço em duas circulações —
              primeiro circula-se o kick para fora com a lama original, depois
              circula-se a lama de matar. Este módulo modela o cronograma de
              pressão da fase em que a lama de matar avança pela coluna.
            """,
        "exp_pratica": "Por que isso importa na prática",
        "pratica": """
            O kill sheet é preenchido à mão (ou em planilha) na sala de
            controle assim que um kick é confirmado — antes de retomar a
            circulação, a equipe já precisa saber exatamente qual pressão no
            drill pipe manter a cada momento. Um erro no cronograma de ICP
            para FCP significa deixar a pressão de fundo variar durante a
            matança, o que pode tanto permitir um novo influxo (se a pressão
            cair demais) quanto fraturar a formação no sapato (se subir
            demais). Por isso equipes de perfuração treinam esse cálculo até
            virar rotina, mesmo com softwares de apoio disponíveis.
            """,
        "exp_quiz": "📝 Exercícios",
        "quiz_q1": "Com os valores atuais dos controles, qual é o KMW (ppg)?",
        "quiz_q1_certo": "Certo!",
        "quiz_q1_errado": "Esperado algo perto de",
        "quiz_q2": "No método do perfurador, a pressão no drill pipe durante a circulação de matança deve:",
        "quiz_q2_opcoes": [
            "Começar em ICP e cair linearmente até FCP, conforme a lama de matar desce",
            "Ficar constante do início ao fim da circulação",
            "Começar em FCP e subir até ICP",
        ],
        "quiz_q2_correta": 0,
        "quiz_q2_explicacao": (
            "É essa queda linear controlada que mantém a pressão de fundo constante "
            "enquanto a lama, mais pesada, some seu efeito hidrostático."
        ),
        "quiz_q3": "Por que a pressão no drill pipe muda entre ICP e FCP, se a pressão de fundo é mantida constante o tempo todo?",
        "quiz_q3_opcoes": [
            "Porque a lama de matar, mais pesada, vai substituindo a lama original dentro da coluna",
            "Porque a vazão da bomba está sendo aumentada aos poucos",
            "Porque a pressão de poros da formação está mudando durante a circulação",
        ],
        "quiz_q3_correta": 0,
        "quiz_q3_explicacao": (
            "Conforme mais lama pesada entra na coluna, ela sozinha contribui mais "
            "pressão hidrostática — então é preciso cada vez menos pressão de superfície "
            "para manter o mesmo total no fundo."
        ),
        "exp_export": "⬇️ Exportar esta sessão",
        "export_intro": "Baixe os dados desta simulação para anexar a um relatório ou tarefa.",
        "csv_botao": "⬇️ Baixar cronograma de pressão (CSV)",
        "pdf_botao": "⬇️ Baixar relatório (PDF)",
        "pdf_subtitulo": "Relatório de sessão de estudo — Well control (kill sheet)",
        "pdf_nota": "Modelo educacional simplificado — método do perfurador (Driller's Method), padrão de treinamento introdutório de well control.",
    },
    "en": {
        "titulo": "Drilling: well control — kill sheet",
        "intro": (
            "After a kick is detected and the well is shut in, use **SIDPP** to "
            "calculate the kill mud weight and the drill pipe pressure schedule "
            "under the Driller's Method — the classic way to kill a well while "
            "keeping bottomhole pressure constant."
        ),
        "slider_mw": "Current mud weight, MW (ppg)",
        "slider_tvd": "True vertical depth, TVD (ft)",
        "slider_sidpp": "SIDPP — shut-in drill pipe pressure (psi)",
        "slider_sidpp_help": "Read off the drill pipe gauge right after shutting in the well (BOP closed).",
        "slider_sicp": "SICP — shut-in casing pressure (psi)",
        "slider_sicp_help": "Read off the annulus gauge. Usually higher than SIDPP.",
        "slider_scr": "Slow circulating rate pressure, SCR (psi)",
        "slider_scr_help": "Circulating pressure measured before the kick, at the reduced rate used to kill the well.",
        "info_sem_kick": "SIDPP = 0: no kick detected at these values — KMW equals the current mud weight.",
        "metrica_kmw": "Kill mud weight (KMW)",
        "metrica_aumento": "Required weight increase",
        "metrica_icp": "ICP (initial circulating pressure)",
        "metrica_fcp": "FCP (final circulating pressure)",
        "trace_dp": "Drill pipe pressure",
        "eixo_fracao": "Fraction of string filled with kill mud (%)",
        "eixo_pressao": "Drill pipe pressure (psi)",
        "titulo_grafico": "Pressure schedule — Driller's Method",
        "caption_grafico": (
            "Drill pipe pressure starts at ICP and falls linearly to FCP as the "
            "heavier kill mud replaces the original mud inside the string — this "
            "keeps bottomhole pressure constant the whole time."
        ),
        "exp_formula": "See the formulas",
        "formula_texto": (
            "Driller's Method, simplified for teaching purposes. Real operations also "
            "track casing pressure behavior, trip margin, and adjustments for wellbore "
            "geometry and compressibility."
        ),
        "exp_glossario": "Quick glossary",
        "glossario": """
            - **SIDPP (Shut-In Drill Pipe Pressure):** pressure read on the
              drill pipe right after shutting in the well. Directly reflects
              how much formation pressure exceeds the current mud's pressure.
            - **SICP (Shut-In Casing Pressure):** pressure read on the annulus
              after shut-in. Usually higher than SIDPP because the kick
              (typically less dense than mud) has already risen part of the
              annulus.
            - **KMW (Kill Mud Weight):** mud weight needed to balance
              formation pressure on its own, with no extra surface pressure.
            - **ICP / FCP (Initial/Final Circulating Pressure):** drill pipe
              pressures at the start and end of the kill circulation.
            - **Driller's Method:** the well is killed in two circulations —
              first the kick is circulated out with the original mud, then
              kill-weight mud is circulated in. This module models the
              pressure schedule for the phase where kill mud advances down
              the string.
            """,
        "exp_pratica": "Why this matters in practice",
        "pratica": """
            The kill sheet gets filled out by hand (or in a spreadsheet) in the
            control room as soon as a kick is confirmed — before circulation
            resumes, the crew already needs to know exactly what drill pipe
            pressure to hold at every moment. An error in the ICP-to-FCP
            schedule means letting bottomhole pressure drift during the kill,
            which can either allow a new influx (if pressure drops too much)
            or fracture the formation at the shoe (if it rises too much).
            That's why drilling crews drill this calculation until it becomes
            routine, even with support software available.
            """,
        "exp_quiz": "📝 Exercises",
        "quiz_q1": "With the current control values, what's the KMW (ppg)?",
        "quiz_q1_certo": "Correct!",
        "quiz_q1_errado": "Expected something close to",
        "quiz_q2": "Under the Driller's Method, drill pipe pressure during the kill circulation should:",
        "quiz_q2_opcoes": [
            "Start at ICP and fall linearly to FCP, as kill mud moves down the string",
            "Stay constant from start to end of circulation",
            "Start at FCP and rise up to ICP",
        ],
        "quiz_q2_correta": 0,
        "quiz_q2_explicacao": (
            "That controlled linear drop is what keeps bottomhole pressure constant "
            "as the heavier mud's own hydrostatic effect builds up."
        ),
        "quiz_q3": "Why does drill pipe pressure change between ICP and FCP, if bottomhole pressure stays constant the whole time?",
        "quiz_q3_opcoes": [
            "Because the heavier kill mud is progressively replacing the original mud inside the string",
            "Because pump rate is being gradually increased",
            "Because the formation's pore pressure is changing during circulation",
        ],
        "quiz_q3_correta": 0,
        "quiz_q3_explicacao": (
            "As more heavy mud enters the string, it contributes more hydrostatic "
            "pressure on its own — so less and less surface pressure is needed to "
            "hold the same total at the bottom."
        ),
        "exp_export": "⬇️ Export this session",
        "export_intro": "Download this simulation's data to attach to a report or assignment.",
        "csv_botao": "⬇️ Download pressure schedule (CSV)",
        "pdf_botao": "⬇️ Download report (PDF)",
        "pdf_subtitulo": "Study session report — Well control (kill sheet)",
        "pdf_nota": "Simplified educational model — Driller's Method, standard introductory well control training.",
    },
}


def render():
    lang = i18n.get_lang()
    T = TEXTOS[lang]

    st.header(T["titulo"])
    st.markdown(T["intro"])

    col_controles, col_grafico = st.columns([1, 2])

    with col_controles:
        peso_lama_atual = st.slider(T["slider_mw"], 8.0, 18.0, qs.get_float("wc_mw", 10.0), step=0.1)
        profundidade_vertical = st.slider(T["slider_tvd"], 1000, 15000, qs.get_int("wc_tvd", 8000), step=250)
        sidpp = st.slider(
            T["slider_sidpp"], 0, 1500, qs.get_int("wc_sidpp", 300), step=25, help=T["slider_sidpp_help"],
        )
        sicp = st.slider(
            T["slider_sicp"], 0, 1500, qs.get_int("wc_sicp", 350), step=25, help=T["slider_sicp_help"],
        )
        pressao_bomba_lenta = st.slider(
            T["slider_scr"], 200, 3000, qs.get_int("wc_scr", 800), step=25, help=T["slider_scr_help"],
        )
        qs.set_params(
            wc_mw=peso_lama_atual, wc_tvd=profundidade_vertical, wc_sidpp=sidpp,
            wc_sicp=sicp, wc_scr=pressao_bomba_lenta,
        )
        qs.share_caption()

    kmw = peso_lama_morte(peso_lama_atual, sidpp, profundidade_vertical)
    icp = pressao_inicial_circulacao(pressao_bomba_lenta, sidpp)
    fcp = pressao_final_circulacao(pressao_bomba_lenta, kmw, peso_lama_atual)

    with col_controles:
        if sidpp <= 0:
            st.info(T["info_sem_kick"])
        st.metric(T["metrica_kmw"], f"{kmw:.2f} ppg")
        st.metric(T["metrica_aumento"], f"+{kmw - peso_lama_atual:.2f} ppg")
        st.metric(T["metrica_icp"], f"{icp:,.0f} psi")
        st.metric(T["metrica_fcp"], f"{fcp:,.0f} psi")

    fracoes = np.linspace(0.0, 1.0, 100)
    pressoes_dp = cronograma_pressao_dp(fracoes, icp, fcp)

    with col_grafico:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=fracoes * 100, y=pressoes_dp, name=T["trace_dp"],
            line=dict(color="#0F6E56", width=3), fill="tozeroy",
        ))
        fig.update_xaxes(title=T["eixo_fracao"])
        fig.update_yaxes(title=T["eixo_pressao"])
        fig.update_layout(
            height=460,
            margin=dict(l=10, r=10, t=30, b=10),
            title=dict(text=T["titulo_grafico"], font=dict(size=14)),
        )
        st.plotly_chart(fig, width='stretch')
        st.caption(T["caption_grafico"])

    with st.expander(T["exp_formula"]):
        st.latex(r"KMW = MW + \dfrac{SIDPP}{0{,}052 \times TVD}")
        st.latex(r"ICP = SCR + SIDPP \qquad FCP = SCR \times \dfrac{KMW}{MW}")
        st.markdown(T["formula_texto"])

    with st.expander(T["exp_glossario"]):
        st.markdown(T["glossario"])

    with st.expander(T["exp_pratica"]):
        st.markdown(T["pratica"])

    with st.expander(T["exp_quiz"]):
        quiz.numerica(
            T["quiz_q1"], resposta_certa=kmw, tolerancia=0.15, unidade="ppg",
            key="wc_quiz_q1", casas=2, certo_msg=T["quiz_q1_certo"], errado_msg=T["quiz_q1_errado"],
        )
        st.divider()
        quiz.multipla_escolha(
            T["quiz_q2"], T["quiz_q2_opcoes"], T["quiz_q2_correta"], T["quiz_q2_explicacao"],
            key="wc_quiz_q2",
        )
        st.divider()
        quiz.multipla_escolha(
            T["quiz_q3"], T["quiz_q3_opcoes"], T["quiz_q3_correta"], T["quiz_q3_explicacao"],
            key="wc_quiz_q3",
        )

    with st.expander(T["exp_export"]):
        st.caption(T["export_intro"])
        df = pd.DataFrame({
            "fracao_coluna_pct": fracoes * 100,
            "pressao_drill_pipe_psi": pressoes_dp,
        })
        export_utils.csv_download_button(df, "openrig_well_control.csv", T["csv_botao"])

        pdf_bytes = export_utils.gerar_pdf(
            titulo=f"OpenRig — {T['titulo']}",
            subtitulo=T["pdf_subtitulo"],
            parametros=[
                (T["slider_mw"], f"{peso_lama_atual:.1f} ppg"),
                (T["slider_tvd"], f"{profundidade_vertical:,} ft"),
                (T["slider_sidpp"], f"{sidpp:,} psi"),
                (T["slider_sicp"], f"{sicp:,} psi"),
                (T["slider_scr"], f"{pressao_bomba_lenta:,} psi"),
            ],
            resultados=[
                (T["metrica_kmw"], f"{kmw:.2f} ppg"),
                (T["metrica_icp"], f"{icp:,.0f} psi"),
                (T["metrica_fcp"], f"{fcp:,.0f} psi"),
            ],
            nota=T["pdf_nota"],
        )
        export_utils.pdf_download_button(pdf_bytes, "openrig_well_control.pdf", T["pdf_botao"])
