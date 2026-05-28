# Projeto de Modelagem com OR-Tools

Solução dos 8 casos do trabalho de Pesquisa Operacional usando Google OR-Tools.

## Estrutura

```
projeto/
├── main.py                  # Menu CLI (ponto de entrada)
├── requirements.txt         # Dependências
├── README.md
└── casos/
    ├── __init__.py
    ├── caso1_transporte.py      # Childfair (transporte)
    ├── caso2_automotiva.py      # Thrillseeker/Cruiser (mix de produção)
    ├── caso3_cafeteria.py       # Diet problem (batata/vagem)
    ├── caso4_callcenter.py      # Escala hospital (set covering)
    ├── caso5_trendlines.py      # Coleção de moda
    ├── caso6_banco.py           # Pesquisa de mercado
    ├── caso7_escolas.py         # Alocação de estudantes
    └── caso8_fazenda.py         # Gestão agrícola sob incerteza
```

## Instalação

Requer Python 3.9+.

```bash
pip install -r requirements.txt
```

## Execução

```bash
python main.py
```

O menu apresenta as 8 opções. Cada caso:
1. Exibe os dados do problema
2. Constrói e resolve o modelo com OR-Tools
3. Mostra a solução numérica
4. Responde as perguntas do enunciado
5. Executa cenários de sensibilidade quando aplicável

## Solvers utilizados

- **GLOP**: LP contínuo (casos 1, 2, 3, 6, 7 base, 8)
- **CBC**: MIP (casos 4, 5, 7 item 4)
