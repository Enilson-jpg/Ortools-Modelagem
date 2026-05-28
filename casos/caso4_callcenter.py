"""Caso 4 - Escala de operadores em central de atendimento.

Set covering / scheduling MIP.

Premissa: integrais seguem padrão T-A-T-A (telefone nos blocos 1 e 3),
ou seja, atendem nos turnos [s, s+2) e [s+4, s+6).

Observação: a demanda de espanhol no turno 19-21 é >=1, mas integrais
espanhóis só iniciam até 13h (terminam telefone em 19h) e parciais só
falam inglês. O modelo cobre essa demanda via folga penalizada (com
penalidade alta), para evitar inviabilidade e mostrar a lacuna estrutural.
"""

import math

from ortools.linear_solver import pywraplp

TURNOS = ["7-9", "9-11", "11-13", "13-15", "15-17", "17-19", "19-21"]
CHAMADAS_HORA = {"7-9": 40, "9-11": 85, "11-13": 70,
                 "13-15": 95, "15-17": 80, "17-19": 35, "19-21": 10}

CAP_OP_HORA = 6
PCT_ESPANHOL = 0.20

INICIOS_INTEGRAL = ["7", "9", "11", "13"]
INICIOS_PARCIAL = ["15", "17"]

# Quais turnos cada início integral cobre (padrão T-A-T-A)
COBERTURA_INTEGRAL = {
    "7":  ["7-9",   "11-13"],
    "9":  ["9-11",  "13-15"],
    "11": ["11-13", "15-17"],
    "13": ["13-15", "17-19"],
}
COBERTURA_PARCIAL = {
    "15": ["15-17", "17-19"],
    "17": ["17-19", "19-21"],
}

# Custo de 1 funcionário no telefone em cada bloco (2h)
CUSTO_BLOCO = {"7-9": 20, "9-11": 20, "11-13": 20, "13-15": 20,
               "15-17": 20, "17-19": 24, "19-21": 24}


def demanda_por_turno() -> dict:
    """Operadores inteiros necessários por idioma e turno."""
    demanda = {}
    for t in TURNOS:
        chamadas = CHAMADAS_HORA[t]
        sp = math.ceil((PCT_ESPANHOL * chamadas) / CAP_OP_HORA)
        en = math.ceil(((1 - PCT_ESPANHOL) * chamadas) / CAP_OP_HORA)
        demanda[t] = {"en": en, "sp": sp, "total": en + sp}
    return demanda


def custo_integral(inicio: str) -> float:
    return sum(CUSTO_BLOCO[t] for t in COBERTURA_INTEGRAL[inicio])


def custo_parcial(inicio: str) -> float:
    return sum(CUSTO_BLOCO[t] for t in COBERTURA_PARCIAL[inicio])


def resolver(demanda: dict, bilingue: bool, restricao_extra=None,
             titulo: str = "") -> dict:
    solver = pywraplp.Solver.CreateSolver("CBC")
    INF = solver.infinity()

    if bilingue:
        F = {s: solver.IntVar(0, INF, f"F_{s}") for s in INICIOS_INTEGRAL}
        P = {s: solver.IntVar(0, INF, f"P_{s}") for s in INICIOS_PARCIAL}
        FE = FS = None
    else:
        FE = {s: solver.IntVar(0, INF, f"FE_{s}") for s in INICIOS_INTEGRAL}
        FS = {s: solver.IntVar(0, INF, f"FS_{s}") for s in INICIOS_INTEGRAL}
        P  = {s: solver.IntVar(0, INF, f"P_{s}")  for s in INICIOS_PARCIAL}
        F = None

    # Slack para espanhol em turnos sem cobertura possível
    slack = {t: solver.NumVar(0, INF, f"slack_{t}") for t in TURNOS}
    PENALIDADE = 10_000

    for t in TURNOS:
        if bilingue:
            cob = (sum(F[s] for s in INICIOS_INTEGRAL if t in COBERTURA_INTEGRAL[s])
                   + sum(P[s] for s in INICIOS_PARCIAL if t in COBERTURA_PARCIAL[s]))
            solver.Add(cob + slack[t] >= demanda[t]["total"])
        else:
            cob_en = (sum(FE[s] for s in INICIOS_INTEGRAL if t in COBERTURA_INTEGRAL[s])
                      + sum(P[s] for s in INICIOS_PARCIAL if t in COBERTURA_PARCIAL[s]))
            cob_sp = sum(FS[s] for s in INICIOS_INTEGRAL if t in COBERTURA_INTEGRAL[s])
            solver.Add(cob_en >= demanda[t]["en"])
            solver.Add(cob_sp + slack[t] >= demanda[t]["sp"])

    if restricao_extra:
        restricao_extra(solver, FE, FS, F, P)

    if bilingue:
        custo = (sum(custo_integral(s) * F[s] for s in INICIOS_INTEGRAL)
                 + sum(custo_parcial(s)  * P[s] for s in INICIOS_PARCIAL))
    else:
        custo = (sum(custo_integral(s) * (FE[s] + FS[s]) for s in INICIOS_INTEGRAL)
                 + sum(custo_parcial(s) * P[s] for s in INICIOS_PARCIAL))
    custo += PENALIDADE * sum(slack[t] for t in TURNOS)
    solver.Minimize(custo)

    status = solver.Solve()
    if status not in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
        print(f"[{titulo}] sem solução (status={status})")
        return {"viavel": False}

    if titulo:
        print(f"\n[{titulo}]")
    res = {"viavel": True, "custo_total": 0.0, "slacks": {}}
    if bilingue:
        print(f"  Integrais bilíngues por início: "
              f"{ {s: int(F[s].solution_value()) for s in INICIOS_INTEGRAL} }")
        print(f"  Parciais por início: "
              f"{ {s: int(P[s].solution_value()) for s in INICIOS_PARCIAL} }")
        res["custo_total"] = (sum(custo_integral(s) * F[s].solution_value()
                                  for s in INICIOS_INTEGRAL)
                              + sum(custo_parcial(s) * P[s].solution_value()
                                    for s in INICIOS_PARCIAL))
    else:
        print(f"  Integrais inglês:   "
              f"{ {s: int(FE[s].solution_value()) for s in INICIOS_INTEGRAL} }")
        print(f"  Integrais espanhol: "
              f"{ {s: int(FS[s].solution_value()) for s in INICIOS_INTEGRAL} }")
        print(f"  Parciais inglês:    "
              f"{ {s: int(P[s].solution_value())  for s in INICIOS_PARCIAL} }")
        res["custo_total"] = (
            sum(custo_integral(s) * (FE[s].solution_value() + FS[s].solution_value())
                for s in INICIOS_INTEGRAL)
            + sum(custo_parcial(s) * P[s].solution_value() for s in INICIOS_PARCIAL))

    folgas = {t: slack[t].solution_value() for t in TURNOS if slack[t].solution_value() > 1e-6}
    if folgas:
        print(f"  ATENÇÃO: folgas (espanhol não coberto) = {folgas}")
    print(f"  Custo total (só telefone) = ${res['custo_total']:,.2f}")
    return res


def executar() -> None:
    print("\n== DADOS ==")
    for t in TURNOS:
        print(f"  Turno {t:6s}: {CHAMADAS_HORA[t]} chamadas/h")
    print(f"  Produtividade = {CAP_OP_HORA} chamadas/h; espanhol = {PCT_ESPANHOL:.0%}")

    demanda = demanda_por_turno()
    print("\n== 1. OPERADORES POR TURNO (inteiros) ==")
    print(f"  {'Turno':8s} {'Inglês':>8s} {'Espanhol':>10s} {'Total':>8s}")
    for t in TURNOS:
        d = demanda[t]
        print(f"  {t:8s} {d['en']:>8d} {d['sp']:>10d} {d['total']:>8d}")

    # 2/3. Modelo monolíngue + resolução
    print("\n== 2/3. MODELO MONOLÍNGUE — minimizar custo ==")
    base = resolver(demanda, bilingue=False, titulo="3. Solução modelo monolíngue")

    # 4. Restrição extra FE_13 <= 1
    print("\n== 4. Restrição: integral inglês iniciando 13h <= 1 ==")
    def restr4(solver, FE, FS, F, P):
        solver.Add(FE["13"] <= 1)
    resolver(demanda, bilingue=False, restricao_extra=restr4,
             titulo="4. FE_13 <= 1")

    # 5. Bilíngues -> demanda por turno = total
    print("\n== 5. TODOS BILÍNGUES — operadores por turno ==")
    for t in TURNOS:
        print(f"  {t}: {demanda[t]['total']} operadores")

    # 6. Modelo bilíngue
    print("\n== 6. MODELO BILÍNGUE — minimizar custo ==")
    bili = resolver(demanda, bilingue=True, titulo="6. Solução modelo bilíngue")

    # 7. % máximo de aumento salarial bilíngue vs monolíngue
    print("\n== 7. % máximo de aumento salarial bilíngue ==")
    if base["viavel"] and bili["viavel"] and bili["custo_total"] > 0:
        pct = (base["custo_total"] / bili["custo_total"] - 1) * 100
        print(f"   Custo monolíngue ótimo: ${base['custo_total']:,.2f}")
        print(f"   Custo bilíngue ótimo  : ${bili['custo_total']:,.2f}")
        if pct >= 0:
            print(f"   Aumento máximo aceitável no salário-hora bilíngue: {pct:.2f}%")
        else:
            print(f"   Bilíngue já custa mais que monolíngue — não suporta aumento.")
    else:
        print("   Comparação indisponível.")

    # 8. Melhorias operacionais
    print("\n== 8. Sugestões operacionais (texto) ==")
    print("   - Permitir integrais bilíngues a custo intermediário (mais flexível).")
    print("   - Adicionar parciais com início 13h ou 19h para cobrir picos/cauda.")
    print("   - Implementar callback / fila de espera para alisar picos.")
    print("   - IVR multilíngue para triagem antes da operadora humana.")
    print("   - Cross-training para que espanhol cubra inglês em emergência.")
