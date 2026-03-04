from __future__ import annotations

import os
import pandas as pd
from ortools.linear_solver import pywraplp

from data.parametros import obtener_parametros


def resolver_milp(s: int, d: int, save_results: bool = True) -> dict:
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

    base_price = par["base_price"]
    alpha = par["alpha"]
    lots = par["lots"]

    # ------------------------------------------------------------
    # 1) Crear solver MILP (SCIP)
    # ------------------------------------------------------------
    solver = pywraplp.Solver.CreateSolver("SCIP")
    if not solver:
        raise RuntimeError("No se pudo crear el solver SCIP. Revisa instalación de ortools.")

    INF = solver.infinity()

    # ------------------------------------------------------------
    # 2) Variables
    # ------------------------------------------------------------
    # x producción (continua, pero amarrada a lote*k)
    x = {(p, t): solver.NumVar(0, INF, f"x_{p}_{t}") for p in products for t in periods}
    # inventario productos
    I = {(p, t): solver.NumVar(0, INF, f"I_{p}_{t}") for p in products for t in periods}
    # compras MP
    b = {(m, t): solver.NumVar(0, INF, f"b_{m}_{t}") for m in materials for t in periods}
    # inventario MP
    R = {(m, t): solver.NumVar(0, INF, f"R_{m}_{t}") for m in materials for t in periods}

    # Variables enteras de lotes k_{p,t}
    k = {(p, t): solver.IntVar(0, INF, f"k_{p}_{t}") for p in products for t in periods}

    # Restricción de lotes: x_{p,t} = lot[p] * k_{p,t}
    for p in products:
        for t in periods:
            solver.Add(x[(p, t)] == lots[p] * k[(p, t)])

    # ------------------------------------------------------------
    # 3) Restricciones
    # ------------------------------------------------------------
    # 3.1 Capacidad
    for t in periods:
        solver.Add(sum(proc_time[p] * x[(p, t)] for p in products) <= capacity[t])

    # 3.2 Límite compra MP
    for t in periods:
        for m in materials:
            solver.Add(b[(m, t)] <= buy_max[m])

    # 3.3 Balance productos
    for p in products:
        for t in periods:
            if t == 1:
                solver.Add(I[(p, t)] == invP0[p] + x[(p, t)] - demand[t][p])
            else:
                solver.Add(I[(p, t)] == I[(p, t - 1)] + x[(p, t)] - demand[t][p])

        # Inventario final mínimo
        solver.Add(I[(p, 4)] >= 5)

    # 3.4 Balance MP
    for m in materials:
        for t in periods:
            consumo = sum(req[p][m] * x[(p, t)] for p in products)
            if t == 1:
                solver.Add(R[(m, t)] == invM0[m] + b[(m, t)] - consumo)
            else:
                solver.Add(R[(m, t)] == R[(m, t - 1)] + b[(m, t)] - consumo)

    # ------------------------------------------------------------
    # 4) Función objetivo: max utilidad = ingresos - costos
    # Ingresos: sum_{p,t} precio_{p,t} * demanda_{p,t}
    # donde precio_{p,t} = base_price[p]*(1+alpha)^(t-1)
    # ------------------------------------------------------------
    revenue = 0
    for t in periods:
        for p in products:
            price_pt = base_price[p] * ((1 + alpha) ** (t - 1))
            revenue += price_pt * demand[t][p]

    total_cost = (
        sum(costM[m] * b[(m, t)] for m in materials for t in periods)
        + sum(holdP[p] * I[(p, t)] for p in products for t in periods)
        + sum(holdM[m] * R[(m, t)] for m in materials for t in periods)
    )

    solver.Maximize(revenue - total_cost)

    # ------------------------------------------------------------
    # 5) Resolver
    # ------------------------------------------------------------
    status = solver.Solve()
    if status != pywraplp.Solver.OPTIMAL:
        raise RuntimeError("No se encontró solución óptima MILP (puede ser infactible).")

    # ------------------------------------------------------------
    # 6) Exportar resultados a DataFrames
    # ------------------------------------------------------------
    prod = pd.DataFrame(index=periods, columns=products, data=0.0)
    invP = pd.DataFrame(index=periods, columns=products, data=0.0)
    buy_df = pd.DataFrame(index=periods, columns=materials, data=0.0)
    invM_df = pd.DataFrame(index=periods, columns=materials, data=0.0)

    for t in periods:
        for p in products:
            prod.loc[t, p] = x[(p, t)].solution_value()
            invP.loc[t, p] = I[(p, t)].solution_value()
        for m in materials:
            buy_df.loc[t, m] = b[(m, t)].solution_value()
            invM_df.loc[t, m] = R[(m, t)].solution_value()

    profit = solver.Objective().Value()

    # ------------------------------------------------------------
    # 7) Verificación rápida (restricciones)
    # ------------------------------------------------------------
    tol = 1e-6
    cap_used = {t: float(sum(proc_time[p] * prod.loc[t, p] for p in products)) for t in periods}

    checks = {
        "capacity_ok": all(cap_used[t] <= capacity[t] + tol for t in periods),
        "buy_limits_ok": all(buy_df.loc[t, m] <= buy_max[m] + tol for t in periods for m in materials),
        "final_inventory_ok": all(invP.loc[4, p] + tol >= 5 for p in products),
        "nonnegativity_ok": (
            (prod.values >= -tol).all()
            and (invP.values >= -tol).all()
            and (buy_df.values >= -tol).all()
            and (invM_df.values >= -tol).all()
        ),
        "lots_ok": all(abs(prod.loc[t, p] / lots[p] - round(prod.loc[t, p] / lots[p])) <= 1e-6
                       for t in periods for p in products),
    }

    # Guardar CSV
    if save_results:
        os.makedirs("results", exist_ok=True)
        prod.to_csv("results/milp_produccion.csv")
        invP.to_csv("results/milp_inventario_productos.csv")
        buy_df.to_csv("results/milp_compras_mp.csv")
        invM_df.to_csv("results/milp_inventario_mp.csv")

    return {
        "prod": prod,
        "invP": invP,
        "buy": buy_df,
        "invM": invM_df,
        "capacity": capacity,
        "capacity_used": cap_used,
        "profit": profit,
        "checks": checks,
    }