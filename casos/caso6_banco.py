"""Caso 6 - Pesquisa de mercado para banco digital.

LP de cotas: minimizar custo de coleta atendendo cotas mínimas por
faixa etária e por região.
"""

from dataclasses import dataclass, field

from ortools.linear_solver import pywraplp

IDADES = ["18-25", "26-40", "41-50", "51+"]
REGIOES = ["silicon_valley", "big_cities", "small_towns"]

CUSTO = {
    ("silicon_valley", "18-25"): 4.75, ("silicon_valley", "26-40"): 6.50,
    ("silicon_valley", "41-50"): 6.50, ("silicon_valley", "51+"):   5.00,
    ("big_cities",     "18-25"): 5.25, ("big_cities",     "26-40"): 5.75,
    ("big_cities",     "41-50"): 6.25, ("big_cities",     "51+"):   6.25,
    ("small_towns",    "18-25"): 6.50, ("small_towns",    "26-40"): 7.50,
    ("small_towns",    "41-50"): 7.50, ("small_towns",    "51+"):   7.25,
}

TOTAL = 2000
COTA_IDADE = {"18-25": 0.20, "26-40": 0.275, "41-50": 0.15, "51+": 0.15}
COTA_REGIAO = {"silicon_valley": 0.15, "big_cities": 0.35, "small_towns": 0.20}

POP_IDADE = {"18-25": 0.25, "26-40": 0.35, "41-50": 0.20, "51+": 0.20}
POP_REGIAO = {"silicon_valley": 0.20, "big_cities": 0.50, "small_towns": 0.30}

MARGEM = 0.15


@dataclass
class Cenario:
    nome: str
    custo: dict = field(default_factory=lambda: dict(CUSTO))
    min_celula: int = 0
    max_18_25: int | None = None
    max_silicon: int | None = None
    cotas_iguais_pop: bool = False  # item 6


def resolver(cen: Cenario) -> dict:
    solver = pywraplp.Solver.CreateSolver("GLOP")
    x = {(r, a): solver.NumVar(0, solver.infinity(), f"x_{r}_{a}")
         for r in REGIOES for a in IDADES}

    solver.Add(sum(x[r, a] for r in REGIOES for a in IDADES) == TOTAL)

    if cen.cotas_iguais_pop:
        for a in IDADES:
            solver.Add(sum(x[r, a] for r in REGIOES) == POP_IDADE[a] * TOTAL)
        for r in REGIOES:
            solver.Add(sum(x[r, a] for a in IDADES) == POP_REGIAO[r] * TOTAL)
    else:
        for a in IDADES:
            solver.Add(sum(x[r, a] for r in REGIOES) >= COTA_IDADE[a] * TOTAL)
        for r in REGIOES:
            solver.Add(sum(x[r, a] for a in IDADES) >= COTA_REGIAO[r] * TOTAL)

    if cen.min_celula > 0:
        for r in REGIOES:
            for a in IDADES:
                solver.Add(x[r, a] >= cen.min_celula)

    if cen.max_18_25 is not None:
        solver.Add(sum(x[r, "18-25"] for r in REGIOES) <= cen.max_18_25)
    if cen.max_silicon is not None:
        solver.Add(sum(x["silicon_valley", a] for a in IDADES) <= cen.max_silicon)

    solver.Minimize(sum(cen.custo[r, a] * x[r, a]
                        for r in REGIOES for a in IDADES))
    status = solver.Solve()

    print(f"\n[{cen.nome}]")
    if status != pywraplp.Solver.OPTIMAL:
        print(f"  Sem solução ótima (status={status})")
        return {"viavel": False}

    custo_total = solver.Objective().Value()
    lance = custo_total * (1 + MARGEM)
    print(f"  {'Região':16s}" + "".join(f"{a:>10s}" for a in IDADES))
    for r in REGIOES:
        linha = [f"{x[r, a].solution_value():>10.1f}" for a in IDADES]
        print(f"  {r:16s}" + "".join(linha))
    print(f"  Custo total mínimo = ${custo_total:,.2f}")
    print(f"  Lance c/ margem {MARGEM:.0%} = ${lance:,.2f}")
    return {"viavel": True, "custo": custo_total, "lance": lance}


def executar() -> None:
    print("\n== DADOS BASE ==")
    print(f"  Total de entrevistados: {TOTAL}")
    print(f"  Cotas mínimas idade: {COTA_IDADE}")
    print(f"  Cotas mínimas região: {COTA_REGIAO}")
    print("  Custo unitário por (região, idade):")
    print(f"  {'':16s}" + "".join(f"{a:>10s}" for a in IDADES))
    for r in REGIOES:
        print(f"  {r:16s}" + "".join(f"{CUSTO[r,a]:>10.2f}" for a in IDADES))

    # 1/2. Modelo base e lance
    base = resolver(Cenario("1/2. Modelo base + lance c/ margem 15%"))

    # 3. Min 50 por célula
    resolver(Cenario("3. Mín. 50 pessoas em cada (região,idade)", min_celula=50))

    # 4. Max 600 do 18-25 e max 650 silicon
    resolver(Cenario("4. Máx 600 (18-25) e máx 650 Silicon Valley",
                     max_18_25=600, max_silicon=650))

    # 5. Custos do grupo 18-25 atualizados (assumimos +15% — ajustar se necessário)
    AJUSTE = 1.15
    print(f"\n  [Item 5 — PDF não trouxe a nova tabela de custos para 18-25.]")
    print(f"  Aplicando ajuste exemplificativo de +{int((AJUSTE-1)*100)}% sobre a")
    print(f"  faixa 18-25 para demonstrar o efeito. Edite o módulo se houver")
    print(f"  tabela específica no enunciado original.")
    custo_novo = dict(CUSTO)
    for r in REGIOES:
        custo_novo[r, "18-25"] = round(CUSTO[r, "18-25"] * AJUSTE, 2)
    resolver(Cenario("5. Custos 18-25 atualizados (+15%)", custo=custo_novo))

    # 6. Cotas iguais aos percentuais populacionais
    rigido = resolver(Cenario("6. Cotas FIXAS = percentuais populacionais",
                              cotas_iguais_pop=True))
    if base["viavel"] and rigido["viavel"]:
        delta = rigido["custo"] - base["custo"]
        print(f"\n   Aumento de custo vs item 1: ${delta:,.2f} "
              f"({delta/base['custo']*100:.2f}%)")
        print(f"   Novo lance com margem 15% = ${rigido['lance']:,.2f}")
