"""Caso 3 - Redução de custos da cafeteria.

Problema da dieta: minimizar custo de uma caçarola atendendo restrições
nutricionais, de razão de sabor e de massa total.

Tudo padronizado em LIBRAS. Conversões:
  1 lb = 453,592 g = 16 oz
  Batata: por 100g -> 1.5g prot, 0.3mg Fe, 12mg vit C
  Vagem:  por 10oz (283.495g) -> 5.67g prot, 3.402mg Fe, 28.35mg vit C
  Feijão-lima: por 10oz -> 22.68g prot, 6.804mg Fe, 0 vit C
"""

from dataclasses import dataclass

from ortools.linear_solver import pywraplp

G_POR_LB = 453.592
OZ_POR_LB = 16.0

# Por libra
NUTR_BATATA = {
    "prot": 1.5 * (G_POR_LB / 100),
    "fe":   0.3 * (G_POR_LB / 100),
    "vc":   12  * (G_POR_LB / 100),
}
NUTR_VAGEM = {
    "prot": 5.67   * (OZ_POR_LB / 10),
    "fe":   3.402  * (OZ_POR_LB / 10),
    "vc":   28.35  * (OZ_POR_LB / 10),
}
NUTR_FEIJAO = {
    "prot": 22.68  * (OZ_POR_LB / 10),
    "fe":   6.804  * (OZ_POR_LB / 10),
    "vc":   0.0,
}

MASSA_MIN_LB = 10_000 / G_POR_LB  # 10 kg


@dataclass
class Cenario:
    nome: str
    custo_b: float = 0.40
    custo_v: float = 1.00
    nutr_v: dict = None
    prot_min: float = 180.0
    fe_min: float = 80.0
    vc_min: float = 1050.0
    razao_a: int = 5  # a*xB >= b*xV  (xB:xV >= b:a)
    razao_b: int = 6

    def __post_init__(self):
        if self.nutr_v is None:
            self.nutr_v = NUTR_VAGEM


def resolver(cen: Cenario) -> dict:
    solver = pywraplp.Solver.CreateSolver("GLOP")
    xB = solver.NumVar(0, solver.infinity(), "batata_lb")
    xV = solver.NumVar(0, solver.infinity(), "vagem_lb")

    solver.Add(NUTR_BATATA["prot"] * xB + cen.nutr_v["prot"] * xV >= cen.prot_min)
    solver.Add(NUTR_BATATA["fe"]   * xB + cen.nutr_v["fe"]   * xV >= cen.fe_min)
    solver.Add(NUTR_BATATA["vc"]   * xB + cen.nutr_v["vc"]   * xV >= cen.vc_min)
    solver.Add(cen.razao_a * xB >= cen.razao_b * xV)  # xB/xV >= razao_b/razao_a
    solver.Add(xB + xV >= MASSA_MIN_LB)

    solver.Minimize(cen.custo_b * xB + cen.custo_v * xV)
    status = solver.Solve()

    print(f"\n[{cen.nome}]")
    if status != pywraplp.Solver.OPTIMAL:
        print(f"  Sem solução ótima (status={status}) — provavelmente inviável.")
        return {"viavel": False}

    b, v = xB.solution_value(), xV.solution_value()
    custo = solver.Objective().Value()
    massa_kg = (b + v) * G_POR_LB / 1000

    print(f"  Batata = {b:.3f} lb   Vagem/2º ingrediente = {v:.3f} lb")
    print(f"  Massa total = {massa_kg:.3f} kg   Custo = ${custo:.4f}")
    print(f"  Proteína = {NUTR_BATATA['prot']*b + cen.nutr_v['prot']*v:.2f} g  "
          f"Ferro = {NUTR_BATATA['fe']*b + cen.nutr_v['fe']*v:.2f} mg  "
          f"Vit C = {NUTR_BATATA['vc']*b + cen.nutr_v['vc']*v:.2f} mg")
    return {"viavel": True, "B": b, "V": v, "custo": custo}


def executar() -> None:
    print("\n== DADOS BASE ==")
    print(f"  Custos: batata $0,40/lb, vagem $1,00/lb")
    print(f"  Mínimos por preparo: 180g prot, 80mg Fe, 1050mg vit C")
    print(f"  Razão de sabor mínima batata:vagem = 6:5")
    print(f"  Massa mínima = 10 kg ({MASSA_MIN_LB:.3f} lb)")

    # 1
    base = resolver(Cenario("1. Plano base"))

    # 2. Razão muda para 1:2 (batata:vagem) -> xB/xV >= 1/2 -> 2*xB >= xV
    resolver(Cenario("2. Razão batata:vagem = 1:2", razao_a=2, razao_b=1))

    # 3. Ferro >= 65
    resolver(Cenario("3. Ferro mínimo = 65 mg", fe_min=65))

    # 4. Ferro 65 + vagem $0,50
    resolver(Cenario("4. Ferro=65 + Vagem=$0,50/lb", fe_min=65, custo_v=0.50))

    # 5. Vagem -> feijão-lima
    print("\n  (Substituindo vagem por feijão-lima: $0,60/lb, 0 vit C)")
    cen5 = Cenario("5. Feijão-lima (mantém ferro=65)",
                   custo_v=0.60, nutr_v=NUTR_FEIJAO, fe_min=65)
    r5 = resolver(cen5)

    # 6. Avaliar razão de sabor do item 5
    print("\n[6. Razão batata:feijão-lima do item 5 atende sabor?]")
    if r5["viavel"]:
        ratio = r5["B"] / r5["V"] if r5["V"] > 0 else float("inf")
        atende = ratio >= 6/5
        print(f"   Razão obtida = {ratio:.3f}   (mínimo recomendado 6:5 = 1,200)")
        print(f"   {'ATENDE' if atende else 'NÃO atende'} — "
              f"{'plano viável na prática' if atende else 'precisaria revisar receita'}")
    else:
        print("   Item 5 inviável — não há razão a avaliar.")

    # 7. Novos requisitos: Fe >= 120, vit C >= 500, batata + feijão-lima
    resolver(Cenario("7. Batata + Feijão-lima, Fe>=120, vit C>=500",
                     custo_v=0.60, nutr_v=NUTR_FEIJAO, fe_min=120, vc_min=500))
