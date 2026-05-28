"""Caso 2 - Planejamento de produção automotiva.

Mix de produção (Thrillseeker x Cruiser) com análise de sensibilidade.
Considera 4 portas/Thrillseeker e 2 portas/Cruiser (padrão Hillier).
"""

from dataclasses import dataclass

from ortools.linear_solver import pywraplp

LUCRO_T = 3600.0
LUCRO_C = 5400.0
HORAS_T = 6.0
HORAS_C = 10.5
PORTAS_T = 4
PORTAS_C = 2
CAP_HORAS = 48_000
CAP_PORTAS = 20_000
DEM_C = 3_500


@dataclass
class Cenario:
    lucro_t: float = LUCRO_T
    lucro_c: float = LUCRO_C
    horas_t: float = HORAS_T
    horas_c: float = HORAS_C
    cap_horas: float = CAP_HORAS
    cap_portas: float = CAP_PORTAS
    dem_c: float = DEM_C
    dem_c_min: float = 0.0  # forçar C = dem_c (item 9)


def resolver(cen: Cenario, descricao: str) -> dict:
    solver = pywraplp.Solver.CreateSolver("GLOP")
    T = solver.NumVar(0, solver.infinity(), "Thrillseeker")
    C = solver.NumVar(0, solver.infinity(), "Cruiser")

    c_horas = solver.Add(cen.horas_t * T + cen.horas_c * C <= cen.cap_horas)
    c_portas = solver.Add(PORTAS_T * T + PORTAS_C * C <= cen.cap_portas)
    solver.Add(C <= cen.dem_c)
    if cen.dem_c_min > 0:
        solver.Add(C >= cen.dem_c_min)

    solver.Maximize(cen.lucro_t * T + cen.lucro_c * C)
    status = solver.Solve()
    if status != pywraplp.Solver.OPTIMAL:
        print(f"[{descricao}] solução não ótima (status={status})")
        return {"viavel": False}

    res = {
        "viavel": True,
        "T": T.solution_value(),
        "C": C.solution_value(),
        "lucro": solver.Objective().Value(),
        "dual_horas": c_horas.dual_value(),
        "dual_portas": c_portas.dual_value(),
    }
    print(f"\n[{descricao}]")
    print(f"  Thrillseeker = {res['T']:.2f}   Cruiser = {res['C']:.2f}")
    print(f"  Lucro ótimo  = ${res['lucro']:,.2f}")
    print(f"  Dual horas   = ${res['dual_horas']:.4f}/h     "
          f"Dual portas = ${res['dual_portas']:.4f}/porta")
    return res


def executar() -> None:
    print("\n== DADOS BASE ==")
    print(f"  Lucros: Thrillseeker ${LUCRO_T}, Cruiser ${LUCRO_C}")
    print(f"  Horas:  {HORAS_T}h/T, {HORAS_C}h/C  (capacidade {CAP_HORAS}h)")
    print(f"  Portas: {PORTAS_T}/T, {PORTAS_C}/C  (capacidade {CAP_PORTAS})")
    print(f"  Demanda max Cruiser: {DEM_C}")

    # 1. Base
    base = resolver(Cenario(), "1. Plano ótimo base")

    # 2. Campanha +20% demanda Cruiser, custo $500.000
    camp = resolver(Cenario(dem_c=DEM_C * 1.20), "2. Campanha (+20% dem Cruiser)")
    delta_lucro = camp["lucro"] - base["lucro"]
    print(f"   Δlucro vs base = ${delta_lucro:,.2f} — custo campanha $500.000")
    print(f"   Decisão: {'FAZER campanha' if delta_lucro > 500_000 else 'NÃO fazer'} "
          f"(ganho {'>' if delta_lucro > 500_000 else '<='} custo)")

    # 3. Horas extras +25%
    he = resolver(Cenario(cap_horas=CAP_HORAS * 1.25), "3. Horas extras (+25%)")
    delta_he = he["lucro"] - base["lucro"]
    print(f"   Δlucro vs base = ${delta_he:,.2f}")

    # 4. Valor máximo a pagar por hora extra
    extras = CAP_HORAS * 0.25
    print(f"\n[4. Valor máx pelo pacote de horas extras]")
    print(f"   Δlucro = ${delta_he:,.2f} para {extras:.0f}h extras")
    print(f"   Valor médio por hora = ${delta_he/extras:.2f}/h "
          f"(equivale ao preço-sombra inicial das horas: ${base['dual_horas']:.2f}/h)")
    print(f"   Como dual decresce com a capacidade, pagar até o Δlucro total = "
          f"${delta_he:,.2f} acima do custo normal.")

    # 5. Campanha + horas extras simultaneas
    ce = resolver(
        Cenario(dem_c=DEM_C * 1.20, cap_horas=CAP_HORAS * 1.25),
        "5. Campanha + Horas extras",
    )
    delta_ce = ce["lucro"] - base["lucro"]
    print(f"   Δlucro vs base = ${delta_ce:,.2f}")

    # 6. Avaliar custo total das duas decisões
    custo_camp = 500_000
    custo_he_max = 1_600_000
    ganho_liquido = delta_ce - custo_camp - custo_he_max
    print(f"\n[6. Avaliação econômica do item 5]")
    print(f"   Δlucro bruto = ${delta_ce:,.2f}")
    print(f"   Custos: campanha ${custo_camp:,} + horas extras ${custo_he_max:,} "
          f"= ${custo_camp + custo_he_max:,}")
    print(f"   Ganho líquido = ${ganho_liquido:,.2f}")
    print(f"   Decisão: {'VANTAJOSA' if ganho_liquido > 0 else 'NÃO vantajosa'}")

    # 7. Lucro Thrillseeker cai para $2.800
    resolver(Cenario(lucro_t=2_800), "7. Lucro Thrillseeker = $2.800")

    # 8. Tempo Thrillseeker sobe para 7,5h
    resolver(Cenario(horas_t=7.5), "8. Tempo Thrillseeker = 7,5h")

    # 9. Forçar C = 3.500 (ou demanda total)
    c9 = resolver(Cenario(dem_c_min=DEM_C), "9. Forçar Cruiser = 3.500")
    queda = base["lucro"] - c9["lucro"]
    print(f"   Queda de lucro vs base = ${queda:,.2f}")
    print(f"   Limite aceitável = $2.000.000 → "
          f"{'ACEITÁVEL' if queda <= 2_000_000 else 'INACEITÁVEL'}")

    # 10. Decisão final combinada (6, 7, 8)
    print(f"\n[10. Decisão final combinando 6, 7, 8]")
    final = resolver(
        Cenario(
            lucro_t=2_800, horas_t=7.5,
            dem_c=DEM_C * 1.20, cap_horas=CAP_HORAS * 1.25,
        ),
        "10. Cenário combinado (campanha + extras + lucro T cai + horas T sobem)",
    )
    delta_final = final["lucro"] - base["lucro"] - custo_camp - custo_he_max
    print(f"   Ganho líquido combinado vs base = ${delta_final:,.2f}")
    print(f"   Recomendação: {'IMPLEMENTAR' if delta_final > 0 else 'NÃO implementar'}")
