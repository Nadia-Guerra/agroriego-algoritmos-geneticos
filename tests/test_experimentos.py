"""Pruebas de las herramientas de experimentación."""

from src import experimentos as exp
from src import simulador as sim


def test_horario_manual_sin_estres():
    finca, dia = exp.cargar_escenario()
    r = sim.evaluar(finca, dia, *exp.horario_manual())
    assert r.estres == 0 and r.insuficiencia == 0


def test_busqueda_aleatoria_reproducible_y_mejora_con_mas_evaluaciones():
    finca, dia = exp.cargar_escenario()
    a = exp.busqueda_aleatoria(finca, dia, 50, semilla=1)
    assert a.aptitud == exp.busqueda_aleatoria(finca, dia, 50, semilla=1).aptitud
    assert exp.busqueda_aleatoria(finca, dia, 200, semilla=1).aptitud <= a.aptitud


def test_escenario_seco():
    _, normal = exp.cargar_escenario()
    _, seco = exp.cargar_escenario(8)
    assert seco.humedad_inicial["P1"] == normal.humedad_inicial["P1"] - 8


def test_prueba_pareada():
    assert exp.p_pareada([1, 2, 3], [1, 2, 3]) == 1
    assert exp.p_pareada(range(10), range(10, 20)) < 0.01
