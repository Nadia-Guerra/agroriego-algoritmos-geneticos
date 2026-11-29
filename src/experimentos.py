"""Experimentos: semillas y comparaciones.

Se ejecutan desde la raíz del proyecto:

    python -m src.experimentos variaciones
    python -m src.experimentos confirmacion

Los resultados se guardan como CSV en ``resultados/``.
"""

import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

from src import datos
from src import genetico as gen
from src import simulador as sim

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "resultados"
SEMILLAS_AJUSTE = range(10)
SEMILLAS_CONFIRMACION = range(100, 120)  # nuevas: no se usaron para elegir

# Configuración de partida con la que se hicieron los experimentos (finca de 6 parcelas).
# La actual por defecto de ``genetico.Config`` es la variación "combinada".
BASE = gen.Config(poblacion=100, max_generaciones=200, prob_mutacion=1 / 18)
VARIACIONES = {
    "base": BASE,
    "poblacion_50": replace(BASE, poblacion=50),
    "poblacion_200": replace(BASE, poblacion=200),
    "poblacion_50_400_gen": replace(BASE, poblacion=50, max_generaciones=400, paciencia=80),
    "poblacion_200_100_gen": replace(BASE, poblacion=200, max_generaciones=100),
    "mutacion_1_36": replace(BASE, prob_mutacion=1 / 36),
    "mutacion_1_9": replace(BASE, prob_mutacion=1 / 9),
    "mutacion_1_6": replace(BASE, prob_mutacion=1 / 6),
    "torneo_2": replace(BASE, torneo=2),
    "torneo_5": replace(BASE, torneo=5),
    "cruce_0_7": replace(BASE, prob_cruce=0.7),
    "elites_5": replace(BASE, elites=5),
    "sigmas_mitad": replace(BASE, sigma_inicio=30, sigma_duracion=10, sigma_potencia=0.05),
    "sigmas_doble": replace(BASE, sigma_inicio=120, sigma_duracion=40, sigma_potencia=0.2),
    "parada_500_80": replace(BASE, max_generaciones=500, paciencia=80),
    # combinación de los dos candidatos con igual presupuesto que la base
    "combinada": replace(BASE, poblacion=200, max_generaciones=100, prob_mutacion=1 / 9),
}


def cargar_escenario(resta_humedad=0):
    """Finca y día de prueba; ``resta_humedad`` crea un día más seco."""
    finca = datos.cargar_finca(RAIZ / "escenarios" / "finca_prueba.json")
    dia = datos.cargar_dia(RAIZ / "escenarios" / "dia_normal.json", finca)
    if resta_humedad:
        secas = {i: max(0, h - resta_humedad) for i, h in dia.humedad_inicial.items()}
        dia = replace(dia, humedad_inicial=secas)
    return finca, dia


def horario_manual():
    """Referencia para la finca de prueba: lo necesario, de madrugada y en fila.

    Las duraciones son los minutos estimados para no quedar bajo el mínimo en el
    día normal; se riega primero lo que antes entra en déficit. Potencia máxima.
    """
    duraciones = [51, 53, 63, 92, 0, 84]
    inicios, minuto = [0] * 6, 0
    for i in (3, 5, 2, 0, 1):  # P4, P6, P3, P1, P2
        inicios[i] = minuto
        minuto += duraciones[i]
    return inicios, duraciones, [1.0] * 6


def busqueda_aleatoria(finca, dia, evaluaciones, semilla, pesos=sim.PESOS_POR_DEFECTO):
    """El mejor de ``evaluaciones`` horarios generados al azar."""
    rng = np.random.default_rng(semilla)
    mejor = None
    for _ in range(evaluaciones):
        individuo = gen.individuo_aleatorio(len(finca.parcelas), rng)
        resultado = sim.evaluar(finca, dia, individuo.inicios, individuo.duraciones,
                                individuo.potencias, pesos)
        if mejor is None or resultado.aptitud < mejor.aptitud:
            mejor = gen.Solucion(individuo, resultado)
    return mejor


def _fila(metodo, escenario, semilla, solucion, segundos, evaluaciones,
          generaciones="", motivo="", distintos=""):
    r = solucion.resultado
    return {
        "metodo": metodo, "escenario": escenario, "semilla": semilla,
        "aptitud": r.aptitud, "estres": r.estres, "evaporacion": r.evaporacion,
        "estabilidad": r.estabilidad,
        "minutos_valvula": int(solucion.individuo.duraciones.sum()),
        "evaluaciones": evaluaciones, "generaciones": generaciones, "motivo": motivo,
        "top_distintos": distintos, "segundos": round(segundos, 2),
    }


def correr(tarea):
    """Una ejecución: (método, configuración, escenario, resta_humedad, semilla)."""
    metodo, config, escenario, resta, semilla = tarea
    finca, dia = cargar_escenario(resta)
    inicio = time.perf_counter()
    r = gen.optimizar(finca, dia, config, semilla=semilla)
    filas = [_fila(metodo, escenario, semilla, r.top[0], time.perf_counter() - inicio,
                   r.evaluaciones, r.generaciones, r.motivo, len(r.top))]
    if metodo == "base":  # búsqueda aleatoria con las mismas evaluaciones
        inicio = time.perf_counter()
        azar = busqueda_aleatoria(finca, dia, r.evaluaciones, semilla)
        filas.append(_fila("aleatoria", escenario, semilla, azar,
                           time.perf_counter() - inicio, r.evaluaciones))
    return filas


def referencias(escenario, resta):
    finca, dia = cargar_escenario(resta)
    filas = []
    for nombre, horario in (("manual", horario_manual()),
                            ("no_regar", ([0] * 6, [0] * 6, [1.0] * 6))):
        individuo = gen.Individuo(*(np.array(v) for v in horario))
        solucion = gen.Solucion(individuo, sim.evaluar(finca, dia, *horario))
        filas.append(_fila(nombre, escenario, "", solucion, 0, 1))
    return filas


def ejecutar(tareas, escenarios, archivo, procesos):
    SALIDA.mkdir(exist_ok=True)
    filas = [f for nombre, resta in escenarios for f in referencias(nombre, resta)]
    with ProcessPoolExecutor(max_workers=procesos) as grupo:
        for i, nuevas in enumerate(grupo.map(correr, tareas), 1):
            filas.extend(nuevas)
            if i % 10 == 0 or i == len(tareas):
                print(f"{i}/{len(tareas)} ejecuciones", flush=True)
    with open(SALIDA / archivo, "w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    return filas


def p_pareada(a, b, repeticiones=20000):
    """Prueba de permutación pareada (cambio de signo) sobre la diferencia de medias."""
    diferencias = np.asarray(a) - np.asarray(b)
    signos = np.random.default_rng(0).choice([-1, 1], (repeticiones, len(diferencias)))
    azar = np.abs((signos * diferencias).mean(axis=1))
    return float((np.sum(azar >= abs(diferencias.mean()) - 1e-15) + 1) / (repeticiones + 1))


def resumir(filas, referencia="base"):
    grupos = {}
    for f in filas:
        grupos.setdefault((f["escenario"], f["metodo"]), []).append(f)
    print(f"{'escenario':8} {'metodo':24} {'media':>8} {'desv':>8} {'mejor':>8} {'peor':>8} "
          f"{'estres':>8} {'min':>5} {'eval':>6} {'gana':>5} {'p':>7} {'seg':>5}")
    for (escenario, metodo), g in grupos.items():
        aptitud = np.array([f["aptitud"] for f in g])
        comparacion = f"{'':>5} {'':>7}"
        base = grupos.get((escenario, referencia))
        if metodo != referencia and base and len(g) == len(base):
            otros = np.array([f["aptitud"] for f in base])
            comparacion = f"{int((aptitud < otros).sum()):>5} {p_pareada(aptitud, otros):>7.4f}"
        print(f"{escenario:8} {metodo:24} {aptitud.mean():8.5f} {aptitud.std():8.5f} "
              f"{aptitud.min():8.5f} {aptitud.max():8.5f} "
              f"{np.mean([f['estres'] for f in g]):8.5f} "
              f"{np.mean([f['minutos_valvula'] for f in g]):5.0f} "
              f"{np.mean([f['evaluaciones'] for f in g]):6.0f} {comparacion} "
              f"{np.mean([f['segundos'] for f in g]):5.1f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("etapa", choices=("variaciones", "confirmacion"))
    parser.add_argument("--candidatos", nargs="*", default=[],
                        help="nombres de VARIACIONES a confirmar contra la base")
    parser.add_argument("--procesos", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = parser.parse_args()

    if args.etapa == "variaciones":
        escenarios = [("normal", 0)]
        nombres, semillas = list(VARIACIONES), SEMILLAS_AJUSTE
    else:
        escenarios = [("normal", 0), ("seco", 8)]
        nombres, semillas = ["base", *args.candidatos], SEMILLAS_CONFIRMACION

    tareas = [(n, VARIACIONES[n], e, resta, s)
              for e, resta in escenarios for n in nombres for s in semillas]
    inicio = time.perf_counter()
    filas = ejecutar(tareas, escenarios, f"{args.etapa}.csv", args.procesos)
    resumir(filas)
    print(f"Tiempo total: {time.perf_counter() - inicio:.0f} s con {args.procesos} procesos")


if __name__ == "__main__":
    main()
