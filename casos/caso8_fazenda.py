"""Caso 8 - Gestão agrícola sob incerteza.

Modelo padrão "Family Farm" (Hillier): pecuária (vacas, galinhas) +
lavouras (soja, milho, trigo) maximizando patrimônio.

Parâmetros de pecuária seguem o exercício canônico. Ajuste no topo se
o seu enunciado trouxe valores diferentes.
"""

from dataclasses import dataclass, field

from ortools.linear_solver import pywraplp

ACRES_TOTAL = 640
H1_TOTAL = 4_000      # inverno/primavera
H2_TOTAL = 4_500      # verão/outono

PRECO_H1_VENDA = 5.00
PRECO_H2_VENDA = 5.50

FUNDO_ANIMAIS = 20_000
DESPESA_VIDA = 40_000

# Lavouras: (horas_p1, horas_p2, valor_liquido_acre) — caso base "good weather"
LAVOURAS_BASE = {
    "soja":  {"h1": 1.0, "h2": 1.4, "vl": 70},
    "milho": {"h1": 0.9, "h2": 1.2, "vl": 60},
    "trigo": {"h1": 0.6, "h2": 0.7, "vl": 40},
}
MILHO_MIN_ACRES = 10
TRIGO_MIN_ACRES = 10

# Pecuária (valores de trabalho — calibrados para ser viáveis com os
# limites de terra/trabalho da fazenda; ajuste se o enunciado original
# trouxer outros números).
VACAS = {
    "rebanho_atual": 30,
    "valor_atual": 35_000,
    "preco_compra": 1_200,
    "limite_cabeca": 32,
    "acres_por_cabeca": 1.5,
    "h1_por_cabeca": 50,
    "h2_por_cabeca": 30,
    "retorno_anual_por_cabeca": 850,
    "depreciacao_por_cabeca": 50,
}
GALINHAS = {
    "rebanho_atual": 2_000,
    "valor_atual": 5_000,
    "preco_compra": 3,
    "limite_cabeca": 4_000,
    "acres_por_cabeca": 0.001,
    "h1_por_cabeca": 0.05,
    "h2_por_cabeca": 0.03,
    "retorno_anual_por_cabeca": 3.5,
    "depreciacao_por_cabeca": 0.10,
}

CENARIOS_CLIMA = {
    "good_weather":   {"soja": 70, "milho": 60,  "trigo": 40,  "freq": 0.40},
    "drought":        {"soja": -10,"milho": -15, "trigo": 0,   "freq": 0.20},
    "flood":          {"soja": 15, "milho": 20,  "trigo": 10,  "freq": 0.10},
    "early_frost":    {"soja": 50, "milho": 40,  "trigo": 30,  "freq": 0.15},
    "drought_frost":  {"soja": -15,"milho": -20, "trigo": -10, "freq": 0.10},
    "flood_frost":    {"soja": 10, "milho": 10,  "trigo": 5,   "freq": 0.05},
}


@dataclass
class Cenario:
    nome: str
    valores: dict = field(default_factory=lambda: {k: v["vl"] for k, v in LAVOURAS_BASE.items()})
    fundo_animais: float = FUNDO_ANIMAIS


def resolver(cen: Cenario, verbose: bool = True) -> dict:
    solver = pywraplp.Solver.CreateSolver("GLOP")
    INF = solver.infinity()

    S = solver.NumVar(0, INF, "soja_acres")
    M = solver.NumVar(0, INF, "milho_acres")
    W = solver.NumVar(0, INF, "trigo_acres")
    C = solver.NumVar(0, VACAS["limite_cabeca"] - VACAS["rebanho_atual"], "vacas_compra")
    G = solver.NumVar(0, GALINHAS["limite_cabeca"] - GALINHAS["rebanho_atual"], "galinhas_compra")
    H1 = solver.NumVar(0, INF, "horas_vendidas_p1")
    H2 = solver.NumVar(0, INF, "horas_vendidas_p2")

    total_vacas = VACAS["rebanho_atual"] + C
    total_gal = GALINHAS["rebanho_atual"] + G

    # Terra
    terra = (S + M + W
             + VACAS["acres_por_cabeca"] * total_vacas
             + GALINHAS["acres_por_cabeca"] * total_gal)
    c_terra = solver.Add(terra <= ACRES_TOTAL)

    # Trabalho
    uso_h1 = (LAVOURAS_BASE["soja"]["h1"] * S
              + LAVOURAS_BASE["milho"]["h1"] * M
              + LAVOURAS_BASE["trigo"]["h1"] * W
              + VACAS["h1_por_cabeca"] * total_vacas
              + GALINHAS["h1_por_cabeca"] * total_gal)
    uso_h2 = (LAVOURAS_BASE["soja"]["h2"] * S
              + LAVOURAS_BASE["milho"]["h2"] * M
              + LAVOURAS_BASE["trigo"]["h2"] * W
              + VACAS["h2_por_cabeca"] * total_vacas
              + GALINHAS["h2_por_cabeca"] * total_gal)
    solver.Add(uso_h1 + H1 == H1_TOTAL)
    solver.Add(uso_h2 + H2 == H2_TOTAL)

    # Fundo de compra de animais
    c_fundo = solver.Add(
        VACAS["preco_compra"] * C + GALINHAS["preco_compra"] * G <= cen.fundo_animais
    )

    # Mínimos para alimentação
    solver.Add(M >= MILHO_MIN_ACRES)
    solver.Add(W >= TRIGO_MIN_ACRES)

    # Objetivo: patrimônio incremental ao fim do ano
    receita = (cen.valores["soja"] * S + cen.valores["milho"] * M
               + cen.valores["trigo"] * W
               + VACAS["retorno_anual_por_cabeca"] * total_vacas
               + GALINHAS["retorno_anual_por_cabeca"] * total_gal
               + PRECO_H1_VENDA * H1 + PRECO_H2_VENDA * H2)
    depreciacao = (VACAS["depreciacao_por_cabeca"] * total_vacas
                   + GALINHAS["depreciacao_por_cabeca"] * total_gal)
    custos_compra = VACAS["preco_compra"] * C + GALINHAS["preco_compra"] * G

    obj = receita - depreciacao - custos_compra - DESPESA_VIDA
    solver.Maximize(obj)
    status = solver.Solve()

    if verbose:
        print(f"\n[{cen.nome}]")
    if status != pywraplp.Solver.OPTIMAL:
        if verbose:
            print(f"  Sem solução ótima (status={status})")
        return {"viavel": False}

    val = solver.Objective().Value()
    patrimonio_inicial = VACAS["valor_atual"] + GALINHAS["valor_atual"]
    patrimonio_final = patrimonio_inicial + val

    if verbose:
        print(f"  Soja  = {S.solution_value():.2f} ac")
        print(f"  Milho = {M.solution_value():.2f} ac")
        print(f"  Trigo = {W.solution_value():.2f} ac")
        print(f"  Vacas compradas    = {C.solution_value():.2f}   "
              f"total = {VACAS['rebanho_atual']+C.solution_value():.2f}")
        print(f"  Galinhas compradas = {G.solution_value():.2f}   "
              f"total = {GALINHAS['rebanho_atual']+G.solution_value():.2f}")
        print(f"  Horas vendidas p1 = {H1.solution_value():.2f}   "
              f"p2 = {H2.solution_value():.2f}")
        print(f"  Lucro / variação patrimonial = ${val:,.2f}")
        print(f"  Patrimônio final estimado = ${patrimonio_final:,.2f}")
        print(f"  Dual terra = ${c_terra.dual_value():.4f}/acre   "
              f"Dual fundo = ${c_fundo.dual_value():.4f}/$")

    return {
        "viavel": True, "obj": val,
        "S": S.solution_value(), "M": M.solution_value(), "W": W.solution_value(),
        "dual_fundo": c_fundo.dual_value(),
        "dual_terra": c_terra.dual_value(),
    }


def executar() -> None:
    print("\n== DADOS BASE ==")
    print(f"  Acres: {ACRES_TOTAL}   Trabalho: {H1_TOTAL}h p1 + {H2_TOTAL}h p2")
    print(f"  Fundo p/ animais: ${FUNDO_ANIMAIS:,}   Despesa de vida: ${DESPESA_VIDA:,}")
    print(f"  Valores líquidos (base): {[(k, v['vl']) for k, v in LAVOURAS_BASE.items()]}")

    # 1
    print("\n[1. Componentes verbais do modelo]")
    print("   Conjuntos: lavouras, tipos de animais, períodos de trabalho.")
    print("   Variáveis: acres por cultura, animais comprados, horas vendidas.")
    print("   Restrições: terra, trabalho por período, fundo, alimentação animal.")
    print("   Objetivo: maximizar patrimônio incremental ao fim do ano.")

    # 2/3
    base = resolver(Cenario("2/3. Solução ótima base + análise pós-otimização"))

    # 4. Faixas de otimalidade (estimativa)
    print("\n[4. Faixas de otimalidade — valores líquidos por acre]")
    print("   Aproximação por perturbação ±$5/acre em cada cultura:")
    for lav in ["soja", "milho", "trigo"]:
        for delta in (-5, 5):
            valores = {k: v["vl"] for k, v in LAVOURAS_BASE.items()}
            valores[lav] += delta
            r = resolver(Cenario(f"   sensibilidade {lav} {delta:+d}",
                                 valores=valores), verbose=False)
            if r["viavel"]:
                muda = abs(r["S"] - base["S"]) + abs(r["M"] - base["M"]) + abs(r["W"] - base["W"])
                print(f"     {lav:>6s} {delta:+d}: "
                      f"S={r['S']:.1f}, M={r['M']:.1f}, W={r['W']:.1f}  "
                      f"(plano {'alterou' if muda > 1e-3 else 'manteve'})")

    # 5. Cenários climáticos adversos
    print("\n[5. Reotimização por cenário climático]")
    resultados = {}
    for nome, dados in CENARIOS_CLIMA.items():
        valores = {k: dados[k] for k in ["soja", "milho", "trigo"]}
        r = resolver(Cenario(f"5. {nome}", valores=valores), verbose=False)
        resultados[nome] = r
        if r["viavel"]:
            print(f"   {nome:15s}: lucro = ${r['obj']:,.2f}  "
                  f"(S={r['S']:.0f}, M={r['M']:.0f}, W={r['W']:.0f})")

    # 6. Robustez: avaliar plano "good weather" em cada cenário
    print("\n[6. Avaliação de robustez — plano good_weather aplicado em cada cenário]")
    plano_gw = resultados["good_weather"]
    if plano_gw["viavel"]:
        S0, M0, W0 = plano_gw["S"], plano_gw["M"], plano_gw["W"]
        for nome, dados in CENARIOS_CLIMA.items():
            r_fixo = dados["soja"]*S0 + dados["milho"]*M0 + dados["trigo"]*W0
            print(f"   {nome:15s}: receita cultura plano-gw = ${r_fixo:,.2f}")
    print("   Plano mais robusto: aquele com menor desvio entre cenários")
    print("   (em geral, ↑ trigo / ↓ milho reduz risco em seca/geada).")

    # 7. Valor esperado
    print("\n[7. Valor esperado ponderado por frequência]")
    vl_esperado = {}
    for lav in ["soja", "milho", "trigo"]:
        vl_esperado[lav] = sum(d["freq"] * d[lav] for d in CENARIOS_CLIMA.values())
        print(f"   {lav}: E[VL] = ${vl_esperado[lav]:.2f}/acre")

    # 8. Resolver com valores esperados
    esperado = resolver(Cenario("8. Modelo com valores esperados",
                                 valores=vl_esperado))

    # 9. Preço-sombra do fundo de animais
    print("\n[9. Vale tomar empréstimo a 10%?]")
    if base["viavel"]:
        ds = base["dual_fundo"]
        print(f"   Dual do fundo de animais = ${ds:.4f} por $1 adicional")
        print(f"   Juros 10% ao ano = $0,10 por $1")
        print(f"   {'VALE' if ds > 0.10 else 'NÃO vale'} tomar empréstimo "
              f"({'retorno > juros' if ds > 0.10 else 'retorno <= juros'})")

    # 10. Sensibilidade dos VLs
    print("\n[10. Quais VLs exigem mais precisão?]")
    print("   Coeficientes ativos (valores que mudam o plano com pequena variação)")
    print("   precisam de estimativa mais cuidadosa — ver item 4 para detectar.")

    # 11. Generalização
    print("\n[11. Generalização]")
    print("   Esse padrão (alocação de recurso escasso entre atividades com")
    print("   retorno incerto, sob mínimos operacionais) aparece em:")
    print("   - Portfólio de investimento: aloca capital entre ativos sob cenário")
    print("     de mercado, com despesas mínimas obrigatórias.")
    print("   - Mix de produtos sazonais: capacidade industrial entre SKUs com")
    print("     demanda variável e estoque mínimo de itens estratégicos.")
