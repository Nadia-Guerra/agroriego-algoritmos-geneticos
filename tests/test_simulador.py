"""Pruebas del simulador y la aptitud."""

import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from src import datos
from src import simulador as sim

ESCENARIOS = Path(__file__).resolve().parents[1] / "escenarios"
LLENA = [1.0] * 6
EXACTO = 1e-9


@pytest.fixture(scope="module")
def finca():
    return datos.cargar_finca(ESCENARIOS / "finca_prueba.json")


@pytest.fixture(scope="module")
def dia(finca):
    return datos.cargar_dia(ESCENARIOS / "dia_normal.json", finca)


def dos_parcelas(dist_maiz=500, capacidad=140, temperatura=25, humedad=50):
    """Tomate (100 m, 50 L/min) y maíz (500 m, 30 L/min) de los ejemplos."""
    finca = datos.finca_desde_dict({
        "version": 1, "id": "ej", "nombre": "Ejemplo",
        "bomba": {"presion_max_bar": 6, "capacidad_lpm": capacidad},
        "red": {"coef_flujo": 0.0002, "coef_distancia": 0.004, "presion_min_bar": 2},
        "cultivos": [
            {"nombre": "Tomate", "humedad_min": 35, "consumo_diario_puntos": 6},
            {"nombre": "Maíz", "humedad_min": 30, "consumo_diario_puntos": 5},
        ],
        "parcelas": [
            {"id": "T", "cultivo": "Tomate", "area_m2": 800, "caudal_lpm": 50, "distancia_m": 100},
            {"id": "M", "cultivo": "Maíz", "area_m2": 1000, "caudal_lpm": 30,
             "distancia_m": dist_maiz},
        ],
    })
    dia = datos.dia_desde_dict({
        "version": 1, "finca_id": "ej", "nombre": "Ejemplo",
        "humedad_inicial": {"T": humedad, "M": humedad},
        "clima": {"temperatura_c": [temperatura] * 24,
                  "prob_lluvia": [0] * 24, "lluvia_mm": [0] * 24},
    }, finca)
    return finca, dia


# --- Ejemplos del documento -------------------------------------------------

def test_ejemplo_evaporacion():
    finca, dia = dos_parcelas(dist_maiz=100)  # con presión suficiente
    r = sim.evaluar(finca, dia, [780, 300], [60, 100], LLENA)
    assert r.evaporacion == pytest.approx(534 / 6000, abs=EXACTO)
    assert round(r.evaporacion, 3) == 0.089


def test_ejemplo_presion_y_caudal_real():
    finca, dia = dos_parcelas()
    r = sim.evaluar(finca, dia, [0, 0], [60, 60], [0.8] * 6, con_series=True)
    assert r.series.flujo[0] == 80
    assert r.series.presion[0, 0] == pytest.approx(3.12, abs=EXACTO)
    assert r.series.presion[1, 0] == pytest.approx(1.52, abs=EXACTO)
    assert r.series.caudal_real[0, 0] == 50
    assert r.series.caudal_real[1, 0] == pytest.approx(22.8, abs=EXACTO)
    assert r.insuficiencia == pytest.approx(0.5)


def test_ejemplo_maiz_solo():
    finca, dia = dos_parcelas()
    r = sim.evaluar(finca, dia, [0, 0], [0, 60], [0.8] * 6, con_series=True)
    assert r.series.presion[1, 0] == pytest.approx(2.62, abs=EXACTO)
    assert r.insuficiencia == 0
    assert r.variabilidad == 0  # presión constante


def test_ejemplo_estres():
    raiz = np.array([[0, 0, 0, 0, 10.0]])
    h = sim.humedad([38], raiz, np.zeros(5), [1.5])
    assert h[0] == pytest.approx([36.5, 35, 33.5, 32, 40.5], abs=EXACTO)
    por_parcela, _ = sim.estres(h, [35])
    assert por_parcela[0] == pytest.approx((1.5 / 35 + 3 / 35) / 5, abs=EXACTO)
    assert round(float(por_parcela[0]), 3) == 0.026


def test_ejemplo_estres_riego_adelantado():
    h = sim.humedad([38], np.array([[0, 10.0, 0, 0, 0]]), np.zeros(5), [1.5])
    assert sim.estres(h, [35])[0][0] == 0


# --- Casos límite -----------------------------------------------------------

def test_sin_riego(finca, dia):
    r = sim.evaluar(finca, dia, [0] * 6, [0] * 6, LLENA)
    assert (r.evaporacion, r.estabilidad) == (0, 0)
    assert r.aptitud == pytest.approx(0.6 * r.estres)


def test_valvulas_abiertas_sin_agua():
    finca, dia = dos_parcelas(dist_maiz=5000)
    r = sim.evaluar(finca, dia, [0, 0], [0, 60], LLENA)
    assert r.evaporacion == 1
    assert r.variabilidad == 1
    assert r.estabilidad == pytest.approx(1)


def test_capacidad_excedida():
    finca, dia = dos_parcelas(dist_maiz=100, capacidad=60)
    r = sim.evaluar(finca, dia, [0, 0], [60, 60], LLENA, con_series=True)
    assert r.insuficiencia == 1
    assert r.series.caudal_real[:, 0].sum() == pytest.approx(60)


def test_capacidad_con_error_de_redondeo():
    abierta = np.ones((1, 1), bool)
    flujo = np.array([140.0000000000001])
    presion = np.array([[3.0]])
    assert sim.estabilidad(abierta, presion, flujo, 140, 2)[1] == 0
    assert sim.caudal_real(abierta, [140], presion, flujo, 140, 2)[0, 0] == 140


def test_presion_minima_con_error_de_redondeo():
    abierta = np.ones((1, 1), bool)
    presion = np.array([[1.9999999999999]])
    assert sim.estabilidad(abierta, presion, np.array([10.0]), 140, 2)[1] == 0


def test_riego_cruza_medianoche():
    abierta = sim.valvulas_abiertas([1410], [60])[0]
    assert abierta.sum() == 60
    assert abierta[1410:].all() and abierta[:30].all()
    assert not abierta[30] and not abierta[1409]


def test_limites_de_franja():
    potencia = sim.potencia_por_minuto([0.3, 0.4, 0.5, 0.6, 0.7, 0.8])
    assert len(potencia) == 1440
    assert [potencia[m] for m in (359, 360, 539, 540, 659, 660, 959, 960, 1139, 1140)] == [
        0.3, 0.4, 0.4, 0.5, 0.5, 0.6, 0.6, 0.7, 0.7, 0.8]


def test_porcentajes_acotados():
    assert (sim.porcentajes_evaporacion([-40] * 24) == 0.03).all()
    assert (sim.porcentajes_evaporacion([200] * 24) == 0.15).all()
    # a 60 °C la base de 5% da 8.5%: no llega al tope
    assert sim.porcentajes_evaporacion([60] * 24)[0] == pytest.approx(0.085)


@pytest.mark.parametrize("inicios, duraciones, potencias, mensaje", [
    ([0] * 5, [0] * 6, LLENA, "inicios"),
    ([1440] + [0] * 5, [0] * 6, LLENA, "inicios"),
    ([0.5] + [0] * 5, [0] * 6, LLENA, "enteros"),
    ([0] * 6, [200] + [0] * 5, LLENA, "duraciones"),
    ([0] * 6, [-1] + [0] * 5, LLENA, "duraciones"),
    ([0] * 6, [0] * 6, [1.5] + [1] * 5, "potencias"),
    ([0] * 6, [0] * 6, [0.2] + [1] * 5, "potencias"),
    ([0] * 6, [0] * 6, [math.nan] + [1] * 5, "finitos"),
    ([0] * 6, [0] * 6, [1] * 5, "potencias"),
])
def test_horario_invalido(finca, dia, inicios, duraciones, potencias, mensaje):
    with pytest.raises(sim.ErrorHorario, match=mensaje):
        sim.evaluar(finca, dia, inicios, duraciones, potencias)


def test_dia_de_otra_finca(finca, dia):
    with pytest.raises(ValueError, match="no corresponde"):
        sim.evaluar(finca, replace(dia, finca_id="otra"), [0] * 6, [0] * 6, LLENA)


def test_pesos_invalidos(finca, dia):
    with pytest.raises(datos.ErrorDatos):
        sim.evaluar(finca, dia, [0] * 6, [0] * 6, LLENA, pesos=(0.5, 0.5, 0.5))


def test_series_solo_si_se_piden(finca, dia):
    assert sim.evaluar(finca, dia, [0] * 6, [10] * 6, LLENA).series is None
    series = sim.evaluar(finca, dia, [0] * 6, [10] * 6, LLENA, con_series=True).series
    assert series.humedad.shape == (6, 24)


# --- Sentido común ----------------------------------------------------------

def test_regar_a_mano_es_mejor_que_no_regar(finca, dia):
    duraciones = [51, 53, 63, 92, 0, 84]
    inicios, t = [0] * 6, 0
    for i in (3, 5, 2, 0, 1):  # una parcela tras otra, de madrugada
        inicios[i] = t
        t += duraciones[i]
    manual = sim.evaluar(finca, dia, inicios, duraciones, LLENA)
    nada = sim.evaluar(finca, dia, [0] * 6, [0] * 6, LLENA)
    assert sim.PESOS_POR_DEFECTO == (0.6, 0.2, 0.2)
    assert manual.estres == 0
    assert manual.aptitud < nada.aptitud


# --- Contraste con una versión sencilla con bucles --------------------------

def evaluar_con_bucles(finca, dia, inicios, duraciones, potencias, pesos):
    """Transcripción directa del documento, sin NumPy."""
    base = [5] * 6 + [7] * 3 + [9] * 2 + [12] * 5 + [9] * 3 + [5] * 5
    pct = [min(0.15, max(0.03, b / 100 * (1 + 0.02 * (t - 25))))
           for b, t in zip(base, dia.temperatura_c)]
    limites = [360, 540, 660, 960, 1140, 1440]
    n = len(finca.parcelas)
    litros = [[0.0] * 24 for _ in range(n)]
    momentos = malos = 0
    serie = []
    for m in range(1440):
        abiertas = [i for i in range(n) if (m - inicios[i]) % 1440 < duraciones[i]]
        if not abiertas:
            continue
        franja = next(k for k, fin in enumerate(limites) if m < fin)
        salida = finca.bomba.presion_max_bar * potencias[franja]
        flujo = sum(finca.parcelas[i].caudal_lpm for i in abiertas)
        presiones = []
        for i in abiertas:
            p = finca.parcelas[i]
            llega = max(0, salida - finca.red.coef_flujo * flujo ** 2
                        - finca.red.coef_distancia * p.distancia_m)
            presiones.append(llega)
            momentos += 1
            excede = flujo > finca.bomba.capacidad_lpm + 1e-9
            if llega < finca.red.presion_min_bar - 1e-9 or excede:
                malos += 1
            factor = min(1, llega / finca.red.presion_min_bar)
            if excede:
                factor *= finca.bomba.capacidad_lpm / flujo
            litros[i][m // 60] += p.caudal_lpm * factor
        serie.append(sum(presiones) / len(presiones))

    aplicados = sum(map(sum, litros))
    perdidos = sum(litros[i][h] * pct[h] for i in range(n) for h in range(24))
    evap = 0 if not momentos else (1 if aplicados <= 1e-9 else perdidos / aplicados)

    estab = 0
    if momentos:
        media = sum(serie) / len(serie)
        desv = math.sqrt(sum((x - media) ** 2 for x in serie) / len(serie))
        var = 1 if media <= 1e-9 else (0 if desv <= 1e-9 else min(1, desv / media))
        estab = 0.6 * malos / momentos + 0.4 * var

    cultivos = {c.nombre: c for c in finca.cultivos}
    por_parcela = []
    for i, p in enumerate(finca.parcelas):
        c = cultivos[p.cultivo]
        h, suma = dia.humedad_inicial[p.id], 0
        for hora in range(24):
            raiz = litros[i][hora] * (1 - pct[hora]) / p.area_m2
            lluvia = dia.prob_lluvia[hora] * dia.lluvia_mm[hora]
            h = min(100, max(0, h + raiz + lluvia - c.consumo_diario_puntos / 24))
            if h < c.humedad_min - 1e-9:
                suma += (c.humedad_min - h) / c.humedad_min
        por_parcela.append(suma / 24)
    estres = 0.5 * sum(por_parcela) / n + 0.5 * max(por_parcela)
    return (pesos[0] * estres + pesos[1] * evap + pesos[2] * estab, estres, evap, estab)


@pytest.mark.parametrize("semilla", range(12))
def test_coincide_con_la_version_de_bucles(finca, dia, semilla):
    rng = np.random.default_rng(semilla)
    if semilla % 3 == 1:  # capacidad reducida
        finca = replace(finca, bomba=replace(finca.bomba, capacidad_lpm=70))
    if semilla % 3 == 2:  # lluvia, suelo casi saturado y calor
        dia = replace(dia, prob_lluvia=tuple(rng.random(24)),
                      lluvia_mm=tuple(rng.random(24) * 8),
                      temperatura_c=tuple(rng.uniform(5, 45, 24)),
                      humedad_inicial={i: 97 for i in dia.humedad_inicial})
    inicios = rng.integers(0, 1440, 6)
    if semilla % 2:
        inicios = rng.integers(0, 90, 6)  # muchas válvulas a la vez
    duraciones = rng.integers(0, 181, 6)
    potencias = rng.uniform(0.3, 1.0, 6)
    pesos = (0.6, 0.2, 0.2)

    r = sim.evaluar(finca, dia, inicios, duraciones, potencias, pesos)
    esperado = evaluar_con_bucles(finca, dia, inicios.tolist(), duraciones.tolist(),
                                  potencias.tolist(), pesos)
    assert (r.aptitud, r.estres, r.evaporacion, r.estabilidad) == pytest.approx(
        esperado, abs=EXACTO)
