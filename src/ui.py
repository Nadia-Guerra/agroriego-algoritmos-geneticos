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
    QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QProgressBar, QPushButton, QScrollArea, QSpinBox,
    QStyledItemDelegate, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout,
    QWidget,
)

from src import datos, estilo, graficas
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

AYUDAS = {
    "presion_max_bar": "Presión que entrega la bomba al 100 % de potencia. Mayor que 0.",
    "capacidad_lpm": "Litros por minuto que la bomba puede mover a la vez. Mayor que 0.",
    "coef_flujo": "Cuánta presión se pierde cuando varias válvulas comparten la red.",
    "coef_distancia": "Presión que se pierde por cada metro de tubería.",
    "presion_min_bar": "Presión que necesita una parcela para regarse bien. Mayor que 0.",
    "nombre": "Nombre del cultivo, sin repetir.",
    "humedad_min": "Por debajo de este valor el cultivo sufre estrés. Entre 0 y 100.",
    "consumo_diario_puntos": "Puntos de humedad que gasta al día (1 punto = 1 mm).",
    "id": "Identificador corto y único, por ejemplo P1.",
    "cultivo": "Haz doble clic para elegir un cultivo del catálogo.",
    "area_m2": "Superficie de la parcela en metros cuadrados.",
    "caudal_lpm": "Litros por minuto que entrega su válvula.",
    "distancia_m": "Metros de tubería desde la bomba.",
    "temperatura_c": "Temperatura pronosticada para cada hora.",
    "prob_lluvia": "De 0 (no lloverá) a 1 (seguro que llueve).",
    "lluvia_mm": "Milímetros de lluvia esperados en esa hora.",
}
PESOS_UI = (
    ("💧 Estrés hídrico", "Que ningún cultivo se quede seco."),
    ("☀️ Evaporación", "Regar en horas con menos pérdidas por calor."),
    ("🔧 Estabilidad de la presión", "Presión suficiente y sin cambios bruscos."),
)
INDICADORES = (
    ("aptitud", "Aptitud", "Calificación total. Menor es mejor."),
    ("estres", "Estrés hídrico", "0 = ningún cultivo bajo su mínimo."),
    ("evaporacion", "Evaporación", "Parte del agua que se pierde."),
    ("estabilidad", "Estabilidad", "0 = presión suficiente y pareja."),
    ("agua", "Agua usada", "Litros del día (informativo)."),
)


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


def tabla(columnas, editable=True, claves=()):
    t = QTableWidget(0, len(columnas))
    t.setHorizontalHeaderLabels(columnas)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    t.setAlternatingRowColors(True)
    t.verticalHeader().setDefaultSectionSize(30)
    for i, clave in enumerate(claves):
        if clave in AYUDAS:
            t.horizontalHeaderItem(i).setToolTip(AYUDAS[clave])
    if not editable:
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    return t


def alto_para(t, filas):
    """Alto mínimo para ver ``filas`` filas sin desplazarse."""
    t.setMinimumHeight(40 + 30 * filas)


def etiqueta(texto, nombre_estilo=None):
    e = QLabel(texto)
    e.setWordWrap(True)
    if nombre_estilo:
        e.setObjectName(nombre_estilo)
    return e


def tarjeta(titulo=None, ayuda=None):
    """Recuadro blanco con título y explicación; devuelve (marco, disposición)."""
    marco = QFrame()
    marco.setObjectName("tarjeta")
    caja = QVBoxLayout(marco)
    caja.setContentsMargins(16, 14, 16, 14)
    caja.setSpacing(8)
    if titulo:
        caja.addWidget(etiqueta(titulo, "subtitulo"))
    if ayuda:
        caja.addWidget(etiqueta(ayuda, "ayuda"))
    return marco, caja


def pagina(titulo, instruccion):
    """Página con desplazamiento, encabezada por su título y qué hay que hacer."""
    contenido = QWidget()
    contenido.setObjectName("pagina")
    caja = QVBoxLayout(contenido)
    caja.setContentsMargins(22, 18, 22, 18)
    caja.setSpacing(14)
    caja.addWidget(etiqueta(titulo, "titulo"))
    caja.addWidget(etiqueta(instruccion, "nota"))
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(contenido)
    return area, caja


class ListaCultivos(QStyledItemDelegate):
    """Al editar la columna Cultivo ofrece los nombres del catálogo."""

    def __init__(self, tabla_cultivos, padre=None):
        super().__init__(padre)
        self.tabla_cultivos = tabla_cultivos

    def nombres(self):
        t = self.tabla_cultivos
        return [n for n in (texto_celda(t, i, 0) for i in range(t.rowCount())) if n]

    def createEditor(self, padre, opcion, indice):
        lista = QComboBox(padre)
        lista.addItems(self.nombres())
        return lista

    def setEditorData(self, editor, indice):
        editor.setCurrentText(indice.data() or "")

    def setModelData(self, editor, modelo, indice):
        if editor.currentText():
            modelo.setData(indice, editor.currentText())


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


def boton(texto, accion, tipo=None, ayuda=None):
    b = QPushButton(texto)
    b.clicked.connect(accion)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    if tipo:
        b.setObjectName(tipo)
    if ayuda:
        b.setToolTip(ayuda)
    return b


def en_fila(*widgets, al_final=False):
    fila = QHBoxLayout()
    if al_final:
        fila.addStretch()
    for w in widgets:
        fila.addWidget(w)
    if not al_final:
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

        estilo.aplicar(QApplication.instance())
        self.setWindowTitle("AgroRiego")
        self.resize(1200, 820)
        self.pestanas = QTabWidget()
        self.pestanas.addTab(self._pestana_finca(), "🌱  1. Mi finca")
        self.pestanas.addTab(self._pestana_dia(), "🌤️  2. El día")
        self.pestanas.addTab(self._pestana_optimizacion(), "⚙️  3. Optimizar")
        self.pestanas.addTab(self._pestana_resultados(), "📊  4. Resultados")
        self.pestanas.currentChanged.connect(lambda _: self.sincronizar_parcelas())

        encabezado = QFrame()
        encabezado.setObjectName("encabezado")
        titulos = QVBoxLayout(encabezado)
        titulos.setContentsMargins(22, 10, 22, 12)
        titulos.setSpacing(0)
        titulos.addWidget(etiqueta("💧 AgroRiego", "marca"))
        titulos.addWidget(etiqueta(
            "Planifica cuándo y cuánto regar cada parcela en las próximas 24 horas", "lema"))
        central = QWidget()
        caja = QVBoxLayout(central)
        caja.setContentsMargins(0, 0, 0, 0)
        caja.setSpacing(0)
        caja.addWidget(encabezado)
        caja.addWidget(self.pestanas)
        self.setCentralWidget(central)

        try:  # la aplicación abre con la finca y el día de prueba
            self.cargar_finca(ESCENARIOS / "finca_prueba.json")
            self.cargar_dia(ESCENARIOS / "dia_normal.json")
        except datos.ErrorDatos as error:
            self.mostrar_error("No se pudo cargar la finca de prueba", error)

    # --- Construcción de pestañas ------------------------------------------

    def _ir_a(self, indice):
        self.pestanas.setCurrentIndex(indice)

    def _pestana_finca(self):
        area, caja = pagina(
            "Describe tu finca",
            "Estos datos cambian poco: la bomba, la red, los cultivos y las parcelas. "
            "Ya está cargada una finca de ejemplo. Haz clic en un campo o doble clic en una "
            "celda para cambiarla; deja el cursor encima para ver qué significa.")
        caja.addLayout(en_fila(
            boton("📂 Abrir finca…", self.abrir_finca, ayuda="Cargar una finca guardada"),
            boton("💾 Guardar finca…", self.guardar_finca,
                  ayuda="Guardar estos datos en un archivo")))

        self.campo_id = QLineEdit()
        self.campo_nombre_finca = QLineEdit()
        self.campos = {}
        marco, interior = tarjeta("Datos generales")
        rejilla = QGridLayout()
        for columna, (texto, campo) in enumerate((
                ("Nombre de la finca", self.campo_nombre_finca),
                ("Identificador (sin espacios al inicio ni al final)", self.campo_id))):
            rejilla.addWidget(etiqueta(texto), 0, columna)
            rejilla.addWidget(campo, 1, columna)
        interior.addLayout(rejilla)
        caja.addWidget(marco)

        fila = QHBoxLayout()
        fila.setSpacing(14)
        for titulo, ayuda, campos in (
                ("Bomba", "La bomba principal que alimenta toda la red.", CAMPOS_BOMBA),
                ("Red de tuberías", "Cómo se pierde presión hasta las parcelas.", CAMPOS_RED)):
            marco, interior = tarjeta(titulo, ayuda)
            rejilla = QGridLayout()
            for i, (clave, texto) in enumerate(campos):
                campo = QLineEdit()
                campo.setToolTip(AYUDAS[clave])
                self.campos[clave] = campo
                rejilla.addWidget(etiqueta(texto), i, 0)
                rejilla.addWidget(campo, i, 1)
            interior.addLayout(rejilla)
            interior.addStretch()
            fila.addWidget(marco)
        caja.addLayout(fila)

        self.tabla_cultivos = tabla([e for _, e in COLUMNAS_CULTIVO],
                                    claves=[k for k, _ in COLUMNAS_CULTIVO])
        self.tabla_parcelas = tabla([e for _, e in COLUMNAS_PARCELA],
                                    claves=[k for k, _ in COLUMNAS_PARCELA])
        self.tabla_parcelas.setItemDelegateForColumn(
            1, ListaCultivos(self.tabla_cultivos, self))
        for titulo, ayuda, t, filas, agregar, quitar in (
                ("Cultivos", "Primero registra los cultivos que siembras.",
                 self.tabla_cultivos, 4, "➕ Agregar cultivo", "🗑 Quitar seleccionado"),
                ("Parcelas", "Cada parcela tiene una válvula. Su cultivo se elige de la lista.",
                 self.tabla_parcelas, 7, "➕ Agregar parcela", "🗑 Quitar seleccionada")):
            marco, interior = tarjeta(titulo, ayuda)
            alto_para(t, filas)
            interior.addWidget(t)
            interior.addLayout(en_fila(
                boton(agregar, lambda _=False, t=t: t.insertRow(t.rowCount())),
                boton(quitar, lambda _=False, t=t: t.removeRow(t.currentRow()), "peligro",
                      "Selecciona primero una fila")))
            caja.addWidget(marco)
        caja.addLayout(en_fila(boton("Siguiente: el día  →", lambda: self._ir_a(1), "principal"),
                               al_final=True))
        return area

    def _pestana_dia(self):
        area, caja = pagina(
            "¿Cómo está el campo hoy?",
            "Anota la humedad que marcan los sensores en cada parcela y el pronóstico del "
            "clima hora por hora. Estos datos cambian cada día.")
        caja.addLayout(en_fila(boton("📂 Abrir día…", self.abrir_dia),
                               boton("💾 Guardar día…", self.guardar_dia)))
        self.campo_nombre_dia = QLineEdit()
        marco, interior = tarjeta(
            "Nombre del día", "Para reconocerlo, por ejemplo «Lunes caluroso».")
        interior.addWidget(self.campo_nombre_dia)
        caja.addWidget(marco)

        self.tabla_humedad = tabla(["Parcela", "Humedad inicial (%)"])
        self.tabla_humedad.horizontalHeaderItem(1).setToolTip(
            "Lectura del sensor al inicio del día, entre 0 y 100.")
        self.tabla_clima = tabla([e for _, e in COLUMNAS_CLIMA],
                                 claves=[k for k, _ in COLUMNAS_CLIMA])
        self.tabla_clima.setRowCount(datos.HORAS)
        self.tabla_clima.setVerticalHeaderLabels(
            [f"{h:02d}:00" for h in range(datos.HORAS)])
        fila = QHBoxLayout()
        fila.setSpacing(14)
        for titulo, ayuda, t, ancho in (
                ("💧 Humedad del suelo", "Una fila por parcela.", self.tabla_humedad, 2),
                ("🌦 Pronóstico de 24 horas",
                 "Si no lloverá, deja 0 en las dos columnas de lluvia.", self.tabla_clima, 5)):
            marco, interior = tarjeta(titulo, ayuda)
            alto_para(t, 10)
            interior.addWidget(t)
            fila.addWidget(marco, ancho)
        caja.addLayout(fila, 1)
        caja.addLayout(en_fila(
            boton("←  Mi finca", lambda: self._ir_a(0)),
            boton("Siguiente: optimizar  →", lambda: self._ir_a(2), "principal"),
            al_final=True))
        return area

    def _pestana_optimizacion(self):
        area, caja = pagina(
            "Busca el mejor plan de riego",
            "Si es tu primera vez, deja todo como está y pulsa «Optimizar riego». "
            "El programa prueba miles de horarios y conserva los mejores; "
            "una búsqueda tarda alrededor de 20 segundos con la finca de ejemplo.")

        marco, interior = tarjeta(
            "¿Qué es más importante?",
            "Reparte la importancia entre los tres objetivos. Los tres números deben sumar 1.")
        rejilla = QGridLayout()
        self.pesos = []
        for i, ((nombre, ayuda), valor) in enumerate(zip(PESOS_UI, sim.PESOS_POR_DEFECTO)):
            campo = QDoubleSpinBox()
            campo.setRange(0, 1)
            campo.setDecimals(2)
            campo.setSingleStep(0.05)
            campo.setValue(valor)
            campo.setMinimumWidth(110)
            self.pesos.append(campo)
            titulo = etiqueta(nombre, "subtitulo")
            titulo.setWordWrap(False)
            rejilla.addWidget(titulo, i, 0)
            rejilla.addWidget(campo, i, 1)
            rejilla.addWidget(etiqueta(ayuda, "ayuda"), i, 2)
        rejilla.setColumnStretch(2, 1)
        interior.addLayout(rejilla)
        self.suma = etiqueta("", "suma")
        self.suma.setWordWrap(False)
        interior.addLayout(en_fila(
            self.suma, boton("↺ Valores recomendados", self.restablecer_pesos)))
        for campo in self.pesos:
            campo.valueChanged.connect(lambda _: self.actualizar_suma())
        caja.addWidget(marco)

        marco, interior = tarjeta("Opciones de la búsqueda")
        self.campo_semilla = QSpinBox()
        self.campo_semilla.setRange(0, 1_000_000)
        self.campo_semilla.setMinimumWidth(110)
        self.campo_ejecuciones = QComboBox()
        self.campo_ejecuciones.addItem("1 búsqueda (más rápido)", 1)
        self.campo_ejecuciones.addItem("5 búsquedas (conserva la mejor)", 5)
        rejilla = QGridLayout()
        for i, (nombre, campo, ayuda) in enumerate((
                ("Semilla", self.campo_semilla,
                 "Con los mismos datos y semilla sale el mismo plan. Cámbiala para probar otro."),
                ("Búsquedas", self.campo_ejecuciones,
                 "Cinco tardan unas cinco veces más y suelen dar un plan mejor."))):
            rejilla.addWidget(etiqueta(nombre, "subtitulo"), i, 0)
            rejilla.addWidget(campo, i, 1)
            rejilla.addWidget(etiqueta(ayuda, "ayuda"), i, 2)
        rejilla.setColumnStretch(2, 1)
        interior.addLayout(rejilla)
        caja.addWidget(marco)

        marco, interior = tarjeta("Ejecutar")
        self.boton_optimizar = boton("▶  Optimizar riego", self.optimizar, "principal")
        self.boton_cancelar = boton("■  Cancelar", self.cancelar, "peligro",
                                    "Detiene la búsqueda y muestra lo mejor hasta ahora")
        self.boton_cancelar.setEnabled(False)
        interior.addLayout(en_fila(self.boton_optimizar, self.boton_cancelar))
        self.barra = QProgressBar()
        self.barra.setValue(0)
        interior.addWidget(self.barra)
        self.estado = etiqueta("Listo para optimizar.")
        interior.addWidget(self.estado)
        caja.addWidget(marco)
        caja.addStretch()
        self.actualizar_suma()
        return area

    def actualizar_suma(self):
        total = round(sum(round(c.value(), 2) for c in self.pesos), 2)
        correcta = total == 1
        self.suma.setText(f"✔ Suman {total:.2f}" if correcta
                          else f"✖ Suman {total:.2f}: deben sumar 1.00")
        self.suma.setProperty("correcta", "true" if correcta else "false")
        self.suma.style().unpolish(self.suma)
        self.suma.style().polish(self.suma)

    def restablecer_pesos(self):
        for campo, valor in zip(self.pesos, sim.PESOS_POR_DEFECTO):
            campo.setValue(valor)

    def _pestana_resultados(self):
        area, caja = pagina(
            "Tu plan de riego",
            "Se muestran hasta tres planes distintos, del mejor al peor. Haz clic en una fila "
            "para ver sus horarios y gráficas. En todas las calificaciones, menor es mejor.")

        self.vacio, interior = tarjeta("Todavía no hay resultados",
                                       "Ve al paso 3 y pulsa «Optimizar riego».")
        interior.addLayout(en_fila(
            boton("Ir a optimizar  →", lambda: self._ir_a(2), "principal")))
        caja.addWidget(self.vacio)

        self.contenido = QWidget()
        cuerpo = QVBoxLayout(self.contenido)
        cuerpo.setContentsMargins(0, 0, 0, 0)
        cuerpo.setSpacing(14)

        marco, interior = tarjeta("Planes encontrados")
        self.resumen = etiqueta("", "ayuda")
        interior.addWidget(self.resumen)
        self.tabla_top = tabla(["Plan", "Aptitud", "Estrés", "Evaporación",
                                "Estabilidad", "Agua (L)"], editable=False)
        self.tabla_top.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabla_top.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabla_top.itemSelectionChanged.connect(self.mostrar_opcion)
        self.tabla_top.verticalHeader().setVisible(False)
        self.tabla_top.setFixedHeight(128)
        interior.addWidget(self.tabla_top)
        self.boton_exportar = boton(
            "⬇ Exportar resultados…", self.exportar,
            ayuda="Guarda los planes, los datos usados y la configuración")
        self.boton_exportar.setEnabled(False)
        interior.addLayout(en_fila(self.boton_exportar))
        cuerpo.addWidget(marco)

        fila = QHBoxLayout()
        fila.setSpacing(10)
        self.indicadores = {}
        for clave, titulo, ayuda in INDICADORES:
            marco = QFrame()
            marco.setObjectName("indicador")
            interior = QVBoxLayout(marco)
            interior.addWidget(etiqueta(titulo, "subtitulo"))
            self.indicadores[clave] = etiqueta("—", "valor")
            interior.addWidget(self.indicadores[clave])
            interior.addWidget(etiqueta(ayuda, "ayuda"))
            interior.addStretch()
            fila.addWidget(marco)
        cuerpo.addLayout(fila)

        detalle = QTabWidget()
        cronograma = QWidget()
        interior = QVBoxLayout(cronograma)
        self.tabla_cronograma = tabla(["Parcela", "Abrir válvula", "Cerrar válvula",
                                       "Duración (min)"], editable=False)
        alto_para(self.tabla_cronograma, 7)
        self.tabla_potencias = tabla(list(FRANJAS), editable=False)
        self.tabla_potencias.verticalHeader().setVisible(False)
        self.tabla_potencias.setFixedHeight(72)
        interior.addWidget(etiqueta("Horario de cada parcela", "subtitulo"))
        interior.addWidget(self.tabla_cronograma)
        interior.addWidget(etiqueta(
            "Potencia de la bomba en cada franja (1.00 = máxima)", "subtitulo"))
        interior.addWidget(self.tabla_potencias)
        detalle.addTab(cronograma, "🕒 Horarios")
        self.figura_tiempo, self.canvas_tiempo, w1 = lienzo()
        detalle.addTab(w1, "📅 Línea de tiempo")
        self.figura_evolucion, self.canvas_evolucion, w2 = lienzo()
        detalle.addTab(w2, "📈 Evolución de la búsqueda")
        detalle.setMinimumHeight(470)
        self.detalle = detalle
        cuerpo.addWidget(detalle)

        self.contenido.setVisible(False)
        caja.addWidget(self.contenido)
        caja.addStretch()
        return area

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
        self.estado.setText("\n".join(["Optimizando…", *(f"⚠ {a}" for a in self.avisos)]))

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
        self.vacio.setVisible(False)
        self.contenido.setVisible(True)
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
            filas.append(["⭐ 1 (mejor)" if n == 1 else str(n), f"{r.aptitud:.5f}", f"{r.estres:.5f}", f"{r.evaporacion:.4f}",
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
        r = self.simular(solucion)
        for clave, texto in (
                ("aptitud", f"{r.aptitud:.4f}"), ("estres", f"{r.estres:.4f}"),
                ("evaporacion", f"{r.evaporacion:.1%}"),
                ("estabilidad", f"{r.estabilidad:.4f}"),
                ("agua", f"{r.series.caudal_real.sum():,.0f} L".replace(",", " "))):
            self.indicadores[clave].setText(texto)
        llenar(self.tabla_cronograma, [
            [ident, hora(int(a)), hora(int(a + d)), int(d)] if d else [ident, "No se riega", "—", 0]
            for ident, a, d in zip(ids, i.inicios, i.duraciones)])
        self.tabla_potencias.setRowCount(1)
        poner_fila(self.tabla_potencias, 0, [f"{p:.2f}" for p in i.potencias])
        graficas.linea_de_tiempo(self.figura_tiempo, ids, r.series)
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
