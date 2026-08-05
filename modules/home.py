"""
Página inicial do OpenRig: apresentação do projeto para quem abre o app
pela primeira vez (estudantes, professores, ou qualquer visitante).
"""

import streamlit as st


def render():
    st.html(
        """
        <div style="padding: 8px 0 24px 0;">
            <h1 style="margin-bottom: 4px;">🛢️ OpenRig</h1>
            <p style="font-size: 18px; color: #9a9890; margin-top: 0;">
                Simulações interativas de engenharia de petróleo, gratuitas e de código aberto.
            </p>
        </div>
        """
    )

    st.markdown(
        """
        Estudantes de engenharia de petróleo frequentemente aprendem a teoria em sala
        de aula mas não têm acesso às ferramentas que a indústria usa no dia a dia —
        softwares como Petrel ou PROSPER custam milhares de dólares em licenças.

        O **OpenRig** existe para preencher essa lacuna: cada módulo pega um conceito
        fundamental de perfuração ou produção e transforma numa simulação visual e
        interativa, onde o estudante mexe nos parâmetros e vê o resultado na hora —
        sem precisar de licença, sem custo, direto no navegador.
        """
    )

    st.divider()

    st.markdown("### Módulos disponíveis")

    col1, col2 = st.columns(2)
    col3, col4 = st.columns(2)

    with col1:
        st.markdown("#### 🔩 Pressão hidrostática")
        st.caption("Perfuração")
        st.markdown(
            "Como o peso de lama controla a pressão no poço, e o que acontece "
            "fora da janela segura entre pressão de poros e de fratura."
        )

    with col2:
        st.markdown("#### ⚠️ Kick tolerance")
        st.caption("Perfuração")
        st.markdown(
            "Quanto de influxo o poço aguenta receber com segurança — e por que "
            "mais peso de lama nem sempre é a resposta certa."
        )

    with col3:
        st.markdown("#### 📉 Curva de declínio")
        st.caption("Produção")
        st.markdown(
            "Como a produção de um poço cai ao longo do tempo nos três modelos "
            "clássicos de Arps, e quando ele deixa de ser viável."
        )

    with col4:
        st.markdown("#### 🔀 Análise nodal")
        st.caption("Produção")
        st.markdown(
            "Como a curva de entrega do reservatório (IPR) e a curva de "
            "exigência da coluna de produção (VLP) se cruzam para definir a "
            "vazão real do poço."
        )

    st.divider()

    st.markdown(
        """
        ### Para quem é este projeto

        - **Estudantes** que querem construir intuição prática sobre conceitos que,
          no papel, ficam abstratos.
        - **Professores** que querem uma ferramenta visual de apoio em aula, sem
          depender de laboratórios com software licenciado.
        - **Qualquer pessoa curiosa** sobre como a indústria de petróleo pensa e
          toma decisões técnicas.

        Use o menu ao lado para explorar cada módulo.
        """
    )
