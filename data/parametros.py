from __future__ import annotations


def obtener_parametros(s: int, d: int) -> dict:
    """
    Devuelve un diccionario con todos los parámetros del problema.

    s: número de integrantes del equipo (aquí usaremos s=2)
    d: suma de los dos últimos dígitos de tu cédula (76 -> d=13)
    """

    # Conjuntos
    products = ["P1", "P2", "P3"]
    materials = ["M1", "M2"]
    periods = [1, 2, 3, 4]

    # Crecimiento de precio por periodo: alpha = 0.01 + 0.005*s
    alpha = 0.01 + 0.005 * s

    # Precios base (t=1)
    base_price = {"P1": 600_000, "P2": 550_000, "P3": 700_000}

    # Precios por periodo
    # precio_{p,t} = precioBase_p * (1+alpha)^(t-1)
    price = {
        (p, t): base_price[p] * ((1 + alpha) ** (t - 1))
        for p in products
        for t in periods
    }

    # Demanda por periodo (obligatoria)
    demand = {
        1: {"P1": 20, "P2": 15, "P3": 18},
        2: {"P1": 18, "P2": 20, "P3": 15},
        3: {"P1": 25, "P2": 18, "P3": 20},
        4: {"P1": 22, "P2": 16, "P3": 17},
    }

    # Capacidad por periodo (horas):
    # C_t = 180 + (-1)^(t-1) * d/100
    capacity = {t: 180 + ((-1) ** (t - 1)) * d / 100 for t in periods}

    # Tiempo de producción por unidad (horas/unidad)
    proc_time = {"P1": 3, "P2": 4, "P3": 2}

    # Requerimientos de materia prima por unidad producida
    # a_{p,m}
    req = {
        "P1": {"M1": 2, "M2": 1},
        "P2": {"M1": 1, "M2": 3},
        "P3": {"M1": 2, "M2": 2},
    }

    # Límite de compra por periodo:
    # M1 <= 150 - 3s
    # M2 <= 120 + 2s
    buy_max = {"M1": 150 - 3 * s, "M2": 120 + 2 * s}

    # Inventarios iniciales
    invP0 = {"P1": 5, "P2": 6, "P3": 4}
    invM0 = {"M1": 10, "M2": 8}

    # Costos compra MP
    costM = {"M1": 50_000, "M2": 70_000}

    # Costo holding (almacenamiento) por periodo:
    # Productos: s% del precio base
    # Materias primas: s% del costo base
    holdP = {p: (s / 100) * base_price[p] for p in products}
    holdM = {m: (s / 100) * costM[m] for m in materials}

    # Lotes (para MILP): P1 en 5, P2 en 1, P3 en 7
    lots = {"P1": 5, "P2": 1, "P3": 7}

    return {
        "s": s,
        "d": d,
        "products": products,
        "materials": materials,
        "periods": periods,
        "alpha": alpha,
        "base_price": base_price,
        "price": price,
        "demand": demand,
        "capacity": capacity,
        "proc_time": proc_time,
        "req": req,
        "buy_max": buy_max,
        "invP0": invP0,
        "invM0": invM0,
        "costM": costM,
        "holdP": holdP,
        "holdM": holdM,
        "lots": lots,
    }