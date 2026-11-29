"""Algoritmo genético: operadores, generaciones y Top 3.

Un individuo son 2N + 6 genes: N inicios y N duraciones (minutos enteros) y
6 potencias, una por franja. La aptitud la calcula ``simulador`` (menor es mejor).
"""

from dataclasses import dataclass, replace

import numpy as np

from src import simulador as sim

MEJORA_MINIMA = 1e-9
N_FRANJAS = len(sim.HORAS_POR_FRANJA)

# Dos cronogramas son clones si todas las diferencias son menores que estas
CLON_INICIO = 15  # minutos, distancia circular
CLON_DURACION = 10  # minutos
CLON_POTENCIA = 0.05


@dataclass(frozen=True)
class Config:
    poblacion: int = 200
    torneo: int = 3
    prob_cruce: float = 0.9
    prob_mutacion: float | None = None  # None: 2 / (2N + 6)
    elites: int = 2
    max_generaciones: int = 100
    paciencia: int = 40  # generaciones sin mejorar antes de parar
    sigma_inicio: float = 60.0
    sigma_duracion: float = 20.0
    sigma_potencia: float = 0.1

    def __post_init__(self):
        if self.poblacion < 2 or not 0 <= self.elites < self.poblacion:
            raise ValueError("Se necesita población >= 2 y 0 <= élites < población")
        if self.torneo < 1 or self.max_generaciones < 0 or self.paciencia < 1:
            raise ValueError("torneo >= 1, max_generaciones >= 0 y paciencia >= 1")
        probabilidades = [self.prob_cruce]
        if self.prob_mutacion is not None:
            probabilidades.append(self.prob_mutacion)
        if not all(0 <= p <= 1 for p in probabilidades):
            raise ValueError("Las probabilidades deben estar entre 0 y 1")
        if min(self.sigma_inicio, self.sigma_duracion, self.sigma_potencia) < 0:
            raise ValueError("Las desviaciones de mutación no pueden ser negativas")


@dataclass(frozen=True, eq=False)
class Individuo:
    inicios: np.ndarray
    duraciones: np.ndarray
    potencias: np.ndarray


@dataclass(frozen=True, eq=False)
class Solucion:
    individuo: Individuo
    resultado: sim.Resultado

    @property
    def aptitud(self):
        return self.resultado.aptitud


@dataclass(frozen=True, eq=False)
class ResultadoGenetico:
    top: tuple  # hasta 3 soluciones que no son clones, de la mejor a la peor
    historial_mejor: tuple  # un valor por generación; el primero es la población inicial
    historial_promedio: tuple
    generaciones: int
    evaluaciones: int
    semilla: int
    motivo: str  # "maximo", "paciencia" o "cancelado"


def individuo_aleatorio(n_parcelas, rng):
    return Individuo(
        rng.integers(0, sim.MINUTOS, n_parcelas),
        rng.integers(0, sim.DURACION_MAX + 1, n_parcelas),
        rng.uniform(sim.POTENCIA_MIN, sim.POTENCIA_MAX, N_FRANJAS),
    )


def torneo(poblacion, tamano, rng):
    """El mejor de ``tamano`` soluciones elegidas al azar (con reemplazo)."""
    elegidos = rng.integers(0, len(poblacion), tamano)
    return min((poblacion[i] for i in elegidos), key=lambda s: s.aptitud)


def cruzar(a, b, rng):
    """Cruce uniforme por bloques: inicio y duración de una parcela van juntos."""
    de_b = rng.random(len(a.inicios)) < 0.5
    potencia_de_b = rng.random(N_FRANJAS) < 0.5
    return Individuo(
        np.where(de_b, b.inicios, a.inicios),
        np.where(de_b, b.duraciones, a.duraciones),
        np.where(potencia_de_b, b.potencias, a.potencias),
    )


def mutar(individuo, config, rng):
    """Desplaza cada gen, con cierta probabilidad, sin salir de sus rangos."""
    n = len(individuo.inicios)
    prob = config.prob_mutacion
    if prob is None:
        prob = min(1.0, 2 / (2 * n + N_FRANJAS))

    inicios = individuo.inicios + np.where(
        rng.random(n) < prob, np.rint(rng.normal(0, config.sigma_inicio, n)), 0).astype(int)
    duraciones = individuo.duraciones + np.where(
        rng.random(n) < prob, np.rint(rng.normal(0, config.sigma_duracion, n)), 0).astype(int)
    potencias = individuo.potencias + np.where(
        rng.random(N_FRANJAS) < prob, rng.normal(0, config.sigma_potencia, N_FRANJAS), 0)
    return Individuo(
        inicios % sim.MINUTOS,  # el día es circular
        np.clip(duraciones, 0, sim.DURACION_MAX),
        np.clip(potencias, sim.POTENCIA_MIN, sim.POTENCIA_MAX),
    )


def franjas_con_riego(individuo):
    abierta = sim.valvulas_abiertas(individuo.inicios, individuo.duraciones).any(axis=0)
    limites = np.cumsum((0,) + sim.HORAS_POR_FRANJA) * 60
    return np.array([abierta[a:b].any() for a, b in zip(limites[:-1], limites[1:])])


def son_clones(a, b):
    """Ignora lo que no cambia nada: inicios sin riego y potencias de franjas sin riego."""
    if (np.abs(a.duraciones - b.duraciones) >= CLON_DURACION).any():
        return False
    se_riega = (a.duraciones > 0) | (b.duraciones > 0)
    distancia = np.abs(a.inicios - b.inicios) % sim.MINUTOS
    distancia = np.minimum(distancia, sim.MINUTOS - distancia)
    if (distancia[se_riega] >= CLON_INICIO).any():
        return False
    franjas = franjas_con_riego(a) | franjas_con_riego(b)
    return bool((np.abs(a.potencias - b.potencias)[franjas] < CLON_POTENCIA).all())


def mejores_distintos(poblacion, cuantos=3):
    elegidos = []
    for solucion in sorted(poblacion, key=lambda s: s.aptitud):
        if not any(son_clones(solucion.individuo, e.individuo) for e in elegidos):
            elegidos.append(solucion)
            if len(elegidos) == cuantos:
                break
    return tuple(elegidos)


def optimizar(finca, dia, config=Config(), pesos=sim.PESOS_POR_DEFECTO,
              semilla=0, al_avanzar=None):
    """Busca los mejores cronogramas.

    ``al_avanzar(generacion, mejor, promedio)`` se llama tras cada generación;
    si devuelve ``False`` la búsqueda se detiene. La población final nunca es
    peor que las anteriores gracias a las élites.
    """
    rng = np.random.default_rng(semilla)
    n = len(finca.parcelas)
    evaluaciones = 0

    def evaluar(individuo):
        nonlocal evaluaciones
        evaluaciones += 1
        return Solucion(individuo, sim.evaluar(
            finca, dia, individuo.inicios, individuo.duraciones,
            individuo.potencias, pesos))

    poblacion = [evaluar(individuo_aleatorio(n, rng)) for _ in range(config.poblacion)]
    historial_mejor, historial_promedio = [], []
    record, sin_mejora, generacion = float("inf"), 0, 0

    while True:
        aptitudes = [s.aptitud for s in poblacion]
        mejor, promedio = min(aptitudes), float(np.mean(aptitudes))
        historial_mejor.append(mejor)
        historial_promedio.append(promedio)
        if mejor < record - MEJORA_MINIMA:
            record, sin_mejora = mejor, 0
        else:
            sin_mejora += 1

        if al_avanzar is not None and al_avanzar(generacion, mejor, promedio) is False:
            motivo = "cancelado"
        elif generacion >= config.max_generaciones:
            motivo = "maximo"
        elif sin_mejora >= config.paciencia:
            motivo = "paciencia"
        else:
            nueva = sorted(poblacion, key=lambda s: s.aptitud)[:config.elites]
            while len(nueva) < config.poblacion:
                padre = torneo(poblacion, config.torneo, rng)
                madre = torneo(poblacion, config.torneo, rng)
                hijo = padre.individuo
                if rng.random() < config.prob_cruce:
                    hijo = cruzar(padre.individuo, madre.individuo, rng)
                nueva.append(evaluar(mutar(hijo, config, rng)))
            poblacion = nueva
            generacion += 1
            continue
        break

    return ResultadoGenetico(
        mejores_distintos(poblacion), tuple(historial_mejor), tuple(historial_promedio),
        generacion, evaluaciones, semilla, motivo)


def optimizar_varias(finca, dia, config=Config(), pesos=sim.PESOS_POR_DEFECTO,
                     semilla=0, ejecuciones=1, al_avanzar=None):
    """Repite la búsqueda con semillas consecutivas.

    Devuelve la ejecución con la mejor solución (de ella son la historia y la
    semilla), con un Top 3 formado entre las poblaciones finales de todas.
    ``al_avanzar(ejecucion, generacion, mejor, promedio)``; ``False`` cancela.
    """
    if ejecuciones < 1:
        raise ValueError("Se necesita al menos una ejecución")
    corridas = []
    for i in range(ejecuciones):
        aviso = None
        if al_avanzar is not None:
            def aviso(generacion, mejor, promedio, i=i):
                return al_avanzar(i, generacion, mejor, promedio)
        corridas.append(optimizar(finca, dia, config, pesos, semilla + i, aviso))
        if corridas[-1].motivo == "cancelado":
            break
    ganadora = min(corridas, key=lambda r: r.top[0].aptitud)
    return replace(
        ganadora,
        top=mejores_distintos([s for r in corridas for s in r.top]),
        evaluaciones=sum(r.evaluaciones for r in corridas),
        motivo="cancelado" if corridas[-1].motivo == "cancelado" else ganadora.motivo,
    )
