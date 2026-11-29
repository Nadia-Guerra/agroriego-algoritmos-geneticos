"""Pruebas de la interfaz (sin mostrar ventanas)."""

import json
import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest
from PySide6.QtWidgets import QApplication, QTableWidgetItem

from src import datos, graficas, ui
from src import genetico as gen

CORTA = gen.Config(poblacion=12, max_generaciones=4, paciencia=4)


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def ventana(app, monkeypatch):
    errores = []
    monkeypatch.setattr(ui.VentanaPrincipal, "mostrar_error",
                        lambda self, titulo, error: errores.append((titulo, str(error))))
    v = ui.VentanaPrincipal(config=CORTA)
    v.errores = errores
    yield v
    v.close()


def esperar(ventana, segundos=60):
    """Atiende eventos hasta que la ventana cierre el hilo de optimización."""
    limite = time.monotonic() + segundos
    while ventana.hilo is not None:
        assert time.monotonic() < limite, "la optimización no terminó"
        QApplication.processEvents()
        time.sleep(0.005)


def optimizar(ventana):
    ventana.optimizar()
    assert ventana.hilo is not None, ventana.errores
    esperar(ventana)


def celda(tabla, fila, columna, texto):
    tabla.setItem(fila, columna, QTableWidgetItem(texto))


def test_abre_con_la_finca_de_prueba(ventana):
    finca = ventana.leer_finca()
    assert finca == datos.cargar_finca(ui.ESCENARIOS / "finca_prueba.json")
    assert ventana.leer_dia(finca) == datos.cargar_dia(ui.ESCENARIOS / "dia_normal.json", finca)
    assert ventana.errores == []


def test_dato_invalido_no_optimiza(ventana):
    celda(ventana.tabla_parcelas, 0, 2, "abc")
    ventana.optimizar()
    assert ventana.hilo is None
    assert "area_m2" in ventana.errores[-1][1]


def test_pesos_que_no_suman_uno(ventana):
    ventana.pesos[0].setValue(0.9)
    ventana.optimizar()
    assert ventana.hilo is None and "sumar 1" in ventana.errores[-1][1]


def test_acepta_coma_decimal(ventana):
    celda(ventana.tabla_parcelas, 0, 2, "800,5")
    assert ventana.leer_finca().parcelas[0].area_m2 == 800.5


def test_parcela_nueva_pide_humedad(ventana):
    t = ventana.tabla_parcelas
    t.insertRow(t.rowCount())
    for j, valor in enumerate(("P7", "Tomate", "500", "20", "100")):
        celda(t, t.rowCount() - 1, j, valor)
    finca = ventana.leer_finca()
    with pytest.raises(datos.ErrorDatos, match="P7"):
        ventana.leer_dia(finca)
    celda(ventana.tabla_humedad, 6, 1, "40")
    assert ventana.leer_dia(finca).humedad_inicial["P7"] == 40


def test_otra_finca_no_reutiliza_la_humedad(ventana, tmp_path):
    otra = datos.finca_a_dict(ventana.leer_finca())
    otra["id"] = "otra"
    ruta = tmp_path / "otra.json"
    ruta.write_text(json.dumps(otra), encoding="utf-8")
    ventana.cargar_finca(ruta)
    assert all(ui.texto_celda(ventana.tabla_humedad, i, 1) == "" for i in range(6))


def test_optimiza_muestra_y_exporta(ventana, tmp_path):
    optimizar(ventana)
    r = ventana.resultado
    assert r is not None and ventana.errores == []
    assert ventana.tabla_top.rowCount() == len(r.top)
    assert ventana.tabla_cronograma.rowCount() == 6
    assert len(ventana.figura_tiempo.axes) == 2
    assert len(ventana.figura_evolucion.axes) == 2
    assert ventana.boton_optimizar.isEnabled() and ventana.pestanas.currentIndex() == 3
    ventana.tabla_top.selectRow(len(r.top) - 1)

    ruta = tmp_path / "resultados.json"
    ventana.guardar_resultados(ruta)
    exportado = json.loads(ruta.read_text(encoding="utf-8"))
    assert exportado["semilla_inicial"] == 0 and exportado["pesos"] == [0.6, 0.2, 0.2]
    assert len(exportado["opciones"]) == len(r.top)


def test_cancelar(ventana):
    ventana.optimizar()
    ventana.cancelar()
    esperar(ventana)
    assert ventana.resultado.motivo == "cancelado"
    assert ventana.boton_optimizar.isEnabled()


def test_tramos_cruzando_medianoche():
    abierta = np.zeros(1440, bool)
    abierta[:30] = abierta[1410:] = True
    assert graficas.tramos(abierta) == [(0.0, 0.5), (23.5, 0.5)]


def test_indicador_de_la_suma_de_pesos(ventana):
    assert ventana.suma.property("correcta") == "true"
    ventana.pesos[0].setValue(0.9)
    assert ventana.suma.property("correcta") == "false" and "1.30" in ventana.suma.text()
    ventana.restablecer_pesos()
    assert ventana.suma.property("correcta") == "true"


def test_la_lista_de_cultivos_sale_del_catalogo(ventana):
    lista = ventana.tabla_parcelas.itemDelegateForColumn(1)
    assert lista.nombres() == ["Tomate", "Maíz", "Chile"]


def test_resultados_vacios_hasta_optimizar(ventana):
    assert not ventana.vacio.isHidden() and ventana.contenido.isHidden()
    optimizar(ventana)
    assert ventana.vacio.isHidden() and not ventana.contenido.isHidden()
    assert ventana.indicadores["agua"].text().endswith(" L")
