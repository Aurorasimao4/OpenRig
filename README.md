# OpenRig - Simulador educacional de engenharia de petróleo

Ferramenta interativa em Python (Streamlit) para ensinar conceitos fundamentais
de perfuração e produção de petróleo — pensada para facilitar os estudantes a visualizarem como funcionam as funções chave das lições de Perfuração e Produção.

## Por que este projeto

Estudantes de engenharia de petróleo em Angola frequentemente aprendem a teoria
mas não conseguem construir intuição prática, porque as licenças de software
usadas na indústria custam milhares de dólares. Este projeto traduz conceitos
centrais em simulações visuais e gratuitas, de código aberto.

## Módulos

1. **Perfuração — pressão hidrostática e peso de lama**: mostra como a
   densidade do fluido de perfuração controla a pressão contra a formação,
   e o que acontece fora da janela segura (kick ou perda de circulação).
2. **Perfuração — kick tolerance**: quanto de influxo o poço aguenta receber
   com segurança antes de fraturar a formação no sapato do revestimento, e
   por que aumentar o peso de lama nem sempre aumenta essa margem.
3. **Produção — curva de declínio (Arps)**: compara os três modelos clássicos
   de declínio de produção (exponencial, hiperbólico, harmônico) e estima
   quando um poço atinge o limite econômico.
4. **Produção — análise nodal (simplificada)**: cruza a curva de entrega do
   reservatório (IPR, modelo de Vogel) com a curva de exigência da coluna
   de produção (VLP) para achar a vazão real de operação do poço.

## Como rodar

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Cenários compartilháveis

Cada módulo sincroniza seus valores com os parâmetros da URL. Isso significa
que a barra de endereço sempre reflete o cenário exato que você está vendo —
um professor pode montar um cenário específico (ex: um poço próximo do limite
de kick) e mandar o link direto para a turma resolver, sem precisar de login
nem de nenhuma configuração extra.

## Stack

- Python 3
- Streamlit (interface)
- NumPy / Pandas (cálculos)
- Plotly (gráficos interativos)

## Próximos passos

- Módulo de perfuração: well control (kill sheet)
- Exportar relatórios em PDF/CSV por sessão de estudo
- Traduzir a interface para inglês (alcance internacional)
- Exercícios com correção automática em cada módulo

## Licença

Código aberto sob [MIT](LICENSE) — estude, adapte, use em sala de aula e
contribua à vontade.

---
Feito por Aurora — estudante de 42 Luanda com formação em petróleo.
