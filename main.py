from __future__ import annotations

from src.modelo_lp import resolver_lp
from src.modelo_milp import resolver_milp
from src.utils import verificar_solucion_lp_o_milp


def print_checks(title: str, checks: dict) -> None:
    """Imprime el resumen booleano de verificación que retorna cada modelo."""
    print(f"\n--- Verificación restricciones: {title} ---")
    for k, v in checks.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    # =========================
    # Parámetros del caso
    # =========================
    # s = número de integrantes (aquí trabajamos con s=2)
    # d = suma de los dos últimos dígitos de la cédula (76 -> d=13)
    s = 2
    d = 13

    print("=======================================")
    print("   TALLER 1 - PROGRAMACIÓN LINEAL")
    print(f"   Parámetros: s={s}, d={d}")
    print("=======================================")

    # =========================
    # 1) MODELO LP (relajación)
    # =========================
    # - Resuelve la versión lineal continua (sin lotes enteros garantizados)
    # - Útil para: simplex computacional + precios sombra (sensibilidad)
    print("\n===== MODELO LP (relajación) =====")
    out_lp = resolver_lp(s=s, d=d, save_results=True)

    print("\nProducción (LP):")
    print(out_lp["prod"])

    print("\nInventario productos (LP):")
    print(out_lp["invP"])

    print("\nCompras MP (LP):")
    print(out_lp["buy"])

    print("\nInventario MP (LP):")
    print(out_lp["invM"])

    print("\nCapacidad usada vs disponible (LP):")
    for t in [1, 2, 3, 4]:
        print(
            f"t={t} usada={out_lp['capacity_used'][t]:.2f}  "
            f"disponible={out_lp['capacity'][t]:.2f}"
        )

    print("\nResultados financieros (LP):")
    print(f"Ingreso total: {out_lp['revenue']:,.2f}")
    print(f"Costos totales: {out_lp['total_cost']:,.2f}")
    print(f"Utilidad: {out_lp['profit']:,.2f}")

    print("\nPrecios sombra capacidad (LP):")
    for t, sp in out_lp["shadow_capacity"].items():
        print(f"t={t}: {sp:,.2f} $/hora")

    # Chequeos rápidos (True/False)
    print_checks("LP", out_lp["checks"])

    # Chequeo detallado (holguras + lotes)
    verificar_solucion_lp_o_milp(out_lp, s=s, d=d, nombre="LP (relajación)")

    # =========================
    # 2) MODELO MILP (con lotes)
    # =========================
    # - Resuelve la versión entera para cumplir lotes:
    #   P1 múltiplos de 5, P2 múltiplos de 1, P3 múltiplos de 7
    # - Útil para: la solución "real" del sistema productivo
    print("\n===== MODELO MILP (con lotes) =====")
    out_milp = resolver_milp(s=s, d=d, save_results=True)

    print("\nProducción (MILP):")
    print(out_milp["prod"])

    print("\nInventario productos (MILP):")
    print(out_milp["invP"])

    print("\nCompras MP (MILP):")
    print(out_milp["buy"])

    print("\nInventario MP (MILP):")
    print(out_milp["invM"])

    print("\nCapacidad usada vs disponible (MILP):")
    for t in [1, 2, 3, 4]:
        print(
            f"t={t} usada={out_milp['capacity_used'][t]:.2f}  "
            f"disponible={out_milp['capacity'][t]:.2f}"
        )

    print("\nUtilidad (MILP):")
    print(f"Utilidad: {out_milp['profit']:,.2f}")

    # Chequeos rápidos (True/False)
    print_checks("MILP", out_milp["checks"])

    # Chequeo detallado (holguras + lotes)
    verificar_solucion_lp_o_milp(out_milp, s=s, d=d, nombre="MILP (con lotes)")

    print("\n CSV guardados en carpeta: results/")