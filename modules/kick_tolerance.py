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

from modules import export_utils, i18n, query_state as qs, quiz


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


TEXTOS = {
    "pt": {
        "titulo": "Perfuração: kick tolerance",
        "intro": (
            "Quanto de influxo (kick) o poço aguenta receber antes de arriscar "
            "fraturar a formação no sapato do revestimento? Mexa no peso de lama "
            "e veja a tolerância mudar — nem sempre para o lado que parece óbvio."
        ),
        "slider_shoe": "Profundidade do sapato do revestimento (ft)",
        "slider_mw": "Peso de lama atual (ppg)",
        "slider_fg": "Gradiente de fratura no sapato (ppg equivalente)",
        "slider_kg": "Gradiente do fluido de kick (ppg)",
        "slider_kg_help": "Gás ~ 2 ppg. Influxo de água salgada pode ser bem mais denso.",
        "slider_cap": "Capacidade anular (bbl por ft)",
        "slider_cap_help": "Depende do diâmetro do poço e do comando/coluna de perfuração.",
        "alerta_negativa": (
            "MAASP negativa: o peso de lama atual já excede a pressão de "
            "fratura no sapato. O poço está em perda de circulação, não em kick."
        ),
        "metrica_maasp": "MAASP (margem até a fratura)",
        "metrica_kt": "Kick tolerance estimado",
        "trace_kt": "Kick tolerance",
        "vline_texto": "peso de lama atual",
        "eixo_mw": "Peso de lama (ppg)",
        "eixo_kt": "Kick tolerance (bbl)",
        "titulo_grafico": "Como a tolerância a kick muda com o peso de lama",
        "caption_grafico": (
            "Repare: subir o peso de lama reduz a chance de um kick acontecer, "
            "mas também reduz o volume que o poço aguenta tolerar se um kick "
            "ocorrer mesmo assim. É por isso que engenheiros de perfuração não "
            "simplesmente maximizam o peso de lama."
        ),
        "exp_formula": "Ver as fórmulas",
        "formula_texto": (
            "Este é um modelo simplificado para fins didáticos (método do pit "
            "gain máximo, assumindo o kick posicionado no sapato). Cálculos "
            "reais de engenharia também consideram expansão de gás durante a "
            "circulação, migração do kick e a geometria completa do poço."
        ),
        "exp_glossario": "Glossário rápido",
        "glossario": """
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
            """,
        "exp_pratica": "Por que isso importa na prática",
        "pratica": """
            Antes de descer cada coluna de revestimento, engenheiros de
            perfuração calculam o kick tolerance esperado na próxima fase do
            poço — se o valor calculado for baixo demais para os padrões de
            segurança da operação, a profundidade de assentamento do sapato
            precisa ser revista, mesmo que isso signifique um poço mais caro
            ou mais lento de construir. É uma decisão que equilibra custo,
            tempo e segurança, e este módulo simplifica esse mesmo raciocínio
            para deixar a intuição mais concreta.
            """,
        "exp_quiz": "📝 Exercícios",
        "quiz_q1": "Nos valores atuais dos controles, a MAASP está positiva ou negativa?",
        "quiz_q1_opcoes": ["Positiva (existe margem até a fratura)", "Negativa (já em perda de circulação)"],
        "quiz_q1_explicacao": "MAASP atual = {margem:,.0f} psi.",
        "quiz_q2": "Se você aumentar o peso de lama (mantendo o resto fixo), o que normalmente acontece à kick tolerance (bbl)?",
        "quiz_q2_opcoes": ["Aumenta", "Diminui", "Não muda"],
        "quiz_q2_correta": 1,
        "quiz_q2_explicacao": (
            "Mais peso de lama reduz a margem até a fratura (MAASP), então o poço "
            "tolera um volume menor de kick antes de atingir esse limite."
        ),
        "quiz_q3": (
            "Qual a MAASP (psi) para gradiente de fratura = 15,0 ppg, peso de lama = "
            "12,0 ppg e profundidade do sapato = 6000 ft?"
        ),
        "quiz_q3_certo": "Certo!",
        "quiz_q3_errado": "Esperado algo perto de",
        "exp_export": "⬇️ Exportar esta sessão",
        "export_intro": "Baixe os dados desta simulação para anexar a um relatório ou tarefa.",
        "csv_botao": "⬇️ Baixar curva de sensibilidade (CSV)",
        "pdf_botao": "⬇️ Baixar relatório (PDF)",
        "pdf_subtitulo": "Relatório de sessão de estudo — Kick tolerance",
        "pdf_nota": (
            "Modelo educacional simplificado (método do pit gain máximo). Cálculos reais "
            "consideram expansão de gás, migração do kick e geometria completa do poço."
        ),
    },
    "en": {
        "titulo": "Drilling: kick tolerance",
        "intro": (
            "How much influx (kick) can the well safely take before risking fracturing "
            "the formation at the casing shoe? Adjust the mud weight and watch the "
            "tolerance change — not always in the direction that seems obvious."
        ),
        "slider_shoe": "Casing shoe depth (ft)",
        "slider_mw": "Current mud weight (ppg)",
        "slider_fg": "Fracture gradient at the shoe (ppg equivalent)",
        "slider_kg": "Kick fluid gradient (ppg)",
        "slider_kg_help": "Gas ~ 2 ppg. Saltwater influx can be much denser.",
        "slider_cap": "Annular capacity (bbl per ft)",
        "slider_cap_help": "Depends on wellbore diameter and the drill string/collars.",
        "alerta_negativa": (
            "Negative MAASP: current mud weight already exceeds fracture pressure "
            "at the shoe. The well is in lost circulation, not kick territory."
        ),
        "metrica_maasp": "MAASP (margin to fracture)",
        "metrica_kt": "Estimated kick tolerance",
        "trace_kt": "Kick tolerance",
        "vline_texto": "current mud weight",
        "eixo_mw": "Mud weight (ppg)",
        "eixo_kt": "Kick tolerance (bbl)",
        "titulo_grafico": "How kick tolerance changes with mud weight",
        "caption_grafico": (
            "Notice: raising mud weight reduces the chance of a kick happening, but it "
            "also reduces the volume the well can tolerate if a kick happens anyway. "
            "That's why drilling engineers don't simply maximize mud weight."
        ),
        "exp_formula": "See the formulas",
        "formula_texto": (
            "This is a simplified educational model (maximum pit gain method, assuming "
            "the kick is positioned at the shoe). Real engineering calculations also "
            "account for gas expansion during circulation, kick migration and the full "
            "wellbore geometry."
        ),
        "exp_glossario": "Quick glossary",
        "glossario": """
            - **MAASP (Maximum Allowable Annular Surface Pressure):** the highest
              additional pressure that can appear at the annulus surface without
              fracturing the formation at the shoe.
            - **Casing shoe:** the point where the last cemented casing string
              ends — usually the weakest exposed formation below it, and hence
              the reference point for kick tolerance calculations.
            - **Kick fluid gradient:** density of the fluid that invaded the
              well. Gas has a low gradient (~2 ppg); saltwater or oil have
              gradients closer to the mud's.
            - **Pit gain:** increase in fluid volume in the surface mud tanks,
              the first visible sign that a kick is entering the well.
            """,
        "exp_pratica": "Why this matters in practice",
        "pratica": """
            Before running each casing string, drilling engineers calculate the
            expected kick tolerance for the next hole section — if the calculated
            value is too low for the operation's safety standards, the shoe
            setting depth needs to be revisited, even if that means a more
            expensive or slower well. It's a decision that balances cost, time
            and safety, and this module simplifies that same reasoning to make
            the intuition more concrete.
            """,
        "exp_quiz": "📝 Exercises",
        "quiz_q1": "With the current control values, is MAASP positive or negative?",
        "quiz_q1_opcoes": ["Positive (there's margin to fracture)", "Negative (already in lost circulation)"],
        "quiz_q1_explicacao": "Current MAASP = {margem:,.0f} psi.",
        "quiz_q2": "If you raise the mud weight (keeping everything else fixed), what usually happens to kick tolerance (bbl)?",
        "quiz_q2_opcoes": ["Increases", "Decreases", "No change"],
        "quiz_q2_correta": 1,
        "quiz_q2_explicacao": (
            "More mud weight reduces the margin to fracture (MAASP), so the well "
            "tolerates a smaller kick volume before hitting that limit."
        ),
        "quiz_q3": (
            "What's the MAASP (psi) for fracture gradient = 15.0 ppg, mud weight = "
            "12.0 ppg and shoe depth = 6000 ft?"
        ),
        "quiz_q3_certo": "Correct!",
        "quiz_q3_errado": "Expected something close to",
        "exp_export": "⬇️ Export this session",
        "export_intro": "Download this simulation's data to attach to a report or assignment.",
        "csv_botao": "⬇️ Download sensitivity curve (CSV)",
        "pdf_botao": "⬇️ Download report (PDF)",
        "pdf_subtitulo": "Study session report — Kick tolerance",
        "pdf_nota": (
            "Simplified educational model (maximum pit gain method). Real calculations "
            "account for gas expansion, kick migration and the full wellbore geometry."
        ),
    },
}


def render():
    lang = i18n.get_lang()
    T = TEXTOS[lang]

    st.header(T["titulo"])
    st.markdown(T["intro"])

    col_controles, col_resultado = st.columns([1, 2])

    with col_controles:
        profundidade_sapato = st.slider(
            T["slider_shoe"], 1000, 12000, qs.get_int("kt_shoe", 6000), step=250,
        )
        peso_lama = st.slider(
            T["slider_mw"], 8.0, 18.0, qs.get_float("kt_mw", 12.0), step=0.1
        )
        grad_fratura = st.slider(
            T["slider_fg"], 10.0, 20.0, qs.get_float("kt_fg", 15.5), step=0.1,
        )
        grad_kick = st.slider(
            T["slider_kg"], 1.0, 9.0, qs.get_float("kt_kg", 2.0), step=0.5,
            help=T["slider_kg_help"],
        )
        capacidade_anular = st.slider(
            T["slider_cap"], 0.02, 0.20, qs.get_float("kt_cap", 0.08), step=0.01,
            help=T["slider_cap_help"],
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
            st.error(T["alerta_negativa"])
        else:
            st.metric(T["metrica_maasp"], f"{margem_atual:,.0f} psi")
            st.metric(T["metrica_kt"], f"{tolerancia_atual:,.1f} bbl")

    # Sensibilidade: como a tolerância muda com o peso de lama
    pesos = np.linspace(8.0, min(grad_fratura - 0.2, 17.9), 60)
    tolerancias = [
        kick_tolerance_bbl(grad_fratura, w, profundidade_sapato, grad_kick, capacidade_anular)
        for w in pesos
    ]

    with col_resultado:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=pesos, y=tolerancias, name=T["trace_kt"],
            line=dict(color="#0F6E56", width=2.5), fill="tozeroy",
        ))
        fig.add_vline(
            x=peso_lama, line=dict(color="#993556", dash="dash"),
            annotation_text=T["vline_texto"],
        )
        fig.update_xaxes(title=T["eixo_mw"])
        fig.update_yaxes(title=T["eixo_kt"])
        fig.update_layout(
            height=420,
            margin=dict(l=10, r=10, t=30, b=10),
            title=dict(text=T["titulo_grafico"], font=dict(size=14)),
        )
        st.plotly_chart(fig, width='stretch')

        st.caption(T["caption_grafico"])

    with st.expander(T["exp_formula"]):
        st.latex(r"MAASP = 0{,}052 \times (FG - MW) \times H_{sapato}")
        st.latex(
            r"KT_{(bbl)} = \dfrac{MAASP}{0{,}052 \times (MW - \rho_{kick})} \times Ca_{(bbl/ft)}"
        )
        st.markdown(T["formula_texto"])

    with st.expander(T["exp_glossario"]):
        st.markdown(T["glossario"])

    with st.expander(T["exp_pratica"]):
        st.markdown(T["pratica"])

    with st.expander(T["exp_quiz"]):
        correta_q1 = 1 if margem_atual <= 0 else 0
        quiz.multipla_escolha(
            T["quiz_q1"], T["quiz_q1_opcoes"], correta_q1,
            T["quiz_q1_explicacao"].format(margem=margem_atual),
            key="kt_quiz_q1",
        )
        st.divider()
        quiz.multipla_escolha(
            T["quiz_q2"], T["quiz_q2_opcoes"], T["quiz_q2_correta"], T["quiz_q2_explicacao"],
            key="kt_quiz_q2",
        )
        st.divider()
        quiz.numerica(
            T["quiz_q3"], resposta_certa=maasp(15.0, 12.0, 6000), tolerancia=15,
            unidade="psi", key="kt_quiz_q3", casas=0,
            certo_msg=T["quiz_q3_certo"], errado_msg=T["quiz_q3_errado"],
        )

    with st.expander(T["exp_export"]):
        st.caption(T["export_intro"])
        df = pd.DataFrame({"peso_lama_ppg": pesos, "kick_tolerance_bbl": tolerancias})
        export_utils.csv_download_button(df, "openrig_kick_tolerance.csv", T["csv_botao"])

        pdf_bytes = export_utils.gerar_pdf(
            titulo=f"OpenRig — {T['titulo']}",
            subtitulo=T["pdf_subtitulo"],
            parametros=[
                (T["slider_shoe"], f"{profundidade_sapato:,} ft"),
                (T["slider_mw"], f"{peso_lama:.1f} ppg"),
                (T["slider_fg"], f"{grad_fratura:.1f} ppg"),
                (T["slider_kg"], f"{grad_kick:.1f} ppg"),
                (T["slider_cap"], f"{capacidade_anular:.2f} bbl/ft"),
            ],
            resultados=[
                (T["metrica_maasp"], f"{margem_atual:,.0f} psi"),
                (T["metrica_kt"], f"{tolerancia_atual:,.1f} bbl"),
            ],
            nota=T["pdf_nota"],
        )
        export_utils.pdf_download_button(pdf_bytes, "openrig_kick_tolerance.pdf", T["pdf_botao"])
