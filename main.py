"""
Projeto de Modelagem com OR-Tools - Menu principal.
1
Uso: python main.py
"""

import io
import sys

# Força UTF-8 no stdout (Windows usa cp1252 por padrão e quebra caracteres
# como Δ, →, etc).
if hasattr(sys.stdout, "buffer"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from casos import (
    caso1_transporte,
    caso2_automotiva,
    caso3_cafeteria,
    caso4_callcenter,
    caso5_trendlines,
    caso6_banco,
    caso7_escolas,
    caso8_fazenda,
)

CASOS = {
    "1": ("Transporte de cadeiras infantis (Childfair)", caso1_transporte.executar),
    "2": ("Planejamento de produção automotiva", caso2_automotiva.executar),
    "3": ("Redução de custos da cafeteria", caso3_cafeteria.executar),
    "4": ("Escala de operadores em central de atendimento", caso4_callcenter.executar),
    "5": ("Produção de moda feminina (TrendLines)", caso5_trendlines.executar),
    "6": ("Pesquisa de mercado para banco digital", caso6_banco.executar),
    "7": ("Alocação de estudantes em escolas", caso7_escolas.executar),
    "8": ("Gestão agrícola sob incerteza", caso8_fazenda.executar),
}


def imprimir_menu() -> None:
    print()
    print("=" * 70)
    print("PROJETO DE MODELAGEM COM OR-TOOLS")
    print("=" * 70)
    for chave, (nome, _) in CASOS.items():
        print(f"  {chave}. {nome}")
    print("  0. Sair")
    print("=" * 70)


def main() -> None:
    while True:
        imprimir_menu()
        try:
            escolha = input("Escolha um caso: ").strip()
        except EOFError:
            print("\nEncerrando (EOF).")
            sys.exit(0)
        if escolha == "0":
            print("Encerrando.")
            sys.exit(0)
        if escolha not in CASOS:
            print(f"[!] Opção inválida: {escolha!r}")
            continue
        nome, executar = CASOS[escolha]
        print()
        print("#" * 70)
        print(f"# CASO {escolha}: {nome}")
        print("#" * 70)
        try:
            executar()
        except Exception as exc:
            print(f"[ERRO] Falha ao executar o caso {escolha}: {exc}")
            raise
        try:
            input("\n[Enter para voltar ao menu]")
        except EOFError:
            sys.exit(0)


if __name__ == "__main__":
    main()
