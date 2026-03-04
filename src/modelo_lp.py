from __future__ import annotations

import os
import numpy as np
import pandas as pd
from scipy.optimize import linprog

from data.parametros import obtener_parametros


def resolver_lp(s: int, d: int, save_results: bool = True) -> dict:
    """
    Resuelve el LP (relajación) del problema.

    Retorna un diccionario con:
    - dataframes de producción/inventarios/compras
    - utilidad, costos, ingresos
    - precios sombra (capacidad)
    - verificación de restricciones
    """

    par = obtener_parametros(s, d)

    products = par["products"]
    materials = par["materials"]
    periods = par["periods"]

    demand = par["demand"]
    capacity = par["capacity"]
    proc_time = par["proc_time"]

    req = par["req"]
    buy_max = par["buy_max"]

    invP0 = par["invP0"]
    invM0 = par["invM0"]

    costM = par["costM"]
    holdP = par["holdP"]
    holdM = par["holdM"]

    price = par["price"]

    # ------------------------------------------------------------
    # 1) Indexación de variables (vector x para linprog)
    #
    # Orden:
    #   x_{p,t}  producción
    #   I_{p,t}  inventario productos
    #   b_{m,t}  compras MP
    #   R_{m,t}  inventario MP
    # ------------------------------------------------------------
    idx = {}
    names = []
    k = 0

    for t in periods:
        for p in products:
            idx[("x", p, t)] = k
            names.append(f"x_{p}_{t}")
            k += 1

    for t in periods:
        for p in products:
            idx[("I", p, t)] = k
            names.append(f"I_{p}_{t}")
            k += 1

    for t in periods:
        for m in materials:
            idx[("b", m, t)] = k
            names.append(f"b_{m}_{t}")
            k += 1

    for t in periods:
        for m in materials:
            idx[("R", m, t)] = k
            names.append(f"R_{m}_{t}")
            k += 1

    n_vars = k

    def v(key):
        """Atajo para recuperar posición del vector."""
        return idx[key]

    # ------------------------------------------------------------
    # 2) Función objetivo
    #
    # En el enunciado se maximiza utilidad:
    #   utilidad = ingresos - costos
    #
    # Pero si la demanda es obligatoria, los ingresos son constantes:
    #   ingresos = sum(precio_{p,t} * demanda_{p,t})
    #
    # Entonces maximizar utilidad equivale a minimizar costos:
    #   minimizar compras + holding productos + holding MP
    # ------------------------------------------------------------
    c = np.zeros(n_vars)

    # Costos de compras MP y holding MP
    for t in periods:
        for m in materials:
            c[v(("b", m, t))] = costM[m]
            c[v(("R", m, t))] = holdM[m]

    # Holding inventario productos
    for t in periods:
        for p in products:
            c[v(("I", p, t))] = holdP[p]

    # ------------------------------------------------------------
    # 3) Restricciones
    #    - Igualdades: balances inventario (productos y MP)
    #    - Inecuaciones: capacidad, límite de compra, inventario final mínimo
    # ------------------------------------------------------------
    A_eq, b_eq = [], []
    A_ub, b_ub = [], []

    # 3.1 Balance inventario productos:
    # I_{p,t} = I_{p,t-1} + x_{p,t} - D_{p,t}
    for p in products:
        for t in periods:
            row = np.zeros(n_vars)

            row[v(("I", p, t))] = 1
            row[v(("x", p, t))] = -1

            if t == 1:
                # I_{p,1} = I0 + x_{p,1} - D_{p,1}
                b = invP0[p] - demand[t][p]
            else:
                row[v(("I", p, t - 1))] = -1
                b = -demand[t][p]

            A_eq.append(row)
            b_eq.append(b)

    # 3.2 Balance inventario MP:
    # R_{m,t} = R_{m,t-1} + b_{m,t} - sum_p a_{p,m} x_{p,t}
    for m in materials:
        for t in periods:
            row = np.zeros(n_vars)

            row[v(("R", m, t))] = 1
            row[v(("b", m, t))] = -1

            # Consumo MP: sum_p req[p][m] * x_{p,t}
            for p in products:
                row[v(("x", p, t))] = req[p][m]

            if t == 1:
                b = invM0[m]
            else:
                row[v(("R", m, t - 1))] = -1
                b = 0

            A_eq.append(row)
            b_eq.append(b)

    # 3.3 Capacidad por periodo:
    # 3x1t + 4x2t + 2x3t <= C_t
    for t in periods:
        row = np.zeros(n_vars)
        for p in products:
            row[v(("x", p, t))] = proc_time[p]
        A_ub.append(row)
        b_ub.append(capacity[t])

    # 3.4 Límite de compra MP:
    # b_{m,t} <= buy_max[m]
    for t in periods:
        for m in materials:
            row = np.zeros(n_vars)
            row[v(("b", m, t))] = 1
            A_ub.append(row)
            b_ub.append(buy_max[m])

    # 3.5 Inventario final mínimo: I_{p,4} >= 5  => -I_{p,4} <= -5
    for p in products:
        row = np.zeros(n_vars)
        row[v(("I", p, 4))] = -1
        A_ub.append(row)
        b_ub.append(-5)

    bounds = [(0, None)] * n_vars  # no negatividad

    # ------------------------------------------------------------
    # 4) Resolver con HiGHS (Simplex / Interior Point)
    # ------------------------------------------------------------
    res = linprog(
        c,
        A_ub=np.array(A_ub),
        b_ub=np.array(b_ub),
        A_eq=np.array(A_eq),
        b_eq=np.array(b_eq),
        bounds=bounds,
        method="highs",
    )

    if res.status != 0:
        raise RuntimeError(f"No se encontró óptimo. Status={res.status}. Msg={res.message}")

    xsol = res.x

    # ------------------------------------------------------------
    # 5) Convertir solución a tablas (DataFrames)
    # ------------------------------------------------------------
    prod = pd.DataFrame(
        index=periods,
        columns=products,
        data=[[xsol[v(("x", p, t))] for p in products] for t in periods],
    )

    invP = pd.DataFrame(
        index=periods,
        columns=products,
        data=[[xsol[v(("I", p, t))] for p in products] for t in periods],
    )

    buy = pd.DataFrame(
        index=periods,
        columns=materials,
        data=[[xsol[v(("b", m, t))] for m in materials] for t in periods],
    )

    invM = pd.DataFrame(
        index=periods,
        columns=materials,
        data=[[xsol[v(("R", m, t))] for m in materials] for t in periods],
    )

    # ------------------------------------------------------------
    # 6) Calcular ingresos / costos / utilidad (según enunciado)
    # ------------------------------------------------------------
    revenue = sum(price[(p, t)] * demand[t][p] for t in periods for p in products)
    total_cost = res.fun
    profit = revenue - total_cost

    # ------------------------------------------------------------
    # 7) Precios sombra (duales) - útil para sensibilidad
    #
    # res.ineqlin.marginals corresponde a las restricciones A_ub x <= b_ub
    # En minimización, el "beneficio de aumentar RHS" suele ser: -marginal
    #
    # Orden A_ub:
    #   (i)  capacidad t=1..4
    #   (ii) límite compra (t=1..4, m=2) => 8 restricciones
    #   (iii) inventario final mínimo (p=3) => 3 restricciones
    # ------------------------------------------------------------
    ineq_marg = res.ineqlin.marginals
    shadow_capacity = {t: -ineq_marg[i] for i, t in enumerate(periods)}

    # ------------------------------------------------------------
    # 8) Verificación de restricciones originales (LP)
    # ------------------------------------------------------------
    tol = 1e-6
    checks = {}

    # Capacidad
    cap_used = {t: float(sum(proc_time[p] * prod.loc[t, p] for p in products)) for t in periods}
    checks["capacity_ok"] = all(cap_used[t] <= capacity[t] + tol for t in periods)

    # Límites de compra
    checks["buy_limits_ok"] = all(buy.loc[t, m] <= buy_max[m] + tol for t in periods for m in materials)

    # Inventario final mínimo
    checks["final_inventory_ok"] = all(invP.loc[4, p] + tol >= 5 for p in products)

    # No negatividad (numérica)
    checks["nonnegativity_ok"] = (
        (prod.values >= -tol).all()
        and (invP.values >= -tol).all()
        and (buy.values >= -tol).all()
        and (invM.values >= -tol).all()
    )

    # Nota sobre lotes
    checks["lots_ok"] = False  # LP no garantiza lotes (enteros)

    # ------------------------------------------------------------
    # 9) Guardar resultados a CSV (opcional)
    # ------------------------------------------------------------
    if save_results:
        os.makedirs("results", exist_ok=True)
        prod.to_csv("results/lp_produccion.csv")
        invP.to_csv("results/lp_inventario_productos.csv")
        buy.to_csv("results/lp_compras_mp.csv")
        invM.to_csv("results/lp_inventario_mp.csv")

    # Retorno final
    return {
        "prod": prod,
        "invP": invP,
        "buy": buy,
        "invM": invM,
        "capacity": capacity,
        "capacity_used": cap_used,
        "revenue": revenue,
        "total_cost": total_cost,
        "profit": profit,
        "shadow_capacity": shadow_capacity,
        "checks": checks,
        "raw": res,
    }