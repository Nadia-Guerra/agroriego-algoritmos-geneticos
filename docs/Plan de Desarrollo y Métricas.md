# Plan de Desarrollo, Métricas de Evaluación y Flujo de Implementación — AgroRiego

**Estado del documento:** esqueleto en construcción. Lo marcado como _Por definir_ aún no se ha acordado.

## 1. Objetivo y alcance

**Proyecto:** AgroRiego, sistema evolutivo de calendarización para el riego agrícola de presión controlada. Es un trabajo académico, orientado a resolver un problema real.

**Objetivo:** planificar con un algoritmo genético a qué hora abrir y cerrar la válvula de cada parcela y con qué potencia operar la bomba principal en un ciclo de 24 horas.

**Alcance (v1):**

- Una sola bomba principal para N parcelas conectadas a la misma red.
- Un riego por parcela al día, de 0 a 180 minutos.
- Horizonte circular de 24 horas.
- El consumo de energía de la bomba no forma parte de la aptitud.

El modelo, las fórmulas y las restricciones están en [Agroriego.md](Agroriego.md).

## 2. Flujo de implementación (fases)

Estado de cada fase: **[TERMINADA]**, **[EN CURSO]** o **[PENDIENTE]**.

```
 ┌─────────────────────────────────────────────────────────┐
 │ FASE 0: Cierre de diseño                    [TERMINADA] │
 │ - Elegir tecnologías y arquitectura                     │
 │ - Preparar el entorno y el control de versiones         │
 └────────────────────────────┬────────────────────────────┘
                              │
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │ FASE 1: Datos                                [EN CURSO] │
 │ - Parcelas, cultivos, bomba y clima                     │
 │ - Validación de las entradas                            │
 └────────────────────────────┬────────────────────────────┘
                              │
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │ FASE 2: Simulador y aptitud                 [PENDIENTE] │
 │ - Evaporación, presión, caudal real y estrés            │
 │ - Validación con los ejemplos del modelo                │
 └────────────────────────────┬────────────────────────────┘
                              │
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │ FASE 3: Algoritmo genético                  [PENDIENTE] │
 │ - Operadores, élites y criterio de parada               │
 │ - Top 3 de cronogramas distintos                        │
 └────────────────────────────┬────────────────────────────┘
                              │
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │ FASE 4: Experimentos                        [PENDIENTE] │
 │ - Repeticiones con semillas y comparaciones             │
 │ - Ajuste de parámetros                                  │
 └────────────────────────────┬────────────────────────────┘
                              │
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │ FASE 5: Interfaz y reporte                  [PENDIENTE] │
 │ - Entradas, línea de tiempo, evolución y tablas         │
 │ - Reporte de resultados                                 │
 └─────────────────────────────────────────────────────────┘
```

| Fase | Contenido | Entregable | Criterio de terminado |
|---|---|---|---|
| 0. Cierre de diseño | Interfaz, versiones, entorno, formato de datos, pruebas y control de versiones | Sección 3 completa | Interfaz y versiones decididas, entorno instalado sin errores y sin dudas del modelo que bloqueen la programación |
| 1. Datos | Formato JSON, carga, validación y guardado | `datos.py`, escenarios de prueba y `test_datos.py` | La finca de prueba carga correctamente y los datos inválidos se rechazan con mensajes claros |
| 2. Simulador y aptitud | _Por definir_ | _Por definir_ | _Por definir_ |
| 3. Algoritmo genético | _Por definir_ | _Por definir_ | _Por definir_ |
| 4. Experimentos | _Por definir_ | _Por definir_ | _Por definir_ |
| 5. Interfaz y reporte | _Por definir_ | _Por definir_ | _Por definir_ |

## 3. Arquitectura

### 3.1 Tecnologías

- Lenguaje: Python.
- Algoritmo genético: programado a mano con NumPy.
- Interfaz gráfica: PySide6 (aplicación de escritorio).
- Cálculo numérico: NumPy.
- Gráficas: Matplotlib, integrado en las ventanas de PySide6.
- Datos de entrada: archivos JSON para la finca y el clima.
- Pruebas: pytest, empezando por los ejemplos del modelo.
- Entorno: entorno virtual y `requirements.txt`.
- Control de versiones: Git, con repositorio en <https://github.com/Nadia-Guerra/agroriego-algoritmos-geneticos>.
- Versión de Python: 3.14.4. Versiones fijadas en `requirements.txt`: NumPy 2.5.5, PySide6 6.12.0, Matplotlib 3.11.2 y pytest 9.2.0. Instalación e importación comprobadas en Windows.

**Decisiones del modelo confirmadas al cerrar el diseño:**

- Regar de más se deja sin cambios, como limitación declarada.
- El caudal real incluye el factor de capacidad de la bomba.
- Si hay válvulas abiertas y no se entrega ningún litro, la evaporación vale 1.

### 3.2 Arquitectura y módulos

Arquitectura por capas simples, separadas por archivos dentro de `src/`:

```
 ui.py  /  experimentos.py
           │
           ▼
 genetico.py  →  simulador.py

 datos.py: entrega la finca y el clima ya validados
```

**Regla principal:** `simulador.py` y `genetico.py` no saben nada de la interfaz.

| Módulo | Responsabilidad |
|---|---|
| `datos.py` | Cargar, validar y guardar los JSON |
| `simulador.py` | Presión, evaporación, humedad y aptitud |
| `genetico.py` | Operadores, generaciones y Top 3 |
| `experimentos.py` | Semillas y comparaciones |
| `ui.py` | Interfaz PySide6 y gráficas Matplotlib |

Un archivo se divide solo cuando cueste leerlo (por ejemplo, separar `graficas.py` de `ui.py`).

### 3.3 Estructura de carpetas

```
agro-riego/
├── src/
│   ├── __init__.py
│   ├── datos.py
│   ├── simulador.py
│   ├── genetico.py
│   ├── experimentos.py
│   └── ui.py
├── escenarios/           # finca y clima en JSON
├── tests/
│   ├── test_datos.py
│   ├── test_simulador.py
│   └── test_genetico.py
├── docs/
│   ├── Agroriego.md
│   ├── Agroriego.pdf
│   └── Plan de Desarrollo y Métricas.md
├── main.py
├── requirements.txt
├── pytest.ini
├── README.md
└── .gitignore
```

## 4. Métricas y criterios de aprobación

### 4.1 Corrección del modelo

Ejemplos de [Agroriego.md](Agroriego.md) disponibles para validar:

| Cálculo | Valor esperado |
|---|---|
| Evaporación (ejemplo de tomate y maíz) | 0.089 |
| Presión que llega con ambas válvulas abiertas | Tomate 3.12 bar; maíz 1.52 bar |
| Presión que llega al maíz regando solo | 2.62 bar |
| Caudal real del maíz con 1.52 bar | 22.8 L/min |
| Estrés promedio en las 5 horas del ejemplo | ≈ 0.026 |

Tolerancia y criterio de aprobación: _por definir_.

### 4.2 Validez de las soluciones

Restricciones duras del modelo:

- Inicio entre 0 y 1439, en minutos enteros.
- Duración entre 0 y 180, en minutos enteros.
- Potencia entre 0.3 y 1.0.
- Un riego por parcela al día y una sola bomba.

Criterio de aprobación: _por definir_.

### 4.3 Calidad de la solución

Aptitud (se minimiza), con los pesos por defecto:

`Aptitud = 0.4 × Estrés hídrico + 0.3 × Evaporación + 0.3 × Estabilidad`

Criterio de aprobación: _por definir_.

### 4.4 Consistencia y convergencia

_Por definir._

### 4.5 Diversidad

La salida presenta los 3 mejores individuos que no sean clones entre sí. La definición de clon está en la sección 7 de [Agroriego.md](Agroriego.md).

Criterio de aprobación: _por definir_.

### 4.6 Desempeño

_Por definir._

## 5. Plan de experimentos

### 5.1 Configuración base del algoritmo

Valores de partida, todavía sin probar:

| Elemento | Valor |
|---|---|
| Población | 100 individuos, inicial aleatoria |
| Selección | Torneo de 3 |
| Cruce | Uniforme por bloques, probabilidad 0.9 |
| Mutación | Probabilidad 1/(2N + 6) por gen, con N parcelas (1/18 en la finca de prueba) |
| Reemplazo | Generacional, con 2 élites |
| Parada | 200 generaciones, o 40 sin mejorar |

### 5.2 Experimentos acordados

1. Repetir cada experimento con 10 semillas y reportar mejor, promedio y desviación.
2. Comparar con una búsqueda aleatoria con el mismo número de evaluaciones y con un horario manual.
3. Variar población y mutación para justificar los valores elegidos.

### 5.3 Horario manual de referencia

_Por definir._

### 5.4 Resultados

_Pendiente de ejecutar._

## 6. Matriz de casos de prueba

| Caso | Descripción | Resultado esperado |
|---|---|---|
| 1. Día normal | Finca y clima de prueba (datos ficticios), sin lluvia | _Por definir_ |
| 2. Día exigente | _Por definir_ | _Por definir_ |
| 3. Lluvia | _Por definir_ | _Por definir_ |
| 4. Cuello de presión | _Por definir_ | _Por definir_ |
| 5. Sin necesidad de riego | _Por definir_ | _Por definir_ |

Los datos de la finca de prueba están en la sección 4 de [Agroriego.md](Agroriego.md).

## 7. Salida esperada e interfaz

### 7.1 Salidas del sistema

- Tabla de los 3 mejores individuos distintos: cronogramas de válvulas, niveles de potencia y desglose de métricas.
- Gráfica de línea de tiempo con la activación de las válvulas y la potencia de la bomba durante las 24 horas.
- Gráficas de evolución de la aptitud: mejor individuo y promedio poblacional por generación.

### 7.2 Entradas desde la interfaz

**Decisión:** los datos se guardan en archivos JSON y la interfaz permite cargarlos, editarlos y guardarlos.

**Flujo de uso:**

1. La aplicación abre con la finca de prueba.
2. El usuario la usa así o abre otro archivo.
3. Revisa y cambia valores en tablas.
4. La aplicación valida los datos y señala los errores.
5. El usuario pulsa **Optimizar** y ve los resultados.
6. Si quiere conservar los cambios, pulsa **Guardar**.

**Archivos** (en `escenarios/`):

| Archivo | Contiene | Cuánto cambia |
|---|---|---|
| Finca | Bomba, red, cultivos y parcelas | Rara vez |
| Día | Humedad inicial y clima por hora | Cada día |

**Formato (versión 1).** Los archivos completos de ejemplo son [finca_prueba.json](../escenarios/finca_prueba.json) y [dia_normal.json](../escenarios/dia_normal.json). El archivo de día tiene `version`, `finca_id`, `nombre`, `humedad_inicial` (por parcela) y `clima` (`temperatura_c`, `prob_lluvia` y `lluvia_mm`, con 24 valores; el primero es 00:00–00:59). Los porcentajes base de evaporación y la lámina de 100 mm quedan en el código; los pesos y la semilla se eligen en la interfaz y deben guardarse junto a los resultados.

Fragmento del archivo de finca:

```json
{
  "version": 1,
  "id": "finca-prueba",
  "nombre": "Finca de prueba (datos ficticios)",
  "bomba": { "presion_max_bar": 6, "capacidad_lpm": 140 },
  "red": { "coef_flujo": 0.0002, "coef_distancia": 0.004, "presion_min_bar": 2 },
  "cultivos": [
    { "nombre": "Tomate", "humedad_min": 35, "consumo_diario_puntos": 6 }
  ],
  "parcelas": [
    { "id": "P1", "cultivo": "Tomate", "area_m2": 800,
      "caudal_lpm": 50, "distancia_m": 100 }
  ]
}
```

**Pestañas:**

| Pestaña | Contenido |
|---|---|
| Finca | Campos de bomba y red; tablas de cultivos y parcelas, con agregar y quitar |
| Día | Humedad de cada parcela y tabla de 24 horas con temperatura, probabilidad y cantidad de lluvia |
| Optimización | Pesos, semilla, botón Optimizar y barra de progreso |
| Resultados | Top 3, línea de tiempo y evolución de la aptitud |

**Validaciones** (si alguna falla, se indica qué corregir y no se optimiza):

| Dato | Regla |
|---|---|
| Área, caudal, presión máxima, presión mínima y capacidad | Mayores que 0 |
| Distancia, consumo, lluvia y coeficientes de pérdida | 0 o más |
| Humedad inicial | Entre 0 y 100 |
| Humedad mínima del cultivo | Mayor que 0 y hasta 100 |
| Probabilidad de lluvia | Entre 0 y 1 |
| Cultivo de cada parcela | Debe existir en el catálogo |
| Identificador de parcela y nombre de cultivo | Sin repetidos |
| Cultivos y parcelas | Al menos uno de cada uno |
| Día y finca | `finca_id` coincide y hay humedad para exactamente las mismas parcelas |
| Campos y claves | Sin faltantes, desconocidos ni repetidos |
| Textos | No vacíos y sin espacios al inicio ni al final |
| Números | Finitos y escritos como números (no texto, `true` ni `NaN`) |
| Archivo | Versión 1, en UTF-8 |
| Pesos | No negativos y que sumen 1 |

Generan una **advertencia**, sin bloquear: una parcela que no alcanza la presión mínima ni regando sola a potencia máxima, y una cuyo caudal supera la capacidad de la bomba.

**Responsabilidades:** `datos.py` lee, valida y guarda los JSON; `ui.py` muestra las tablas y usa esas mismas validaciones.

**Fuera de la primera versión:** base de datos, importación de Excel, pronóstico automático de internet y sensores conectados.

**Parámetros del algoritmo:** fijos en la pantalla normal. Una sección avanzada para mostrarlos está _por definir_.

### 7.3 Pantallas y diseño

_Por definir._

## 8. Riesgos y limitaciones

### 8.1 Limitaciones declaradas

- Regar de más no empeora la métrica de desperdicio.
- La reducción del caudal por presión baja es una aproximación.
- La finca de prueba usa datos ficticios, no mediciones reales.
- No se optimiza el consumo de energía de la bomba.

### 8.2 Riesgos del proyecto

_Por definir._

## 9. Cronograma y responsables

_Por definir._
