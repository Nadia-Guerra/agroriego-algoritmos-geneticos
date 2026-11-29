"""Gráficas de Matplotlib para la interfaz."""

import numpy as np

from src import estilo

HORAS_EJE = range(0, 25, 2)


def tramos(abierta):
    """Intervalos (inicio, duración) en horas de una fila de 1440 booleanos."""
    cambios = np.flatnonzero(np.diff(np.concatenate(([0], abierta.astype(int), [0]))))
    return [(a / 60, (b - a) / 60) for a, b in zip(cambios[::2], cambios[1::2])]


def linea_de_tiempo(figura, ids, series):
    """Válvulas abiertas por parcela y potencia de la bomba en las 24 horas."""
    figura.clear()
    valvulas, bomba = figura.subplots(2, 1, sharex=True, height_ratios=(3, 1.4))
    for fila, abierta in enumerate(series.abierta):
        valvulas.broken_barh(tramos(abierta), (fila - 0.35, 0.7), color=estilo.AZUL)
    valvulas.set_yticks(range(len(ids)), ids)
    valvulas.set_ylim(len(ids) - 0.5, -0.5)
    valvulas.set_title("Válvulas abiertas")
    valvulas.grid(axis="x", alpha=0.3)

    minutos = np.arange(1441) / 60
    potencia = np.append(series.potencia, series.potencia[-1])
    bomba.step(minutos, potencia, where="post", color=estilo.NARANJA, linewidth=2)
    bomba.set_ylim(0, 1.05)
    bomba.set_ylabel("Potencia")
    bomba.set_xlim(0, 24)
    bomba.set_xticks(HORAS_EJE)
    bomba.set_xlabel("Hora del día")
    bomba.grid(alpha=0.3)


def evolucion(figura, mejor, promedio):
    """Mejor aptitud y promedio de la población por generación."""
    figura.clear()
    arriba, abajo = figura.subplots(2, 1, sharex=True)
    arriba.plot(promedio, color=estilo.GRIS, linewidth=2)
    arriba.set_title("Promedio de la población (menor es mejor)")
    arriba.set_ylabel("Aptitud")
    abajo.plot(mejor, color=estilo.VERDE, linewidth=2)
    abajo.set_title("Mejor individuo")
    abajo.set_ylabel("Aptitud")
    abajo.set_xlabel("Generación")
    for eje in (arriba, abajo):
        eje.grid(alpha=0.3)
