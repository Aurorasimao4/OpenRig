"""
Exportação de cada módulo: CSV com os dados do gráfico atual, e PDF com um
resumo dos parâmetros e resultados da sessão de estudo — pensado para o
aluno anexar como comprovante de uma tarefa, ou o professor revisar depois.

PDF gerado com fpdf2 (puro Python, sem dependência de sistema como um
navegador headless — leve o bastante para rodar tranquilo em hospedagem
gratuita como o Render).

As fontes core do fpdf2 (Helvetica) só suportam Latin-1, que cobre acentos
do português (ã, ç, õ...) mas não travessão, aspas curvas nem emoji. Por
isso todo texto passa por `_pdf_safe` antes de entrar no PDF.
"""

from datetime import datetime

import pandas as pd
import streamlit as st
from fpdf import FPDF

MARGEM_MM = 15

_SUBSTITUICOES_PDF = {
    "—": "-", "–": "-", "“": '"', "”": '"', "‘": "'", "’": "'",
    "…": "...", "→": "->", "≈": "~",
}


def _pdf_safe(texto: str) -> str:
    """Troca pontuação tipográfica comum por equivalentes Latin-1 e descarta o resto (emoji etc.)."""
    for original, troca in _SUBSTITUICOES_PDF.items():
        texto = texto.replace(original, troca)
    return texto.encode("latin-1", errors="ignore").decode("latin-1")


def csv_download_button(df: pd.DataFrame, nome_arquivo: str, rotulo: str) -> None:
    st.download_button(
        rotulo, df.to_csv(index=False).encode("utf-8"),
        file_name=nome_arquivo, mime="text/csv",
    )


def gerar_pdf(
    titulo: str,
    subtitulo: str,
    parametros: list[tuple[str, str]],
    resultados: list[tuple[str, str]],
    nota: str | None = None,
    rodape: str = "Gerado pelo OpenRig",
) -> bytes:
    """Monta um PDF de 1 página: título, parâmetros usados, resultados e uma nota opcional."""
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=MARGEM_MM)
    pdf.set_margin(MARGEM_MM)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.multi_cell(0, 10, text=_pdf_safe(titulo), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(100, 100, 100)
    pdf.multi_cell(0, 6, text=_pdf_safe(subtitulo), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

    def _secao(nome: str, linhas: list[tuple[str, str]]) -> None:
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, text=_pdf_safe(nome), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 11)
        for rotulo, valor in linhas:
            pdf.cell(0, 7, text=_pdf_safe(f"  {rotulo}: {valor}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    _secao(_pdf_safe("Parâmetros"), parametros)
    _secao(_pdf_safe("Resultados"), resultados)

    if nota:
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(120, 120, 120)
        pdf.multi_cell(0, 5, text=_pdf_safe(nota), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)

    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(150, 150, 150)
    pdf.cell(0, 5, text=_pdf_safe(f"{rodape} - {datetime.now():%Y-%m-%d %H:%M}"))

    return bytes(pdf.output())


def pdf_download_button(pdf_bytes: bytes, nome_arquivo: str, rotulo: str) -> None:
    st.download_button(rotulo, pdf_bytes, file_name=nome_arquivo, mime="application/pdf")
