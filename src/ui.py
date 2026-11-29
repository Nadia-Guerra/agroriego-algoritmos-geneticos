"""Interfaz gráfica (PySide6).

Solo presenta y recoge datos: la validación está en ``datos`` y los cálculos
en ``simulador`` y ``genetico``.
"""

import json
import sys
from dataclasses import asdict
from pathlib import Path

import matplotlib

matplotlib.use("QtAgg")

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QDoubleSpinBox, QFileDialog,
    QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMainWindow, QMessageBox, QProgressBar, QPushButton, QSpinBox, QSplitter,
    QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from src import datos, graficas
from src import genetico as gen
from src import simulador as sim

ESCENARIOS = Path(__file__).resolve().parents[1] / "escenarios"
FILTRO_JSON = "JSON (*.json)"
FRANJAS = ("0-6 h", "6-9 h", "9-11 h", "11-16 h", "16-19 h", "19-24 h")

CAMPOS_BOMBA = (("presion_max_bar", "Presión máxima (bar)"),
                ("capacidad_lpm", "Capacidad máxima (L/min)"))
CAMPOS_RED = (("coef_flujo", "Pérdida por flujo (bar/(L/min)²)"),
              ("coef_distancia", "Pérdida por distancia (bar/m)"),
              ("presion_min_bar", "Presión mínima (bar)"))
COLUMNAS_CULTIVO = (("nombre", "Cultivo"), ("humedad_min", "Humedad mínima (%)"),
                    ("consumo_diario_puntos", "Consumo diario (puntos)"))
COLUMNAS_PARCELA = (("id", "Parcela"), ("cultivo", "Cultivo"), ("area_m2", "Área (m²)"),
                    ("caudal_lpm", "Caudal (L/min)"), ("distancia_m", "Distancia (m)"))
COLUMNAS_CLIMA = (("temperatura_c", "Temperatura (°C)"),
                  ("prob_lluvia", "Probabilidad de lluvia (0-1)"),
                  ("lluvia_mm", "Lluvia esperada (mm)"))


def a_numero(texto):
    """Convierte lo escrito en una celda; si no es número lo deja como texto
    para que ``datos`` explique el error."""
    limpio = texto.strip().replace(",", ".")
    for tipo in (int, float):
        try:
            return tipo(limpio)
        except ValueError:
            pass
    return texto


def hora(minuto):
    minuto %= sim.MINUTOS
    return f"{minuto // 60:02d}:{minuto % 60:02d}"


def tabla(columnas, editable=True):
    t = QTableWidget(0, len(columnas))
    t.setHorizontalHeaderLabels(columnas)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    if not editable:
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    return t


def poner_fila(t, fila, valores):
    for columna, valor in enumerate(valores):
        t.setItem(fila, columna, QTableWidgetItem(str(valor)))


def llenar(t, filas):
    t.setRowCount(len(filas))
    for i, valores in enumerate(filas):
        poner_fila(t, i, valores)


def texto_celda(t, fila, columna):
    celda = t.item(fila, columna)
    return celda.text() if celda else ""


def boton(texto, accion):
    b = QPushButton(texto)
    b.clicked.connect(accion)
    return b


def en_fila(*widgets):
    fila = QHBoxLayout()
    for w in widgets:
        fila.addWidget(w)
    fila.addStretch()
    return fila


def lienzo():
    figura = Figure(layout="constrained")
    canvas = FigureCanvasQTAgg(figura)
    contenedor = QWidget()
    caja = QVBoxLayout(contenedor)
    caja.setContentsMargins(0, 0, 0, 0)
    caja.addWidget(NavigationToolbar2QT(canvas, contenedor))
    caja.addWidget(canvas)
    return figura, canvas, contenedor


class Trabajador(QObject):
    """Ejecuta el algoritmo en otro hilo para no congelar la ventana."""

    progreso = Signal(int, int, float)  # ejecución, generación, mejor aptitud
    terminado = Signal(object)
    fallo = Signal(str)

    def __init__(self, finca, dia, config, pesos, semilla, ejecuciones):
        super().__init__()
        self.argumentos = (finca, dia, config, pesos, semilla)
        self.ejecuciones = ejecuciones
        self.cancelar = False

    def ejecutar(self):
        def avanzar(ejecucion, generacion, mejor, _promedio):
            self.progreso.emit(ejecucion, generacion, mejor)
            return not self.cancelar

        try:
            resultado = gen.optimizar_varias(
                *self.argumentos, ejecuciones=self.ejecuciones, al_avanzar=avanzar)
        except Exception as error:  # se muestra al usuario en vez de perderse en el hilo
            self.fallo.emit(f"{type(error).__name__}: {error}")
        else:
            self.terminado.emit(resultado)


class VentanaPrincipal(QMainWindow):
    def __init__(self, config=gen.Config()):
        super().__init__()
        self.config = config
        self.finca_id = ""
        self.hilo = None
        self.trabajador = None
        self.calculo = None  # (finca, dia, pesos, semilla, ejecuciones) en curso
        self.resultado = None
        self.entrada_resultado = None

        self.setWindowTitle("AgroRiego")
        self.resize(1150, 800)
        self.pestanas = QTabWidget()
        self.pestanas.addTab(self._pestana_finca(), "Finca")
        self.pestanas.addTab(self._pestana_dia(), "Día")
        self.pestanas.addTab(self._pestana_optimizacion(), "Optimización")
        self.pestanas.addTab(self._pestana_resultados(), "Resultados")
        self.pestanas.currentChanged.connect(lambda _: self.sincronizar_parcelas())
        self.setCentralWidget(self.pestanas)

        try:  # la aplicación abre con la finca y el día de prueba
            self.cargar_finca(ESCENARIOS / "finca_prueba.json")
            self.cargar_dia(ESCENARIOS / "dia_normal.json")
        except datos.ErrorDatos as error:
            self.mostrar_error("No se pudo cargar la finca de prueba", error)

    # --- Construcción de pestañas ------------------------------------------

    def _pestana_finca(self):
        pagina = QWidget()
        caja = QVBoxLayout(pagina)
        caja.addLayout(en_fila(boton("Abrir finca…", self.abrir_finca),
                               boton("Guardar finca…", self.guardar_finca)))

        general = QFormLayout()
        self.campo_id = QLineEdit()
        self.campo_nombre_finca = QLineEdit()
        general.addRow("Identificador", self.campo_id)
        general.addRow("Nombre", self.campo_nombre_finca)
        self.campos = {}
        for clave, etiqueta in CAMPOS_BOMBA + CAMPOS_RED:
            self.campos[clave] = QLineEdit()
            general.addRow(etiqueta, self.campos[clave])
        caja.addLayout(general)

        self.tabla_cultivos = tabla([e for _, e in COLUMNAS_CULTIVO])
        self.tabla_parcelas = tabla([e for _, e in COLUMNAS_PARCELA])
        for titulo, t, peso in (("Cultivos", self.tabla_cultivos, 2),
                                ("Parcelas", self.tabla_parcelas, 3)):
            grupo = QGroupBox(titulo)
            interior = QVBoxLayout(grupo)
            interior.addWidget(t)
            interior.addLayout(en_fila(
                boton("Agregar fila", lambda _=False, t=t: t.insertRow(t.rowCount())),
                boton("Quitar fila seleccionada",
                      lambda _=False, t=t: t.removeRow(t.currentRow()))))
            caja.addWidget(grupo, peso)
        return pagina

    def _pestana_dia(self):
        pagina = QWidget()
        caja = QVBoxLayout(pagina)
        caja.addLayout(en_fila(boton("Abrir día…", self.abrir_dia),
                               boton("Guardar día…", self.guardar_dia)))
        self.campo_nombre_dia = QLineEdit()
        formulario = QFormLayout()
        formulario.addRow("Nombre", self.campo_nombre_dia)
        caja.addLayout(formulario)

        self.tabla_humedad = tabla(["Parcela", "Humedad inicial (%)"])
        self.tabla_clima = tabla([e for _, e in COLUMNAS_CLIMA])
        self.tabla_clima.setRowCount(datos.HORAS)
        self.tabla_clima.setVerticalHeaderLabels(
            [f"{h:02d}:00" for h in range(datos.HORAS)])
        divisor = QSplitter(Qt.Orientation.Horizontal)
        divisor.addWidget(self.tabla_humedad)
        divisor.addWidget(self.tabla_clima)
        divisor.setSizes([350, 750])
        caja.addWidget(divisor, 1)  # las tablas ocupan todo el alto libre
        return pagina

    def _pestana_optimizacion(self):
        pagina = QWidget()
        caja = QVBoxLayout(pagina)
        formulario = QFormLayout()
        self.pesos = []
        for nombre, valor in zip(("Peso del estrés hídrico", "Peso de la evaporación",
                                  "Peso de la estabilidad"), sim.PESOS_POR_DEFECTO):
            campo = QDoubleSpinBox()
            campo.setRange(0, 1)
            campo.setDecimals(2)
            campo.setSingleStep(0.05)
            campo.setValue(valor)
            self.pesos.append(campo)
            formulario.addRow(nombre, campo)
        self.campo_semilla = QSpinBox()
        self.campo_semilla.setRange(0, 1_000_000)
        formulario.addRow("Semilla", self.campo_semilla)
        self.campo_ejecuciones = QComboBox()
        self.campo_ejecuciones.addItem("1 (más rápido)", 1)
        self.campo_ejecuciones.addItem("5 (conserva la mejor)", 5)
        formulario.addRow("Ejecuciones", self.campo_ejecuciones)
        caja.addLayout(formulario)

        self.boton_optimizar = boton("Optimizar", self.optimizar)
        self.boton_cancelar = boton("Cancelar", self.cancelar)
        self.boton_cancelar.setEnabled(False)
        caja.addLayout(en_fila(self.boton_optimizar, self.boton_cancelar))
        self.barra = QProgressBar()
        self.barra.setValue(0)
        caja.addWidget(self.barra)
        self.estado = QLabel("Listo.")
        self.estado.setWordWrap(True)
        caja.addWidget(self.estado)
        caja.addStretch()
        return pagina

    def _pestana_resultados(self):
        pagina = QWidget()
        caja = QVBoxLayout(pagina)
        self.resumen = QLabel("Todavía no hay resultados.")
        self.resumen.setWordWrap(True)
        self.boton_exportar = boton("Exportar resultados…", self.exportar)
        self.boton_exportar.setEnabled(False)
        caja.addWidget(self.resumen)
        caja.addLayout(en_fila(self.boton_exportar))

        self.tabla_top = tabla(["Opción", "Aptitud", "Estrés", "Evaporación",
                                "Estabilidad", "Agua (L)"], editable=False)
        self.tabla_top.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabla_top.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabla_top.itemSelectionChanged.connect(self.mostrar_opcion)
        self.tabla_top.setMaximumHeight(130)
        self.tabla_top.verticalHeader().setVisible(False)
        caja.addWidget(self.tabla_top)

        detalle = QTabWidget()
        cronograma = QWidget()
        interior = QVBoxLayout(cronograma)
        self.tabla_cronograma = tabla(["Parcela", "Inicio", "Fin", "Duración (min)"],
                                      editable=False)
        self.tabla_potencias = tabla(list(FRANJAS), editable=False)
        self.tabla_potencias.setMaximumHeight(70)
        interior.addWidget(self.tabla_cronograma)
        interior.addWidget(QLabel("Potencia de la bomba por franja"))
        interior.addWidget(self.tabla_potencias)
        detalle.addTab(cronograma, "Cronograma")
        self.figura_tiempo, self.canvas_tiempo, w1 = lienzo()
        detalle.addTab(w1, "Línea de tiempo")
        self.figura_evolucion, self.canvas_evolucion, w2 = lienzo()
        detalle.addTab(w2, "Evolución de la aptitud")
        self.detalle = detalle
        caja.addWidget(detalle)
        return pagina

    # --- Mensajes -----------------------------------------------------------

    def mostrar_error(self, titulo, error):
        lineas = getattr(error, "errores", [str(error)])
        if len(lineas) > 15:
            lineas = lineas[:15] + [f"… y {len(lineas) - 15} más"]
        QMessageBox.warning(self, titulo, "\n".join(lineas))

    # --- Finca --------------------------------------------------------------

    def cargar_finca(self, ruta):
        finca = datos.cargar_finca(ruta)
        otra = finca.id != self.finca_id
        self.finca_id = finca.id
        d = datos.finca_a_dict(finca)
        self.campo_id.setText(d["id"])
        self.campo_nombre_finca.setText(d["nombre"])
        for seccion, campos in (("bomba", CAMPOS_BOMBA), ("red", CAMPOS_RED)):
            for clave, _ in campos:
                self.campos[clave].setText(str(d[seccion][clave]))
        llenar(self.tabla_cultivos,
               [[c[k] for k, _ in COLUMNAS_CULTIVO] for c in d["cultivos"]])
        llenar(self.tabla_parcelas,
               [[p[k] for k, _ in COLUMNAS_PARCELA] for p in d["parcelas"]])
        if otra:  # la humedad de otra finca no debe reutilizarse sin avisar
            self.tabla_humedad.setRowCount(0)
        self.sincronizar_parcelas()

    def leer_finca(self):
        def filas(t, columnas, textos):
            return [{clave: (texto_celda(t, i, j) if clave in textos
                             else a_numero(texto_celda(t, i, j)))
                     for j, (clave, _) in enumerate(columnas)}
                    for i in range(t.rowCount())]

        def seccion(campos):
            return {k: a_numero(self.campos[k].text()) for k, _ in campos}

        return datos.finca_desde_dict({
            "version": datos.VERSION,
            "id": self.campo_id.text(),
            "nombre": self.campo_nombre_finca.text(),
            "bomba": seccion(CAMPOS_BOMBA),
            "red": seccion(CAMPOS_RED),
            "cultivos": filas(self.tabla_cultivos, COLUMNAS_CULTIVO, {"nombre"}),
            "parcelas": filas(self.tabla_parcelas, COLUMNAS_PARCELA, {"id", "cultivo"}),
        })

    def abrir_finca(self):
        ruta, _ = QFileDialog.getOpenFileName(self, "Abrir finca", str(ESCENARIOS), FILTRO_JSON)
        if ruta:
            anterior = self.finca_id
            try:
                self.cargar_finca(ruta)
            except datos.ErrorDatos as error:
                self.mostrar_error("No se pudo abrir la finca", error)
                return
            if self.finca_id != anterior:
                QMessageBox.information(
                    self, "Finca cargada",
                    "Es otra finca: abra o capture los datos del día en la pestaña Día.")

    def guardar_finca(self):
        try:
            finca = self.leer_finca()
            ruta, _ = QFileDialog.getSaveFileName(
                self, "Guardar finca", str(ESCENARIOS), FILTRO_JSON)
            if ruta:
                datos.guardar_finca(finca, ruta)
        except datos.ErrorDatos as error:
            self.mostrar_error("No se pudo guardar la finca", error)

    # --- Día ----------------------------------------------------------------

    def ids_parcelas(self):
        ids = [texto_celda(self.tabla_parcelas, i, 0)
               for i in range(self.tabla_parcelas.rowCount())]
        return [i for i in ids if i]

    def sincronizar_parcelas(self):
        """La tabla de humedad tiene una fila por parcela y conserva lo escrito."""
        actuales = {texto_celda(self.tabla_humedad, i, 0): texto_celda(self.tabla_humedad, i, 1)
                    for i in range(self.tabla_humedad.rowCount())}
        llenar(self.tabla_humedad, [[i, actuales.get(i, "")] for i in self.ids_parcelas()])
        for fila in range(self.tabla_humedad.rowCount()):
            celda = self.tabla_humedad.item(fila, 0)
            celda.setFlags(celda.flags() & ~Qt.ItemFlag.ItemIsEditable)

    def cargar_dia(self, ruta):
        dia = datos.cargar_dia(ruta, self.leer_finca())
        self.campo_nombre_dia.setText(dia.nombre)
        llenar(self.tabla_humedad, [[i, dia.humedad_inicial[i]] for i in self.ids_parcelas()])
        self.sincronizar_parcelas()
        for columna, (clave, _) in enumerate(COLUMNAS_CLIMA):
            for fila, valor in enumerate(getattr(dia, clave)):
                self.tabla_clima.setItem(fila, columna, QTableWidgetItem(str(valor)))

    def leer_dia(self, finca):
        self.sincronizar_parcelas()
        humedad = {texto_celda(self.tabla_humedad, i, 0):
                   a_numero(texto_celda(self.tabla_humedad, i, 1))
                   for i in range(self.tabla_humedad.rowCount())}
        clima = {clave: [a_numero(texto_celda(self.tabla_clima, h, j))
                         for h in range(datos.HORAS)]
                 for j, (clave, _) in enumerate(COLUMNAS_CLIMA)}
        return datos.dia_desde_dict({
            "version": datos.VERSION, "finca_id": finca.id,
            "nombre": self.campo_nombre_dia.text(),
            "humedad_inicial": humedad, "clima": clima,
        }, finca)

    def abrir_dia(self):
        ruta, _ = QFileDialog.getOpenFileName(self, "Abrir día", str(ESCENARIOS), FILTRO_JSON)
        if ruta:
            try:
                self.cargar_dia(ruta)
            except datos.ErrorDatos as error:
                self.mostrar_error("No se pudo abrir el día", error)

    def guardar_dia(self):
        try:
            finca = self.leer_finca()
            dia = self.leer_dia(finca)
            ruta, _ = QFileDialog.getSaveFileName(
                self, "Guardar día", str(ESCENARIOS), FILTRO_JSON)
            if ruta:
                datos.guardar_dia(dia, finca, ruta)
        except datos.ErrorDatos as error:
            self.mostrar_error("No se pudo guardar el día", error)

    # --- Optimización -------------------------------------------------------

    def leer_entrada(self):
        finca = self.leer_finca()
        dia = self.leer_dia(finca)
        pesos = tuple(round(c.value(), 2) for c in self.pesos)
        datos.validar_pesos(*pesos)
        return (finca, dia, pesos, self.campo_semilla.value(),
                self.campo_ejecuciones.currentData())

    def optimizar(self):
        if self.hilo is not None:
            return
        try:
            self.calculo = self.leer_entrada()
        except datos.ErrorDatos as error:
            self.mostrar_error("Corrija los datos antes de optimizar", error)
            return
        finca, dia, pesos, semilla, ejecuciones = self.calculo

        self.boton_optimizar.setEnabled(False)
        self.boton_cancelar.setEnabled(True)
        self.barra.setRange(0, ejecuciones * (self.config.max_generaciones + 1))
        self.barra.setValue(0)
        self.avisos = datos.advertencias(finca)
        self.estado.setText("\n".join(["Optimizando…", *self.avisos]))

        self.hilo = QThread(self)
        self.trabajador = Trabajador(finca, dia, self.config, pesos, semilla, ejecuciones)
        self.trabajador.moveToThread(self.hilo)
        self.hilo.started.connect(self.trabajador.ejecutar)
        self.trabajador.progreso.connect(self.al_progresar)
        self.trabajador.terminado.connect(self.al_terminar)
        self.trabajador.fallo.connect(self.al_fallar)
        self.hilo.start()

    def cancelar(self):
        if self.trabajador is not None:
            self.trabajador.cancelar = True
            self.boton_cancelar.setEnabled(False)

    def al_progresar(self, ejecucion, generacion, mejor):
        total = self.calculo[4]
        self.barra.setValue(ejecucion * (self.config.max_generaciones + 1) + generacion + 1)
        self.estado.setText("\n".join([
            f"Ejecución {ejecucion + 1} de {total}, generación {generacion}, "
            f"mejor aptitud {mejor:.5f}", *self.avisos]))

    def _cerrar_hilo(self):
        if self.hilo is not None:
            self.hilo.quit()
            self.hilo.wait()
            self.hilo = None
        self.trabajador = None
        self.boton_optimizar.setEnabled(True)
        self.boton_cancelar.setEnabled(False)

    def al_fallar(self, mensaje):
        self._cerrar_hilo()
        self.estado.setText("La optimización falló.")
        self.mostrar_error("Error al optimizar", RuntimeError(mensaje))

    def al_terminar(self, resultado):
        self._cerrar_hilo()
        cancelado = resultado.motivo == "cancelado"
        if not cancelado:
            self.barra.setValue(self.barra.maximum())
        self.estado.setText("\n".join([
            "Cancelado: se muestra lo mejor encontrado hasta ese momento."
            if cancelado else "Terminado.", *self.avisos]))
        self.mostrar_resultados(resultado, self.calculo)
        self.pestanas.setCurrentIndex(3)

    # --- Resultados ---------------------------------------------------------

    def simular(self, solucion):
        finca, dia, pesos = self.entrada_resultado[:3]
        i = solucion.individuo
        return sim.evaluar(finca, dia, i.inicios, i.duraciones, i.potencias, pesos,
                           con_series=True)

    def mostrar_resultados(self, resultado, entrada):
        self.resultado, self.entrada_resultado = resultado, entrada
        finca, dia, pesos, semilla, ejecuciones = entrada
        texto = (f"Finca: {finca.nombre} · Día: {dia.nombre} · Pesos: "
                 f"{pesos[0]:g} / {pesos[1]:g} / {pesos[2]:g} · Semilla inicial: {semilla} · "
                 f"Ejecuciones: {ejecuciones} · Mejor con semilla {resultado.semilla} "
                 f"({resultado.generaciones} generaciones)")
        if len(resultado.top) < 3:
            texto += f"\nSolo hay {len(resultado.top)} cronograma(s) distinto(s)."
        texto += "\nLos datos mostrados son los usados al optimizar."
        self.resumen.setText(texto)

        filas = []
        for n, solucion in enumerate(resultado.top, 1):
            r = self.simular(solucion)
            filas.append([n, f"{r.aptitud:.5f}", f"{r.estres:.5f}", f"{r.evaporacion:.4f}",
                          f"{r.estabilidad:.4f}", f"{r.series.caudal_real.sum():,.0f}".replace(",", " ")])
        llenar(self.tabla_top, filas)
        graficas.evolucion(self.figura_evolucion, resultado.historial_mejor,
                           resultado.historial_promedio)
        self.canvas_evolucion.draw_idle()
        self.boton_exportar.setEnabled(True)
        self.tabla_top.selectRow(0)
        self.mostrar_opcion()

    def mostrar_opcion(self):
        fila = self.tabla_top.currentRow()
        if self.resultado is None or not 0 <= fila < len(self.resultado.top):
            return
        solucion = self.resultado.top[fila]
        finca = self.entrada_resultado[0]
        i = solucion.individuo
        ids = [p.id for p in finca.parcelas]
        llenar(self.tabla_cronograma, [
            [ident, hora(int(a)), hora(int(a + d)), int(d)] if d else [ident, "—", "—", 0]
            for ident, a, d in zip(ids, i.inicios, i.duraciones)])
        self.tabla_potencias.setRowCount(1)
        poner_fila(self.tabla_potencias, 0, [f"{p:.2f}" for p in i.potencias])
        graficas.linea_de_tiempo(self.figura_tiempo, ids, self.simular(solucion).series)
        self.canvas_tiempo.draw_idle()

    def resultados_a_dict(self):
        finca, dia, pesos, semilla, ejecuciones = self.entrada_resultado
        r = self.resultado
        opciones = []
        for s in r.top:
            m = self.simular(s)
            i = s.individuo
            opciones.append({
                "aptitud": m.aptitud, "estres": m.estres, "evaporacion": m.evaporacion,
                "estabilidad": m.estabilidad, "agua_litros": float(m.series.caudal_real.sum()),
                "inicios": i.inicios.tolist(), "duraciones": i.duraciones.tolist(),
                "potencias": i.potencias.tolist(),
            })
        return {
            "finca": datos.finca_a_dict(finca), "dia": datos.dia_a_dict(dia),
            "pesos": list(pesos), "semilla_inicial": semilla, "ejecuciones": ejecuciones,
            "semilla_de_la_mejor": r.semilla, "configuracion": asdict(self.config),
            "motivo": r.motivo, "generaciones": r.generaciones, "opciones": opciones,
            "historial_mejor": list(r.historial_mejor),
            "historial_promedio": list(r.historial_promedio),
        }

    def guardar_resultados(self, ruta):
        Path(ruta).write_text(
            json.dumps(self.resultados_a_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8")

    def exportar(self):
        ruta, _ = QFileDialog.getSaveFileName(self, "Exportar resultados", "", FILTRO_JSON)
        if ruta:
            try:
                self.guardar_resultados(ruta)
            except OSError as error:
                self.mostrar_error("No se pudo exportar", error)

    def closeEvent(self, evento):
        self.cancelar()
        if self.hilo is not None:
            self.hilo.quit()
            self.hilo.wait()
        super().closeEvent(evento)


def iniciar():
    app = QApplication.instance() or QApplication(sys.argv)
    ventana = VentanaPrincipal()
    ventana.show()
    return app.exec()
