"""Caso 1 - Transporte de cadeiras infantis (Childfair).

Problema clássico de transporte balanceado.
Minimizar custo total de envio (frete fixo + variável por milha).
"""

from ortools.linear_solver import pywraplp

FABRICAS = ["F1", "F2", "F3"]
CDS = ["CD1", "CD2", "CD3", "CD4"]

OFERTA = {"F1": 12, "F2": 17, "F3": 11}
DEMANDA = {"CD1": 10, "CD2": 10, "CD3": 10, "CD4": 10}

DISTANCIA = {
    ("F1", "CD1"): 800,  ("F1", "CD2"): 1300, ("F1", "CD3"): 400,  ("F1", "CD4"): 700,
    ("F2", "CD1"): 1100, ("F2", "CD2"): 1400, ("F2", "CD3"): 600,  ("F2", "CD4"): 1000,
    ("F3", "CD1"): 600,  ("F3", "CD2"): 1200, ("F3", "CD3"): 800,  ("F3", "CD4"): 900,
}

FRETE_FIXO = 100.0
FRETE_POR_MILHA = 0.50


def custo_por_remessa(origem: str, destino: str) -> float:
    return FRETE_FIXO + FRETE_POR_MILHA * DISTANCIA[(origem, destino)]


def imprimir_dados() -> None:
    print("\n== DADOS ==")
    print(f"Oferta:   {OFERTA}  (total={sum(OFERTA.values())})")
    print(f"Demanda:  {DEMANDA}  (total={sum(DEMANDA.values())})")
    print(f"Frete por remessa = ${FRETE_FIXO:.2f} fixo + ${FRETE_POR_MILHA:.2f}/milha")
    print("\nCusto unitário por remessa ($):")
    print(f"  {'':6}" + "".join(f"{cd:>10}" for cd in CDS))
    for f in FABRICAS:
        linha = [f"{custo_por_remessa(f, cd):>10.2f}" for cd in CDS]
        print(f"  {f:6}" + "".join(linha))


def resolver() -> None:
    solver = pywraplp.Solver.CreateSolver("GLOP")
    if solver is None:
        raise RuntimeError("GLOP indisponível")

    x = {
        (f, cd): solver.NumVar(0, solver.infinity(), f"x_{f}_{cd}")
        for f in FABRICAS for cd in CDS
    }

    for f in FABRICAS:
        solver.Add(sum(x[f, cd] for cd in CDS) == OFERTA[f])
    for cd in CDS:
        solver.Add(sum(x[f, cd] for f in FABRICAS) == DEMANDA[cd])

    solver.Minimize(
        sum(custo_por_remessa(f, cd) * x[f, cd] for f in FABRICAS for cd in CDS)
    )

    status = solver.Solve()
    if status != pywraplp.Solver.OPTIMAL:
        print("Solver não encontrou solução ótima.")
        return

    print("\n== SOLUÇÃO ==")
    print(f"  {'':6}" + "".join(f"{cd:>10}" for cd in CDS))
    for f in FABRICAS:
        linha = [f"{x[f, cd].solution_value():>10.2f}" for cd in CDS]
        print(f"  {f:6}" + "".join(linha))

    custo_total = solver.Objective().Value()
    custo_fixo_total = FRETE_FIXO * sum(OFERTA.values())
    custo_variavel = custo_total - custo_fixo_total

    print(f"\n  Custo total ótimo: ${custo_total:,.2f}")
    print(f"     - parte fixa  : ${custo_fixo_total:,.2f}")
    print(f"     - parte milhas: ${custo_variavel:,.2f}")
    print("\nINTERPRETAÇÃO: a alocação acima minimiza o frete mensal "
          "respeitando oferta de cada fábrica e demanda de cada CD.")


def executar() -> None:
    imprimir_dados()
    resolver()
