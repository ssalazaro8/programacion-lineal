import math

def verificar_solucion_lp_o_milp(out: dict, s: int, d: int, nombre: str = "SOLUCION"):
    """
    Verifica restricciones y muestra holguras.
    out: diccionario que retorna resolver_lp o resolver_milp
    """
    prod = out["prod"]
    invP = out["invP"]
    buy = out["buy"]
    invM = out["invM"]
    capacity = out["capacity"]
    capacity_used = out["capacity_used"]

    products = list(prod.columns)
    materials = list(buy.columns)
    periods = list(prod.index)

    # Parámetros del enunciado
    proc_time = {"P1": 3, "P2": 4, "P3": 2}
    buy_max = {"M1": 150 - 3*s, "M2": 120 + 2*s}
    lots = {"P1": 5, "P2": 1, "P3": 7}

    print(f"\n================= VERIFICACION: {nombre} =================")

    # 1) Capacidad
    print("\n[Capacidad]")
    for t in periods:
        slack = capacity[t] - capacity_used[t]
        ok = slack >= -1e-6
        print(f"t={t}: usada={capacity_used[t]:.4f}, disp={capacity[t]:.4f}, holgura={slack:.4f} -> {ok}")

    # 2) Limites de compra
    print("\n[Límites de compra]")
    for t in periods:
        for m in materials:
            slack = buy_max[m] - buy.loc[t, m]
            ok = slack >= -1e-6
            print(f"t={t}, {m}: compra={buy.loc[t,m]:.4f}, max={buy_max[m]:.4f}, holgura={slack:.4f} -> {ok}")

    # 3) Inventario final mínimo
    print("\n[Inventario final mínimo (t=4)]")
    for p in products:
        ok = invP.loc[4, p] >= 5 - 1e-6
        print(f"{p}: I_4={invP.loc[4,p]:.4f} >= 5 -> {ok}")

    # 4) No negatividad
    print("\n[No negatividad]")
    ok_nonneg = (prod.values >= -1e-6).all() and (invP.values >= -1e-6).all() and \
                (buy.values >= -1e-6).all() and (invM.values >= -1e-6).all()
    print("No negatividad ->", ok_nonneg)

    # 5) Lotes (si aplica)
    print("\n[Lotes (solo debe dar TRUE en MILP)]")
    lots_ok = True
    for t in periods:
        for p in products:
            lot = lots[p]
            val = prod.loc[t, p]
            # chequeo múltiplo con tolerancia
            k = val / lot
            if abs(k - round(k)) > 1e-6:
                lots_ok = False
    print("Cumple lotes ->", lots_ok)

    print("\n==========================================================\n")