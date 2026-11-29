"""Pruebas del algoritmo genético."""

from pathlib import Path

import numpy as np
import pytest

from src import datos
from src import genetico as gen
from src import simulador as sim

ESCENARIOS = Path(__file__).resolve().parents[1] / "escenarios"
CORTA = gen.Config(poblacion=20, max_generaciones=15, paciencia=15)


@pytest.fixture(scope="module")
def finca():
    return datos.cargar_finca(ESCENARIOS / "finca_prueba.json")


@pytest.fixture(scope="module")
def dia(finca):
    return datos.cargar_dia(ESCENARIOS / "dia_normal.json", finca)


@pytest.fixture(scope="module")
def corrida(finca, dia):
    return gen.optimizar(finca, dia, CORTA, semilla=7)


def individuo(inicios, duraciones, potencias=(1,) * 6):
    return gen.Individuo(np.array(inicios), np.array(duraciones), np.array(potencias, float))


def respeta_restricciones(i):
    sim.validar_horario(i.inicios, i.duraciones, i.potencias, len(i.inicios))


def test_operadores_respetan_restricciones():
    rng = np.random.default_rng(0)
    extrema = gen.Config(prob_mutacion=1, sigma_inicio=5000, sigma_duracion=500,
                         sigma_potencia=5)
    a = gen.individuo_aleatorio(6, rng)
    for _ in range(500):
        b = gen.individuo_aleatorio(6, rng)
        a = gen.mutar(gen.cruzar(a, b, rng), extrema, rng)
        respeta_restricciones(a)


def test_cruce_mantiene_juntos_inicio_y_duracion():
    rng = np.random.default_rng(0)
    a = individuo([1] * 6, [1] * 6, [0.3] * 6)
    b = individuo([2] * 6, [2] * 6, [1.0] * 6)
    for _ in range(50):
        hijo = gen.cruzar(a, b, rng)
        assert (hijo.inicios == hijo.duraciones).all()


def test_sin_mutacion_no_cambia():
    rng = np.random.default_rng(0)
    a = gen.individuo_aleatorio(6, rng)
    b = gen.mutar(a, gen.Config(prob_mutacion=0), rng)
    assert (a.inicios == b.inicios).all() and (a.duraciones == b.duraciones).all()
    assert (a.potencias == b.potencias).all()


def test_torneo_elige_al_mejor():
    class Falsa:
        def __init__(self, aptitud):
            self.aptitud = aptitud

    poblacion = [Falsa(3), Falsa(1), Falsa(2)]
    assert gen.torneo(poblacion, 200, np.random.default_rng(0)).aptitud == 1


@pytest.mark.parametrize("a, b, clones", [
    # inicios cercanos a través de la medianoche
    (individuo([1435], [60]), individuo([5], [60]), True),
    (individuo([0], [60]), individuo([14], [60]), True),
    (individuo([0], [60]), individuo([15], [60]), False),
    (individuo([0], [60]), individuo([0], [70]), False),
    # sin riego, el inicio no importa
    (individuo([0], [0]), individuo([700], [0]), True),
    # potencia distinta en una franja sin riego: no cambia nada
    (individuo([0], [60]), individuo([0], [60], [1, 0.3, 0.3, 0.3, 0.3, 0.3]), True),
    # potencia distinta en la franja donde sí se riega
    (individuo([0], [60]), individuo([0], [60], [0.9, 1, 1, 1, 1, 1]), False),
])
def test_clones(a, b, clones):
    assert gen.son_clones(a, b) is clones
    assert gen.son_clones(b, a) is clones


def test_top_sin_clones_y_ordenado(corrida):
    assert 1 <= len(corrida.top) <= 3
    aptitudes = [s.aptitud for s in corrida.top]
    assert aptitudes == sorted(aptitudes)
    assert aptitudes[0] == corrida.historial_mejor[-1]
    for i, a in enumerate(corrida.top):
        respeta_restricciones(a.individuo)
        for b in corrida.top[i + 1:]:
            assert not gen.son_clones(a.individuo, b.individuo)


def test_top_muestra_menos_de_tres_si_todo_son_clones(finca, dia):
    r = sim.evaluar(finca, dia, [0] * 6, [0] * 6, [1] * 6)
    iguales = [gen.Solucion(individuo([0] * 6, [0] * 6), r) for _ in range(10)]
    assert len(gen.mejores_distintos(iguales)) == 1


def test_la_mejor_aptitud_nunca_empeora(corrida):
    assert all(b <= a for a, b in zip(corrida.historial_mejor, corrida.historial_mejor[1:]))
    assert len(corrida.historial_mejor) == corrida.generaciones + 1
    assert len(corrida.historial_promedio) == corrida.generaciones + 1


def test_cuenta_las_evaluaciones(corrida):
    assert corrida.evaluaciones == 20 + corrida.generaciones * (20 - 2)


def test_misma_semilla_mismo_resultado(finca, dia, corrida):
    otra = gen.optimizar(finca, dia, CORTA, semilla=7)
    assert otra.historial_mejor == corrida.historial_mejor
    assert otra.historial_promedio == corrida.historial_promedio
    for a, b in zip(otra.top, corrida.top):
        assert (a.individuo.inicios == b.individuo.inicios).all()
        assert (a.individuo.potencias == b.individuo.potencias).all()


def test_otra_semilla_otro_resultado(finca, dia, corrida):
    assert gen.optimizar(finca, dia, CORTA, semilla=8).historial_mejor != corrida.historial_mejor


def test_para_por_paciencia(finca, dia):
    quieta = gen.Config(poblacion=10, prob_cruce=0, prob_mutacion=0, paciencia=3)
    r = gen.optimizar(finca, dia, quieta)
    assert (r.motivo, r.generaciones) == ("paciencia", 3)


def test_para_por_maximo(finca, dia):
    r = gen.optimizar(finca, dia, gen.Config(poblacion=10, max_generaciones=2))
    assert (r.motivo, r.generaciones) == ("maximo", 2)


def test_se_puede_cancelar(finca, dia):
    vistas = []

    def avanzar(generacion, mejor, promedio):
        vistas.append(generacion)
        return generacion < 3

    r = gen.optimizar(finca, dia, CORTA, al_avanzar=avanzar)
    assert (r.motivo, r.generaciones, vistas) == ("cancelado", 3, [0, 1, 2, 3])
    assert r.top


def test_finca_con_otra_cantidad_de_parcelas(finca, dia):
    una = datos.finca_a_dict(finca)
    una["parcelas"] = una["parcelas"][:1]
    una = datos.finca_desde_dict(una)
    d = datos.dia_a_dict(dia)
    d["humedad_inicial"] = {"P1": 38}
    r = gen.optimizar(una, datos.dia_desde_dict(d, una), CORTA)
    assert len(r.top[0].individuo.inicios) == 1


@pytest.mark.parametrize("cambios", [
    {"poblacion": 1}, {"elites": 200}, {"torneo": 0}, {"paciencia": 0},
    {"prob_cruce": 1.5}, {"prob_mutacion": -0.1}, {"sigma_inicio": -1},
])
def test_configuracion_invalida(cambios):
    with pytest.raises(ValueError):
        gen.Config(**cambios)


def test_configuracion_por_defecto_es_la_combinada():
    from src import experimentos
    c, e = gen.Config(), experimentos.VARIACIONES["combinada"]
    assert (c.poblacion, c.max_generaciones) == (e.poblacion, e.max_generaciones)
    assert e.prob_mutacion == pytest.approx(2 / 18)


def test_varias_ejecuciones(finca, dia):
    sola = [gen.optimizar(finca, dia, CORTA, semilla=s) for s in (3, 4, 5)]
    r = gen.optimizar_varias(finca, dia, CORTA, semilla=3, ejecuciones=3)
    assert r.top[0].aptitud == min(c.top[0].aptitud for c in sola)
    assert r.historial_mejor[-1] == r.top[0].aptitud
    assert r.evaluaciones == sum(c.evaluaciones for c in sola)
    for i, a in enumerate(r.top):
        for b in r.top[i + 1:]:
            assert not gen.son_clones(a.individuo, b.individuo)


def test_cancelar_varias_ejecuciones(finca, dia):
    r = gen.optimizar_varias(finca, dia, CORTA, ejecuciones=3,
                             al_avanzar=lambda e, g, m, p: not (e == 1 and g == 2))
    assert r.motivo == "cancelado" and r.top
