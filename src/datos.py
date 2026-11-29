"""Carga, validación y guardado de la finca y del día (JSON).

Las funciones ``*_desde_dict`` revisan todos los datos y, si hay problemas,
lanzan ``ErrorDatos`` con la lista completa. La interfaz usa estas mismas
funciones, así que las reglas viven en un solo lugar.
"""

import json
import math
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

VERSION = 1
HORAS = 24


class ErrorDatos(ValueError):
    """Datos inválidos. ``errores`` contiene un mensaje por problema."""

    def __init__(self, errores):
        self.errores = list(errores)
        super().__init__("\n".join(self.errores))


@dataclass(frozen=True)
class Bomba:
    presion_max_bar: float
    capacidad_lpm: float


@dataclass(frozen=True)
class Red:
    coef_flujo: float
    coef_distancia: float
    presion_min_bar: float


@dataclass(frozen=True)
class Cultivo:
    nombre: str
    humedad_min: float
    consumo_diario_puntos: float


@dataclass(frozen=True)
class Parcela:
    id: str
    cultivo: str
    area_m2: float
    caudal_lpm: float
    distancia_m: float


@dataclass(frozen=True)
class Finca:
    id: str
    nombre: str
    bomba: Bomba
    red: Red
    cultivos: tuple
    parcelas: tuple


@dataclass(frozen=True)
class Dia:
    finca_id: str
    nombre: str
    humedad_inicial: dict  # id de parcela -> humedad (%)
    temperatura_c: tuple  # 24 valores; el primero es 00:00-00:59
    prob_lluvia: tuple
    lluvia_mm: tuple


# Reglas numéricas: (condición, descripción)
POSITIVO = (lambda x: x > 0, "mayor que 0")
NO_NEGATIVO = (lambda x: x >= 0, "de 0 o más")
PORCENTAJE = (lambda x: 0 <= x <= 100, "entre 0 y 100")
HUMEDAD_MINIMA = (lambda x: 0 < x <= 100, "mayor que 0 y hasta 100")  # divide el estrés
PROBABILIDAD = (lambda x: 0 <= x <= 1, "entre 0 y 1")
CUALQUIERA = (lambda x: True, "finito")


def _es_numero(valor):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return False
    try:
        return math.isfinite(valor)
    except OverflowError:
        return False


def _objeto(valor, campos, donde, errores):
    """Exige un objeto con exactamente los campos indicados."""
    if not isinstance(valor, dict):
        errores.append(f"{donde}: debe ser un objeto")
        return {}
    for campo in campos:
        if campo not in valor:
            errores.append(f"{donde}: falta el campo '{campo}'")
    for campo in valor:
        if campo not in campos:
            errores.append(f"{donde}: campo desconocido '{campo}'")
    return valor


def _numero(objeto, campo, regla, donde, errores):
    if campo not in objeto:
        return None  # ya se informó como campo faltante
    valor = objeto[campo]
    condicion, descripcion = regla
    if not _es_numero(valor) or not condicion(valor):
        errores.append(f"{donde}.{campo}: debe ser un número {descripcion}")
        return None
    return valor


def _texto(objeto, campo, donde, errores):
    if campo not in objeto:
        return None
    valor = objeto[campo]
    if not isinstance(valor, str) or not valor.strip():
        errores.append(f"{donde}.{campo}: debe ser un texto no vacío")
        return None
    if valor != valor.strip():  # "P1" y "P1 " parecerían iguales
        errores.append(f"{donde}.{campo}: no debe tener espacios al inicio ni al final")
        return None
    return valor


def _lista(objeto, campo, donde, errores):
    if campo not in objeto:
        return []
    valor = objeto[campo]
    if not isinstance(valor, list) or not valor:
        errores.append(f"{donde}.{campo}: debe ser una lista con al menos un elemento")
        return []
    return valor


def _version(objeto, donde, errores):
    if "version" in objeto:
        valor = objeto["version"]
        if type(valor) is not int or valor != VERSION:
            errores.append(f"{donde}.version: debe ser {VERSION}")


def _sin_repetidos(valores, que, errores):
    vistos = set()
    for valor in valores:
        if valor is None:
            continue
        if valor in vistos:
            errores.append(f"{que} repetido: '{valor}'")
        vistos.add(valor)


def finca_desde_dict(datos):
    e = []
    campos = ("version", "id", "nombre", "bomba", "red", "cultivos", "parcelas")
    raiz = _objeto(datos, campos, "finca", e)
    _version(raiz, "finca", e)
    ident = _texto(raiz, "id", "finca", e)
    nombre = _texto(raiz, "nombre", "finca", e)

    reglas_bomba = {"presion_max_bar": POSITIVO, "capacidad_lpm": POSITIVO}
    bomba = _objeto(raiz.get("bomba", {}), tuple(reglas_bomba), "bomba", e)
    bomba_v = {c: _numero(bomba, c, r, "bomba", e) for c, r in reglas_bomba.items()}

    reglas_red = {"coef_flujo": NO_NEGATIVO, "coef_distancia": NO_NEGATIVO,
                  "presion_min_bar": POSITIVO}  # divide el factor de presión
    red = _objeto(raiz.get("red", {}), tuple(reglas_red), "red", e)
    red_v = {c: _numero(red, c, r, "red", e) for c, r in reglas_red.items()}

    cultivos = []
    for i, item in enumerate(_lista(raiz, "cultivos", "finca", e)):
        donde = f"cultivos[{i}]"
        item = _objeto(item, ("nombre", "humedad_min", "consumo_diario_puntos"), donde, e)
        cultivos.append(Cultivo(
            _texto(item, "nombre", donde, e),
            _numero(item, "humedad_min", HUMEDAD_MINIMA, donde, e),
            _numero(item, "consumo_diario_puntos", NO_NEGATIVO, donde, e),
        ))
    _sin_repetidos([c.nombre for c in cultivos], "Nombre de cultivo", e)

    parcelas = []
    conocidos = {c.nombre for c in cultivos}
    for i, item in enumerate(_lista(raiz, "parcelas", "finca", e)):
        donde = f"parcelas[{i}]"
        item = _objeto(item, ("id", "cultivo", "area_m2", "caudal_lpm", "distancia_m"), donde, e)
        parcela = Parcela(
            _texto(item, "id", donde, e),
            _texto(item, "cultivo", donde, e),
            _numero(item, "area_m2", POSITIVO, donde, e),
            _numero(item, "caudal_lpm", POSITIVO, donde, e),
            _numero(item, "distancia_m", NO_NEGATIVO, donde, e),
        )
        if parcela.cultivo is not None and parcela.cultivo not in conocidos:
            e.append(f"{donde}.cultivo: '{parcela.cultivo}' no está en el catálogo de cultivos")
        parcelas.append(parcela)
    _sin_repetidos([p.id for p in parcelas], "Identificador de parcela", e)

    if e:
        raise ErrorDatos(e)
    return Finca(ident, nombre, Bomba(**bomba_v), Red(**red_v), tuple(cultivos), tuple(parcelas))


def dia_desde_dict(datos, finca):
    e = []
    campos = ("version", "finca_id", "nombre", "humedad_inicial", "clima")
    raiz = _objeto(datos, campos, "dia", e)
    _version(raiz, "dia", e)
    finca_id = _texto(raiz, "finca_id", "dia", e)
    nombre = _texto(raiz, "nombre", "dia", e)
    if finca_id is not None and finca_id != finca.id:
        e.append(f"dia.finca_id: el día es de la finca '{finca_id}', pero está cargada '{finca.id}'")

    ids = tuple(p.id for p in finca.parcelas)
    humedad = _objeto(raiz.get("humedad_inicial", {}), ids, "humedad_inicial", e)
    humedad_v = {i: _numero(humedad, i, PORCENTAJE, "humedad_inicial", e) for i in ids}

    reglas = {"temperatura_c": CUALQUIERA, "prob_lluvia": PROBABILIDAD, "lluvia_mm": NO_NEGATIVO}
    clima = _objeto(raiz.get("clima", {}), tuple(reglas), "clima", e)
    series = {}
    for campo, (condicion, descripcion) in reglas.items():
        valores = clima.get(campo)
        if not isinstance(valores, list) or len(valores) != HORAS:
            e.append(f"clima.{campo}: debe ser una lista de {HORAS} valores")
            continue
        for hora, valor in enumerate(valores):
            if not _es_numero(valor) or not condicion(valor):
                e.append(f"clima.{campo}[{hora}]: debe ser un número {descripcion}")
        series[campo] = tuple(valores)

    if e:
        raise ErrorDatos(e)
    return Dia(finca_id, nombre, humedad_v, **series)


def finca_a_dict(finca):
    return {
        "version": VERSION,
        "id": finca.id,
        "nombre": finca.nombre,
        "bomba": asdict(finca.bomba),
        "red": asdict(finca.red),
        "cultivos": [asdict(c) for c in finca.cultivos],
        "parcelas": [asdict(p) for p in finca.parcelas],
    }


def dia_a_dict(dia):
    return {
        "version": VERSION,
        "finca_id": dia.finca_id,
        "nombre": dia.nombre,
        "humedad_inicial": dict(dia.humedad_inicial),
        "clima": {
            "temperatura_c": list(dia.temperatura_c),
            "prob_lluvia": list(dia.prob_lluvia),
            "lluvia_mm": list(dia.lluvia_mm),
        },
    }


def _sin_claves_repetidas(pares):
    resultado = {}
    for clave, valor in pares:
        if clave in resultado:
            raise ErrorDatos([f"Clave repetida en el JSON: '{clave}'"])
        resultado[clave] = valor
    return resultado


def _rechazar_constante(valor):
    raise ErrorDatos([f"Valor no permitido en el JSON: {valor}"])


def _leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8-sig") as archivo:
            return json.load(archivo, object_pairs_hook=_sin_claves_repetidas,
                             parse_constant=_rechazar_constante)
    except ErrorDatos:
        raise  # ya trae su mensaje (también es un ValueError)
    except OSError as error:
        raise ErrorDatos([f"No se pudo leer '{ruta}': {error.strerror}"]) from error
    except UnicodeDecodeError as error:
        raise ErrorDatos([f"'{ruta}' no está guardado en UTF-8"]) from error
    except json.JSONDecodeError as error:
        mensaje = f"'{ruta}' no es un JSON válido (línea {error.lineno}): {error.msg}"
        raise ErrorDatos([mensaje]) from error
    except (ValueError, RecursionError) as error:
        mensaje = f"'{ruta}' tiene números o niveles de anidamiento demasiado grandes"
        raise ErrorDatos([mensaje]) from error


def _escribir_json(ruta, datos):
    """Escribe en un archivo temporal y reemplaza: el original nunca queda a medias."""
    ruta = Path(ruta)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", delete=False,
                                         dir=ruta.parent, suffix=".tmp") as archivo:
            temporal = Path(archivo.name)
            json.dump(datos, archivo, ensure_ascii=False, indent=2, allow_nan=False)
            archivo.write("\n")
        os.replace(temporal, ruta)
    except OSError as error:
        raise ErrorDatos([f"No se pudo guardar '{ruta}': {error.strerror}"]) from error
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)  # tras reemplazar ya no existe


def cargar_finca(ruta):
    return finca_desde_dict(_leer_json(ruta))


def cargar_dia(ruta, finca):
    return dia_desde_dict(_leer_json(ruta), finca)


def guardar_finca(finca, ruta):
    datos = finca_a_dict(finca)
    finca_desde_dict(datos)  # no sobrescribir un archivo con datos inválidos
    _escribir_json(ruta, datos)


def guardar_dia(dia, finca, ruta):
    datos = dia_a_dict(dia)
    dia_desde_dict(datos, finca)
    _escribir_json(ruta, datos)


def validar_pesos(estres, evaporacion, estabilidad):
    pesos = (estres, evaporacion, estabilidad)
    if not all(_es_numero(p) and p >= 0 for p in pesos):
        raise ErrorDatos(["Los pesos deben ser números de 0 o más"])
    if not math.isclose(sum(pesos), 1.0, abs_tol=1e-9):
        raise ErrorDatos([f"Los pesos deben sumar 1 (suman {sum(pesos):g})"])


def advertencias(finca):
    """Avisos que no impiden optimizar: parcelas que nunca tendrían presión suficiente."""
    avisos = []
    for p in finca.parcelas:
        if p.caudal_lpm > finca.bomba.capacidad_lpm:
            avisos.append(f"{p.id}: su caudal supera la capacidad de la bomba")
        presion = (finca.bomba.presion_max_bar
                   - finca.red.coef_flujo * p.caudal_lpm * p.caudal_lpm
                   - finca.red.coef_distancia * p.distancia_m)
        if presion < finca.red.presion_min_bar - 1e-9:
            avisos.append(f"{p.id}: no alcanza la presión mínima ni regando sola a potencia máxima")
    return avisos
