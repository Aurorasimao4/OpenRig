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
2. **Produção — curva de declínio (Arps)**: compara os três modelos clássicos
   de declínio de produção (exponencial, hiperbólico, harmônico) e estima
   quando um poço atinge o limite econômico.

## Como rodar

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Stack

- Python 3
- Streamlit (interface)
- NumPy / Pandas (cálculos)
- Plotly (gráficos interativos)

## Próximos passos

- Módulo de perfuração: cálculo de kick tolerance
- Módulo de produção: análise nodal simplificada
- Exportar relatórios em PDF por sessão de estudo
- Traduzir a interface para inglês (alcance internacional)

---
Feito por Aurora — estudante de 42 Luanda com formação em petróleo.
