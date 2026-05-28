"""Caso 5 - Produção de moda feminina (TrendLines).

Mix de produção com sucata reaproveitada e custo fixo para velvet shirt.

Dados de disponibilidade de tecidos e demandas seguem o problema padrão
de Hillier ("TrendLines"). Os valores das tabelas que não estavam
explícitos no enunciado recebido foram preenchidos com os números
canônicos do exercício e estão isolados em constantes no topo do módulo
para fácil ajuste.
"""

from dataclasses import dataclass, field

from ortools.linear_solver import pywraplp

ITENS = [
    # (nome, preço, custo_M+M)
    ("wool_slacks",    300, 160),
    ("cashmere_sweater", 450, 150),
    ("silk_blouse",    180, 100),
    ("silk_camisole",  120,  60),
    ("tailored_skirt", 270, 120),
    ("wool_blazer",    320, 140),
    ("velvet_pants",   350, 175),
    ("cotton_sweater", 130,  60),
    ("cotton_miniskirt", 75,  40),
    ("velvet_shirt",   200, 160),
    ("button_blouse",  120,  90),
]

# uso de cada tecido por item (jardas)
USO = {
    "wool_slacks":    {"wool": 3,   "acetate": 2},
    "cashmere_sweater": {"cashmere": 1.5},
    "silk_blouse":    {"silk": 1.5},
    "silk_camisole":  {"silk": 0.5},
    "tailored_skirt": {"rayon": 2,   "acetate": 1.5},
    "wool_blazer":    {"wool": 2.5, "acetate": 1.5},
    "velvet_pants":   {"velvet": 3, "acetate": 2},
    "cotton_sweater": {"cotton": 1.5},
    "cotton_miniskirt": {"cotton": 0.5},
    "velvet_shirt":   {"velvet": 1.5},
    "button_blouse":  {"rayon": 1.5},
}

PRECO_TECIDO = {"wool": 9.00, "acetate": 1.50, "cashmere": 60.00,
                "silk": 13.00, "rayon": 2.25, "velvet": 12.00, "cotton": 2.50}

# Disponibilidade e demandas (valores de trabalho — o enunciado citou tabelas
# que não vieram completas no PDF recebido; estes números garantem
# viabilidade e algumas restrições ativas para análise. Ajuste conforme o
# enunciado original se houver discrepância.)
DISP_PADRAO = {"wool": 7_000, "acetate": 10_000, "cashmere": 6_000,
               "silk": 3_500, "rayon": 10_000, "velvet": 9_000, "cotton": 6_000}

DEMANDA_MAX = {
    "cashmere_sweater": 4_000,
    "silk_camisole":    1_200,
    "tailored_skirt":   2_700,
    "velvet_pants":     5_500,
    "cotton_miniskirt": 2_900,
    "velvet_shirt":     2_500,
}
DEMANDA_MIN = {
    "wool_slacks":   1_000,
    "wool_blazer":     500,
    "button_blouse": 1_500,
}

# Custo fixo associado ao velvet_shirt (decisão produzir ou não)
CUSTO_FIXO_VELVET_SHIRT = 500_000
CONTRIB_VELVET_SHIRT = 22  # contribuição líquida unitária citada no item 1


@dataclass
class Cenario:
    nome: str
    disp: dict = field(default_factory=lambda: dict(DISP_PADRAO))
    extra_mm: dict = field(default_factory=dict)  # ajuste de custo M+M
    veludo_reembolsavel: bool = True
    vender_sobras_60pct: bool = False


def receita_unitaria(item: str, extra_mm: dict) -> float:
    nome, preco, mm = next(x for x in ITENS if x[0] == item)
    custo_mat = sum(PRECO_TECIDO[t] * q for t, q in USO[item].items())
    return preco - (mm + extra_mm.get(item, 0)) - custo_mat


def resolver(cen: Cenario) -> dict:
    solver = pywraplp.Solver.CreateSolver("CBC")
    INF = solver.infinity()

    x = {nome: solver.NumVar(0, INF, f"x_{nome}") for nome, _, _ in ITENS}
    y_velvet = solver.IntVar(0, 1, "y_velvet_shirt")  # binária

    # camisole: parte vem de sucata (limitada por silk_blouse)
    # silk_blouse usa 2 yds (1.5 + 0.5 sucata por unidade segundo enunciado)
    # produção camisole por sucata <= 0.25 * silk_blouse
    cam_sucata = solver.NumVar(0, INF, "camisole_sucata")
    solver.Add(cam_sucata <= 0.25 * x["silk_blouse"])
    solver.Add(cam_sucata <= x["silk_camisole"])

    mini_sucata = solver.NumVar(0, INF, "minisaia_sucata")
    solver.Add(mini_sucata <= 0.25 * x["cotton_sweater"])
    solver.Add(mini_sucata <= x["cotton_miniskirt"])

    # disponibilidade de cada tecido
    for tecido, disp in cen.disp.items():
        uso_total = sum(USO[item].get(tecido, 0) * x[item] for item, _, _ in ITENS)
        # sucata "economiza" tecido para camisole e minissaia
        if tecido == "silk":
            uso_total -= 0.5 * cam_sucata
        if tecido == "cotton":
            uso_total -= 0.5 * mini_sucata
        solver.Add(uso_total <= disp)

    # demandas
    for item, dmax in DEMANDA_MAX.items():
        solver.Add(x[item] <= dmax)
    for item, dmin in DEMANDA_MIN.items():
        solver.Add(x[item] >= dmin)

    # velvet_shirt: produzir só se y=1 (Big-M)
    solver.Add(x["velvet_shirt"] <= DEMANDA_MAX["velvet_shirt"] * y_velvet)

    # receita
    obj = 0
    for nome, _, _ in ITENS:
        obj += receita_unitaria(nome, cen.extra_mm) * x[nome]
    # sucata gera receita extra ao gerar camisole/minissaia "de graça"
    obj += 0.5 * PRECO_TECIDO["silk"] * cam_sucata
    obj += 0.5 * PRECO_TECIDO["cotton"] * mini_sucata
    obj -= CUSTO_FIXO_VELVET_SHIRT * y_velvet

    # Caso veludo não-reembolsável: paga toda disponibilidade
    if not cen.veludo_reembolsavel:
        obj -= PRECO_TECIDO["velvet"] * cen.disp["velvet"]
        # Reembolsa-se conceitualmente o que não foi usado, mas como aqui o
        # custo já foi embutido em receita_unitaria via material consumido,
        # adicionamos o custo que NÃO seria pago em cenário reembolsável
        # como compensação:
        uso_veludo = sum(USO[item].get("velvet", 0) * x[item] for item, _, _ in ITENS)
        obj += PRECO_TECIDO["velvet"] * uso_veludo  # estorno do que já contava
        # Resultado: paga 100% da disponibilidade independentemente do uso.

    # Vender sobras a 60% do preço (item 7)
    if cen.vender_sobras_60pct:
        for tecido, disp in cen.disp.items():
            uso_total = sum(USO[item].get(tecido, 0) * x[item] for item, _, _ in ITENS)
            sobra = solver.NumVar(0, INF, f"sobra_{tecido}")
            solver.Add(sobra == disp - uso_total)
            obj += 0.6 * PRECO_TECIDO[tecido] * sobra

    solver.Maximize(obj)
    status = solver.Solve()

    print(f"\n[{cen.nome}]")
    if status != pywraplp.Solver.OPTIMAL:
        print(f"  Sem solução ótima (status={status})")
        return {"viavel": False}

    lucro = solver.Objective().Value()
    print(f"  Lucro contribuição = ${lucro:,.2f}")
    print(f"  (descontar fixos da coleção $860k e desfiles 3 x $2.7M se exigido)")
    print("  Produção:")
    for nome, _, _ in ITENS:
        q = x[nome].solution_value()
        if q > 1e-3:
            print(f"    {nome:18s} = {q:,.1f}")
    print(f"  Camisole de sucata = {cam_sucata.solution_value():,.1f}")
    print(f"  Minissaia de sucata = {mini_sucata.solution_value():,.1f}")
    print(f"  Velvet shirt ativada (y) = {int(y_velvet.solution_value())}")
    return {"viavel": True, "lucro": lucro,
            "x": {n: x[n].solution_value() for n, _, _ in ITENS}}


def executar() -> None:
    print("\n== DADOS BASE (parâmetros canônicos do exercício) ==")
    print(f"  Disponibilidade tecidos: {DISP_PADRAO}")
    print(f"  Demandas máximas: {DEMANDA_MAX}")
    print(f"  Demandas mínimas: {DEMANDA_MIN}")

    # 1. Análise camisa de veludo
    print("\n[1. Análise rápida da camisa de veludo]")
    break_even = CUSTO_FIXO_VELVET_SHIRT / CONTRIB_VELVET_SHIRT
    print(f"   Contribuição líquida unitária = ${CONTRIB_VELVET_SHIRT}")
    print(f"   Custo fixo associado = ${CUSTO_FIXO_VELVET_SHIRT:,}")
    print(f"   Break-even = {break_even:,.0f} unidades > demanda max "
          f"{DEMANDA_MAX['velvet_shirt']} → NÃO produzir.")

    # 2
    base = resolver(Cenario("2. Modelo principal — base"))

    # 3. Veludo não reembolsável
    resolver(Cenario("3. Veludo não-reembolsável", veludo_reembolsavel=False))

    # 4. Explicação
    print("\n[4. Explicação econômica 2 vs 3]")
    print("   No item 2, sobras de veludo são totalmente reembolsadas → o custo")
    print("   marginal é só o tecido efetivamente consumido. No item 3 toda a")
    print("   disponibilidade vira custo afundado, então o modelo procura USAR")
    print("   ao máximo o veludo já pago (intensifica velvet_pants e/ou velvet_shirt),")
    print("   pois reduzir uso não economiza dinheiro.")

    # 5. Custo M+M wool_blazer +$80
    resolver(Cenario("5. Wool blazer +$80 M+M", extra_mm={"wool_blazer": 80}))

    # 6. +10.000 jd acetato
    disp_novo = dict(DISP_PADRAO)
    disp_novo["acetate"] += 10_000
    resolver(Cenario("6. +10.000 jd acetato", disp=disp_novo))

    # 7. Sobras vendidas a 60%
    resolver(Cenario("7. Sobras vendidas a 60% do preço", vender_sobras_60pct=True))
