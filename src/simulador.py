"""Simulación de presión, evaporación y humedad, y cálculo de la aptitud.

Cada paso del modelo (ver docs/Agroriego.md) es una función separada y
``evaluar`` las une. Las matrices tienen una fila por parcela.
"""

from dataclasses import dataclass

import numpy as np

from src.datos import validar_pesos

MINUTOS = 1440
HORAS = 24
TOL = 1e-9  # tolerancia para comparar con mínimos y con la capacidad

# Pesos por defecto: estrés hídrico, evaporación, estabilidad
PESOS_POR_DEFECTO = (0.6, 0.2, 0.2)

DURACION_MAX = 180
POTENCIA_MIN, POTENCIA_MAX = 0.3, 1.0

# Franjas: 0-6, 6-9, 9-11, 11-16, 16-19 y 19-24 (incluyen el inicio, excluyen el final)
HORAS_POR_FRANJA = (6, 3, 2, 5, 3, 5)
PERDIDA_BASE = (0.05, 0.07, 0.09, 0.12, 0.09, 0.05)
PERDIDA_MIN, PERDIDA_MAX = 0.03, 0.15


class ErrorHorario(ValueError):
    """El horario no respeta las restricciones duras del modelo."""


@dataclass(frozen=True)
class Series:
    """Curvas para graficar; solo se devuelven si se piden."""

    abierta: np.ndarray  # (N, 1440) bool
    potencia: np.ndarray  # (1440,)
    flujo: np.ndarray  # (1440,) flujo nominal total, L/min
    presion: np.ndarray  # (N, 1440) bar; 0 con la válvula cerrada
    caudal_real: np.ndarray  # (N, 1440) L/min
    humedad: np.ndarray  # (N, 24) % al final de cada hora


@dataclass(frozen=True)
class Resultado:
    aptitud: float
    estres: float
    evaporacion: float
    estabilidad: float
    insuficiencia: float
    variabilidad: float
    estres_por_parcela: np.ndarray
    series: Series | None = None


def validar_horario(inicios, duraciones, potencias, n_parcelas):
    """Devuelve el horario como arreglos o lanza ``ErrorHorario``."""

    def enteros(valores, nombre, minimo, maximo):
        arreglo = np.asarray(valores)
        if arreglo.shape != (n_parcelas,):
            raise ErrorHorario(f"{nombre}: se esperan {n_parcelas} valores")
        if arreglo.dtype.kind not in "iu":
            raise ErrorHorario(f"{nombre}: deben ser minutos enteros")
        if ((arreglo < minimo) | (arreglo > maximo)).any():
            raise ErrorHorario(f"{nombre}: deben estar entre {minimo} y {maximo}")
        return arreglo.astype(np.int64)

    inicios = enteros(inicios, "inicios", 0, MINUTOS - 1)
    duraciones = enteros(duraciones, "duraciones", 0, DURACION_MAX)
    potencias = np.asarray(potencias)
    if potencias.shape != (len(HORAS_POR_FRANJA),):
        raise ErrorHorario(f"potencias: se esperan {len(HORAS_POR_FRANJA)} valores")
    if potencias.dtype.kind not in "iuf" or not np.isfinite(potencias).all():
        raise ErrorHorario("potencias: deben ser números finitos")
    if ((potencias < POTENCIA_MIN) | (potencias > POTENCIA_MAX)).any():
        raise ErrorHorario(f"potencias: deben estar entre {POTENCIA_MIN} y {POTENCIA_MAX}")
    return inicios, duraciones, potencias.astype(float)


def porcentajes_evaporacion(temperaturas):
    """Fracción que se evapora en cada una de las 24 horas."""
    base = np.repeat(PERDIDA_BASE, HORAS_POR_FRANJA)
    ajustada = base * (1 + 0.02 * (np.asarray(temperaturas, float) - 25))
    return np.clip(ajustada, PERDIDA_MIN, PERDIDA_MAX)


def valvulas_abiertas(inicios, duraciones):
    """Matriz (N, 1440): True si la válvula está abierta. El día es circular."""
    desde_inicio = (np.arange(MINUTOS) - np.asarray(inicios)[:, None]) % MINUTOS
    return desde_inicio < np.asarray(duraciones)[:, None]


def potencia_por_minuto(potencias):
    return np.repeat(potencias, np.array(HORAS_POR_FRANJA) * 60)


def presiones(abierta, potencia, caudales, distancias, presion_max,
              coef_flujo, coef_distancia):
    """Flujo total por minuto y presión que llega a cada parcela abierta."""
    flujo = np.asarray(caudales, float) @ abierta
    comun = presion_max * potencia - coef_flujo * flujo**2
    por_distancia = coef_distancia * np.asarray(distancias, float)
    presion = np.maximum(0.0, comun - por_distancia[:, None])
    return flujo, np.where(abierta, presion, 0.0)


def caudal_real(abierta, caudales, presion, flujo, capacidad, presion_min):
    """Caudal nominal reducido por presión baja y por capacidad excedida."""
    factor_presion = np.minimum(1.0, presion / presion_min)
    factor_capacidad = np.ones_like(flujo)
    excedido = flujo > capacidad + TOL
    factor_capacidad[excedido] = capacidad / flujo[excedido]
    return abierta * np.asarray(caudales, float)[:, None] * factor_presion * factor_capacidad


def evaporacion(litros_hora, porcentajes, hay_valvulas):
    """Litros perdidos ÷ litros aplicados. ``litros_hora`` es (N, horas)."""
    if not hay_valvulas:
        return 0.0
    aplicados = litros_hora.sum()
    if aplicados <= TOL:  # válvulas abiertas sin entregar agua
        return 1.0
    return float((litros_hora * porcentajes).sum() / aplicados)


def humedad(inicial, agua_raiz, lluvia, consumo_hora):
    """Humedad al final de cada hora, (N, horas), acotada entre 0 y 100."""
    cambio = agua_raiz + np.asarray(lluvia) - np.asarray(consumo_hora, float)[:, None]
    actual = np.asarray(inicial, float)
    resultado = np.empty_like(cambio, dtype=float)
    for hora in range(cambio.shape[1]):
        actual = np.minimum(100.0, np.maximum(0.0, actual + cambio[:, hora]))
        resultado[:, hora] = actual
    return resultado


def estres(humedades, minimos):
    """Estrés de cada parcela y total (mitad promedio, mitad la peor)."""
    minimos = np.asarray(minimos, float)[:, None]
    deficit = np.where(humedades < minimos - TOL, (minimos - humedades) / minimos, 0.0)
    por_parcela = deficit.mean(axis=1)
    return por_parcela, float(0.5 * por_parcela.mean() + 0.5 * por_parcela.max())


def estabilidad(abierta, presion, flujo, capacidad, presion_min):
    """Devuelve (estabilidad, insuficiencia, variabilidad); 0 es lo mejor."""
    momentos = abierta.sum()
    if momentos == 0:
        return 0.0, 0.0, 0.0
    malos = abierta & ((presion < presion_min - TOL) | (flujo > capacidad + TOL))
    insuficiencia = float(malos.sum() / momentos)

    activas = abierta.sum(axis=0)
    con_riego = activas > 0
    serie = presion.sum(axis=0)[con_riego] / activas[con_riego]
    promedio, desviacion = serie.mean(), serie.std()  # desviación poblacional
    if promedio <= TOL:
        variabilidad = 1.0
    elif desviacion <= TOL:
        variabilidad = 0.0
    else:
        variabilidad = float(min(1.0, desviacion / promedio))
    return 0.6 * insuficiencia + 0.4 * variabilidad, insuficiencia, variabilidad


def evaluar(finca, dia, inicios, duraciones, potencias,
            pesos=PESOS_POR_DEFECTO, con_series=False):
    """Simula un día con el horario dado y calcula la aptitud (menor es mejor)."""
    validar_pesos(*pesos)
    parcelas = finca.parcelas
    if dia.finca_id != finca.id or set(dia.humedad_inicial) != {p.id for p in parcelas}:
        raise ValueError("El día no corresponde a la finca cargada")
    inicios, duraciones, potencias = validar_horario(
        inicios, duraciones, potencias, len(parcelas))

    cultivos = {c.nombre: c for c in finca.cultivos}
    caudales = np.array([p.caudal_lpm for p in parcelas], float)
    areas = np.array([p.area_m2 for p in parcelas], float)
    minimos = np.array([cultivos[p.cultivo].humedad_min for p in parcelas], float)
    consumo = np.array([cultivos[p.cultivo].consumo_diario_puntos for p in parcelas], float)
    capacidad = finca.bomba.capacidad_lpm
    presion_min = finca.red.presion_min_bar

    abierta = valvulas_abiertas(inicios, duraciones)
    potencia = potencia_por_minuto(potencias)
    flujo, presion = presiones(
        abierta, potencia, caudales, [p.distancia_m for p in parcelas],
        finca.bomba.presion_max_bar, finca.red.coef_flujo, finca.red.coef_distancia)
    reales = caudal_real(abierta, caudales, presion, flujo, capacidad, presion_min)

    litros = reales.reshape(len(parcelas), HORAS, 60).sum(axis=2)
    porcentajes = porcentajes_evaporacion(dia.temperatura_c)
    valor_evaporacion = evaporacion(litros, porcentajes, bool(abierta.any()))

    # 1 L/m² = 1 mm = 1 punto de humedad (lámina de 100 mm)
    agua_raiz = litros * (1 - porcentajes) / areas[:, None]
    lluvia = np.array(dia.prob_lluvia, float) * np.array(dia.lluvia_mm, float)
    inicial = [dia.humedad_inicial[p.id] for p in parcelas]
    humedades = humedad(inicial, agua_raiz, lluvia, consumo / HORAS)
    por_parcela, valor_estres = estres(humedades, minimos)

    valor_estabilidad, insuficiencia, variabilidad = estabilidad(
        abierta, presion, flujo, capacidad, presion_min)

    aptitud = (pesos[0] * valor_estres + pesos[1] * valor_evaporacion
               + pesos[2] * valor_estabilidad)
    series = (Series(abierta, potencia, flujo, presion, reales, humedades)
              if con_series else None)
    return Resultado(float(aptitud), valor_estres, valor_evaporacion, valor_estabilidad,
                     insuficiencia, variabilidad, por_parcela, series)
