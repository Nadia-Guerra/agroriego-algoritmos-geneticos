"""Pruebas de la carga, validación y guardado de datos."""

import json
from pathlib import Path

import pytest

from src import datos

ESCENARIOS = Path(__file__).resolve().parents[1] / "escenarios"
RUTA_FINCA = ESCENARIOS / "finca_prueba.json"
RUTA_DIA = ESCENARIOS / "dia_normal.json"


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.fixture
def finca():
    return datos.cargar_finca(RUTA_FINCA)


def test_carga_finca_de_prueba(finca):
    assert [p.id for p in finca.parcelas] == ["P1", "P2", "P3", "P4", "P5", "P6"]
    assert finca.bomba.capacidad_lpm == 140
    assert finca.cultivos[1].nombre == "Maíz"
    assert datos.advertencias(finca) == []


def test_carga_dia_normal(finca):
    dia = datos.cargar_dia(RUTA_DIA, finca)
    assert len(dia.temperatura_c) == 24
    assert (dia.temperatura_c[5], dia.temperatura_c[6], dia.temperatura_c[11]) == (18, 22, 32)
    assert dia.humedad_inicial["P5"] == 45
    assert sum(dia.lluvia_mm) == 0


@pytest.mark.parametrize("cambio, mensaje", [
    (lambda d: d["cultivos"][0].update(humedad_min=0), "humedad_min"),
    (lambda d: d["red"].update(presion_min_bar=0), "presion_min_bar"),
    (lambda d: d["red"].update(coef_flujo=-0.1), "coef_flujo"),
    (lambda d: d["parcelas"][0].update(area_m2="800"), "area_m2"),
    (lambda d: d["parcelas"][0].update(caudal_lpm=True), "caudal_lpm"),
    (lambda d: d["parcelas"][0].update(distancia_m=float("inf")), "distancia_m"),
    (lambda d: d["parcelas"][0].update(area_m2=10 ** 400), "area_m2"),
    (lambda d: d["parcelas"][0].update(cultivo="Arroz"), "catálogo"),
    (lambda d: d["parcelas"][1].update(id="P1"), "repetido"),
    (lambda d: d["cultivos"][1].update(nombre="Tomate"), "repetido"),
    (lambda d: d["parcelas"][0].update(areaa=1), "desconocido"),
    (lambda d: d["bomba"].pop("capacidad_lpm"), "falta"),
    (lambda d: d.update(parcelas=[]), "al menos un"),
    (lambda d: d.update(cultivos=[]), "al menos un"),
    (lambda d: d.update(version=2), "version"),
    (lambda d: d.update(bomba=None), "objeto"),
])
def test_finca_invalida(cambio, mensaje):
    d = leer(RUTA_FINCA)
    cambio(d)
    with pytest.raises(datos.ErrorDatos, match=mensaje):
        datos.finca_desde_dict(d)


@pytest.mark.parametrize("cambio, mensaje", [
    (lambda d: d.update(finca_id="otra"), "finca_id"),
    (lambda d: d["humedad_inicial"].pop("P6"), "falta"),
    (lambda d: d["humedad_inicial"].update(P7=10), "desconocido"),
    (lambda d: d["humedad_inicial"].update(P1=101), "entre 0 y 100"),
    (lambda d: d["clima"]["temperatura_c"].pop(), "24 valores"),
    (lambda d: d["clima"]["prob_lluvia"].__setitem__(3, 1.5), r"prob_lluvia\[3\]"),
    (lambda d: d["clima"]["lluvia_mm"].__setitem__(0, -1), r"lluvia_mm\[0\]"),
])
def test_dia_invalido(finca, cambio, mensaje):
    d = leer(RUTA_DIA)
    cambio(d)
    with pytest.raises(datos.ErrorDatos, match=mensaje):
        datos.dia_desde_dict(d, finca)


def test_informa_todos_los_errores():
    d = leer(RUTA_FINCA)
    d["parcelas"][0]["area_m2"] = 0
    d["parcelas"][1]["caudal_lpm"] = -1
    with pytest.raises(datos.ErrorDatos) as error:
        datos.finca_desde_dict(d)
    assert len(error.value.errores) == 2


@pytest.mark.parametrize("contenido, mensaje", [
    (b'{"id": 1, "id": 2}', "repetida"),
    (b'{"x": NaN}', "no permitido"),
    (b'{', "no es un JSON"),
    ('{"x": "Maíz"}'.encode("cp1252"), "UTF-8"),
])
def test_archivo_defectuoso(tmp_path, contenido, mensaje):
    ruta = tmp_path / "malo.json"
    ruta.write_bytes(contenido)
    with pytest.raises(datos.ErrorDatos, match=mensaje):
        datos.cargar_finca(ruta)


def test_archivo_inexistente(tmp_path):
    with pytest.raises(datos.ErrorDatos, match="No se pudo leer"):
        datos.cargar_finca(tmp_path / "no_existe.json")


def test_acepta_utf8_con_bom(tmp_path, finca):
    ruta = tmp_path / "bom.json"
    ruta.write_bytes(b"\xef\xbb\xbf" + RUTA_FINCA.read_bytes())
    assert datos.cargar_finca(ruta) == finca


def test_guardar_y_volver_a_cargar(tmp_path, finca):
    dia = datos.cargar_dia(RUTA_DIA, finca)
    datos.guardar_finca(finca, tmp_path / "finca.json")
    datos.guardar_dia(dia, finca, tmp_path / "dia.json")
    assert datos.cargar_finca(tmp_path / "finca.json") == finca
    assert datos.cargar_dia(tmp_path / "dia.json", finca) == dia


def test_no_guarda_datos_invalidos(tmp_path, finca):
    dia = datos.cargar_dia(RUTA_DIA, finca)
    dia.humedad_inicial["P1"] = 200
    ruta = tmp_path / "dia.json"
    ruta.write_text("original", encoding="utf-8")
    with pytest.raises(datos.ErrorDatos):
        datos.guardar_dia(dia, finca, ruta)
    assert ruta.read_text(encoding="utf-8") == "original"


def test_pesos():
    datos.validar_pesos(0.4, 0.3, 0.3)
    with pytest.raises(datos.ErrorDatos, match="sumar 1"):
        datos.validar_pesos(0.5, 0.3, 0.3)
    with pytest.raises(datos.ErrorDatos, match="0 o más"):
        datos.validar_pesos(1.2, -0.2, 0.0)


def test_advertencia_por_presion():
    d = leer(RUTA_FINCA)
    d["parcelas"][0]["distancia_m"] = 2000
    assert any(a.startswith("P1") for a in datos.advertencias(datos.finca_desde_dict(d)))


@pytest.mark.parametrize("seccion, campo", [("parcelas", "id"), ("cultivos", "nombre")])
def test_rechaza_espacios_sobrantes(seccion, campo):
    d = leer(RUTA_FINCA)
    d[seccion][0][campo] += " "
    with pytest.raises(datos.ErrorDatos, match="espacios"):
        datos.finca_desde_dict(d)


@pytest.mark.parametrize("contenido", ['{"x": ' + "9" * 5000 + "}", "[" * 100_000],
                         ids=["numero_enorme", "anidamiento_enorme"])
def test_json_desmesurado(tmp_path, contenido):
    ruta = tmp_path / "enorme.json"
    ruta.write_text(contenido, encoding="utf-8")
    with pytest.raises(datos.ErrorDatos):
        datos.cargar_finca(ruta)


def test_guardar_en_ruta_invalida(tmp_path, finca):
    with pytest.raises(datos.ErrorDatos, match="No se pudo guardar"):
        datos.guardar_finca(finca, tmp_path / "no_existe" / "finca.json")


def test_guardado_interrumpido_conserva_el_original(tmp_path, finca, monkeypatch):
    ruta = tmp_path / "finca.json"
    ruta.write_text("original", encoding="utf-8")

    def fallar(*args, **kwargs):
        raise OSError(28, "No queda espacio")

    monkeypatch.setattr(datos.json, "dump", fallar)
    with pytest.raises(datos.ErrorDatos, match="No se pudo guardar"):
        datos.guardar_finca(finca, ruta)
    assert ruta.read_text(encoding="utf-8") == "original"
    assert list(tmp_path.iterdir()) == [ruta]  # sin temporales sobrantes
