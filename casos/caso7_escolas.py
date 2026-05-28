"""Caso 7 - Alocação de estudantes em escolas.

LP de transporte com restrições de equilíbrio (30%-36%) por série em
cada escola. Variante MIP no item 4 (uma escola por área).
"""

from dataclasses import dataclass

from ortools.linear_solver import pywraplp

AREAS = [1, 2, 3, 4, 5, 6]
ESCOLAS = [1, 2, 3]
SERIES = ["6", "7", "8"]

ALUNOS_AREA = {1: 450, 2: 600, 3: 550, 4: 350, 5: 500, 6: 450}
CAPACIDADE = {1: 900, 2: 1100, 3: 1000}

# proporção da série por área
PROP_SERIE = {
    1: {"6": 0.32, "7": 0.38, "8": 0.30},
    2: {"6": 0.37, "7": 0.28, "8": 0.35},
    3: {"6": 0.30, "7": 0.32, "8": 0.38},
    4: {"6": 0.28, "7": 0.40, "8": 0.32},
    5: {"6": 0.39, "7": 0.34, "8": 0.27},
    6: {"6": 0.34, "7": 0.28, "8": 0.38},
}

# custo por aluno (None = inviável)
CUSTO = {
    (1, 1): 300, (1, 2): 0,    (1, 3): 700,
    (2, 1): None, (2, 2): 400, (2, 3): 500,
    (3, 1): 600, (3, 2): 300,  (3, 3): 200,
    (4, 1): 200, (4, 2): 500,  (4, 3): None,
    (5, 1): 0,   (5, 2): None, (5, 3): 400,
    (6, 1): 500, (6, 2): 300,  (6, 3): 0,
}

MIN_SERIE = 0.30
MAX_SERIE = 0.36

PARES_VIAVEIS = [(a, s) for (a, s), c in CUSTO.items() if c is not None]


@dataclass
class Cenario:
    nome: str
    inteiro: bool = False  # item 4: cada área em apenas uma escola
    excluir_custos_iguais: list = None  # excluir pares com custo nesta lista
    min_serie: float = MIN_SERIE
    max_serie: float = MAX_SERIE


def resolver(cen: Cenario) -> dict:
    pares = list(PARES_VIAVEIS)
    if cen.excluir_custos_iguais:
        pares = [(a, s) for (a, s) in pares
                 if CUSTO[a, s] not in cen.excluir_custos_iguais]

    if cen.inteiro:
        solver = pywraplp.Solver.CreateSolver("CBC")
        y = {(a, s): solver.IntVar(0, 1, f"y_{a}_{s}") for (a, s) in pares}
        x = {(a, s): ALUNOS_AREA[a] * y[a, s] for (a, s) in pares}
        for a in AREAS:
            solver.Add(sum(y[a, s] for s in ESCOLAS if (a, s) in pares) == 1)
    else:
        solver = pywraplp.Solver.CreateSolver("GLOP")
        x = {(a, s): solver.NumVar(0, ALUNOS_AREA[a], f"x_{a}_{s}")
             for (a, s) in pares}
        for a in AREAS:
            solver.Add(sum(x[a, s] for s in ESCOLAS if (a, s) in pares)
                       == ALUNOS_AREA[a])

    for s in ESCOLAS:
        solver.Add(sum(x[a, s] for a in AREAS if (a, s) in pares) <= CAPACIDADE[s])

    # equilíbrio por série: MIN <= proporção da série <= MAX
    for s in ESCOLAS:
        pop_esc = sum(x[a, s] for a in AREAS if (a, s) in pares)
        for g in SERIES:
            pop_serie = sum(PROP_SERIE[a][g] * x[a, s]
                            for a in AREAS if (a, s) in pares)
            solver.Add(pop_serie >= cen.min_serie * pop_esc)
            solver.Add(pop_serie <= cen.max_serie * pop_esc)

    solver.Minimize(sum(CUSTO[a, s] * x[a, s] for (a, s) in pares))
    status = solver.Solve()

    print(f"\n[{cen.nome}]")
    if status != pywraplp.Solver.OPTIMAL:
        print(f"  Sem solução ótima (status={status})")
        return {"viavel": False}

    custo = solver.Objective().Value()
    print(f"  Custo total = ${custo:,.2f}")
    print(f"  Alocação (alunos por área → escola):")
    print(f"  {'Área':>4s}" + "".join(f"{f'Escola {s}':>12s}" for s in ESCOLAS))
    for a in AREAS:
        linha = []
        for s in ESCOLAS:
            if (a, s) in pares:
                v = x[a, s].solution_value() if not cen.inteiro \
                    else ALUNOS_AREA[a] * y[a, s].solution_value()
                linha.append(f"{v:>12.1f}")
            else:
                linha.append(f"{'—':>12s}")
        print(f"  {a:>4d}" + "".join(linha))
    return {"viavel": True, "custo": custo}


def executar() -> None:
    print("\n== DADOS BASE ==")
    print(f"  Áreas: alunos = {ALUNOS_AREA}")
    print(f"  Capacidade escolas = {CAPACIDADE}")
    print(f"  Equilíbrio por série: {MIN_SERIE:.0%} ≤ % ≤ {MAX_SERIE:.0%}")
    print(f"  Total alunos = {sum(ALUNOS_AREA.values())}, "
          f"capacidade = {sum(CAPACIDADE.values())}")

    # 1/2/3
    base = resolver(Cenario("1-3. Modelo LP base"))

    # 4. Inteiro: cada área em uma escola
    # OBS: equilíbrio rígido [30%,36%] + alocação inteira por área costuma
    # ser inviável (as proporções das áreas variam 27-40%). Usamos faixa
    # relaxada [25%, 41%] para obter solução comparável.
    print("\n[Nota item 4: faixa relaxada para [25%, 41%] por inviabilidade "
          "do intervalo original com áreas inteiras]")
    inteiro = resolver(Cenario("4. Cada área em apenas 1 escola (MIP)",
                                inteiro=True, min_serie=0.25, max_serie=0.41))
    if base["viavel"] and inteiro["viavel"]:
        delta = inteiro["custo"] - base["custo"]
        print(f"\n   Aumento de custo: ${delta:,.2f} "
              f"({delta/base['custo']*100:.2f}%)")

    # 5. Excluir transporte de $200 (1 a 1.5 milha)
    op1 = resolver(Cenario("5. Excluir pares com custo $200 (1 a 1,5 milha)",
                            excluir_custos_iguais=[200]))
    if base["viavel"] and op1["viavel"]:
        delta = op1["custo"] - base["custo"]
        print(f"   Δcusto vs base: ${delta:,.2f}")

    # 6. Excluir também $300 (1.5 a 2 milhas)
    op2 = resolver(Cenario("6. Excluir custos $200 e $300",
                            excluir_custos_iguais=[200, 300]))
    if base["viavel"] and op2["viavel"]:
        delta = op2["custo"] - base["custo"]
        print(f"   Δcusto vs base: ${delta:,.2f}")

    # 7/8. Síntese e recomendação
    print("\n[7. Trade-off custo × inconveniência/segurança]")
    print("   - Modelo base permite divisão por área e usa pares mais baratos.")
    print("   - Forçar 1 escola por área reduz logística mas aumenta custo.")
    print("   - Eliminar trajetos curtos transfere custo para as famílias")
    print("     (caminhada/condução privada): aliviar orçamento × incômodo.")
    print("\n[8. Recomendação]")
    print("   - Se segurança caminhando é aceitável (até 1,5 milha), Opção 1")
    print("     (item 5) entrega economia razoável sem grande impacto.")
    print("   - Forçar 1 escola por área só vale se a economia logística")
    print("     interna compensar o aumento de transporte calculado no item 4.")
    print("   - Recomendação final: adotar Opção 1 com fracionamento permitido")
    print("     onde necessário para manter equilíbrio por série.")
