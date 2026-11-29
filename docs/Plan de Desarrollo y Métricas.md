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
 │ FASE 1: Datos                               [TERMINADA] │
 │ - Parcelas, cultivos, bomba y clima                     │
 │ - Validación de las entradas                            │
 └────────────────────────────┬────────────────────────────┘
                              │
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │ FASE 2: Simulador y aptitud                 [TERMINADA] │
 │ - Evaporación, presión, caudal real y estrés            │
 │ - Validación con los ejemplos del modelo                │
 └────────────────────────────┬────────────────────────────┘
                              │
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │ FASE 3: Algoritmo genético                  [TERMINADA] │
 │ - Operadores, élites y criterio de parada               │
 │ - Top 3 de cronogramas distintos                        │
 └────────────────────────────┬────────────────────────────┘
                              │
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │ FASE 4: Experimentos                        [TERMINADA] │
 │ - Repeticiones con semillas y comparaciones             │
 │ - Ajuste de parámetros                                  │
 └────────────────────────────┬────────────────────────────┘
                              │
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │ FASE 5: Interfaz y reporte                   [EN CURSO] │
 │ - Entradas, línea de tiempo, evolución y tablas         │
 │ - Reporte de resultados                                 │
 └─────────────────────────────────────────────────────────┘
```

| Fase | Contenido | Entregable | Criterio de terminado |
|---|---|---|---|
| 0. Cierre de diseño | Interfaz, versiones, entorno, formato de datos, pruebas y control de versiones | Sección 3 completa | Interfaz y versiones decididas, entorno instalado sin errores y sin dudas del modelo que bloqueen la programación |
| 1. Datos | Formato JSON, carga, validación y guardado | `datos.py`, escenarios de prueba y `test_datos.py` | La finca de prueba carga correctamente y los datos inválidos se rechazan con mensajes claros |
| 2. Simulador y aptitud | Funciones del modelo, validación del horario y aptitud | `simulador.py` y `test_simulador.py` | Pasan las pruebas (ejemplos, casos límite, contraste con bucles y sentido común), se evalúa cualquier horario válido y cada evaluación tarda menos de 2 ms en la finca de prueba |
| 3. Algoritmo genético | Operadores, élites, parada, historia y Top 3 | `genetico.py` y `test_genetico.py` | La misma semilla reproduce el resultado; todos los individuos respetan las restricciones duras; la mejor aptitud nunca empeora; el Top 3 no tiene clones; con 10 semillas todas superan a no regar; cada ejecución tarda menos de 60 segundos |
| 4. Experimentos | Variaciones, confirmación con semillas nuevas y comparaciones | `experimentos.py` y CSV en `resultados/` | Resultados documentados y configuración elegida |
| 5. Interfaz y reporte | Pestañas, gráficas, optimización en segundo plano, exportación y reporte | `ui.py`, `graficas.py`, `main.py`, `test_ui.py` y reporte | Interfaz: se puede demostrar sin tocar el código. Reporte: _por definir_ |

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
| `simulador.py` | Presión, caudal real, evaporación, humedad, estrés, estabilidad y aptitud, en funciones separadas unidas por `evaluar`; valida el horario y devuelve las curvas solo si se piden |
| `genetico.py` | Operadores, generaciones y Top 3 |
| `experimentos.py` | Semillas y comparaciones |
| `ui.py` | Interfaz PySide6; ejecuta el algoritmo en un hilo aparte |
| `graficas.py` | Línea de tiempo y evolución de la aptitud (Matplotlib) |
| `estilo.py` | Colores, tamaños de letra y estilos de la interfaz |

Un archivo se divide solo cuando cueste leerlo; por eso `graficas.py` está separado de `ui.py`.

### 3.3 Estructura de carpetas

```
agro-riego/
├── src/
│   ├── __init__.py
│   ├── datos.py
│   ├── simulador.py
│   ├── genetico.py
│   ├── experimentos.py
│   ├── ui.py
│   ├── graficas.py
│   └── estilo.py
├── escenarios/           # finca y clima en JSON
├── resultados/           # CSV de los experimentos
├── tests/
│   ├── test_datos.py
│   ├── test_simulador.py
│   ├── test_genetico.py
│   ├── test_experimentos.py
│   └── test_ui.py
├── docs/
│   ├── Agroriego.md
│   ├── Agroriego.pdf
│   ├── manual_de_uso.md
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

Tolerancia: diferencia máxima de 0.000000001 contra el valor exacto; los valores que el documento da redondeados deben coincidir al redondear igual. La misma tolerancia se usa al comparar con la humedad mínima, la presión mínima y la capacidad.

Criterio de aprobación: pasan todos los ejemplos, los casos límite y el contraste con una versión sencilla con bucles escrita en las pruebas.

### 4.2 Validez de las soluciones

Restricciones duras del modelo:

- Inicio entre 0 y 1439, en minutos enteros.
- Duración entre 0 y 180, en minutos enteros.
- Potencia entre 0.3 y 1.0.
- Un riego por parcela al día y una sola bomba.

`simulador.py` rechaza con `ErrorHorario` cualquier horario que no las cumpla.

Criterio de aprobación de las soluciones del algoritmo: _por definir_.

### 4.3 Calidad de la solución

Aptitud (se minimiza), con los pesos por defecto:

`Aptitud = 0.6 × Estrés hídrico + 0.2 × Evaporación + 0.2 × Estabilidad`

Los pesos originales eran 0.4 / 0.3 / 0.3. Se cambiaron porque no regar podía puntuar mejor que regar; la evidencia está en la sección 6 de [Agroriego.md](Agroriego.md).

**Sentido común (acordado):** en la finca de prueba, un riego manual sin estrés debe puntuar mejor que no regar.

Criterio de aprobación del algoritmo: _por definir_.

### 4.4 Consistencia y convergencia

_Por definir._

### 4.5 Diversidad

La salida presenta hasta 3 individuos de la población final que no sean clones entre sí. La definición de clon está en la sección 7 de [Agroriego.md](Agroriego.md); para compararlos se ignoran el inicio de una parcela sin riego y la potencia de las franjas sin riego en ambos.

Criterio de aprobación: el Top 3 no contiene clones. Si hay menos de tres distintos, se muestran los que haya.

### 4.6 Desempeño

- Evaluación de un horario: menos de 2 ms en la finca de prueba. Medido el 29/11/2026 en el equipo de desarrollo: unos 0.7 ms.
- Ejecución completa del algoritmo: menos de 60 segundos en la finca de prueba. Medido el 29/11/2026: 11.8 a 19.0 segundos (promedio 16.8).

## 5. Plan de experimentos

### 5.1 Configuración base del algoritmo

Valores por defecto:

| Elemento | Valor |
|---|---|
| Población | 200 individuos, inicial aleatoria |
| Selección | Torneo de 3 |
| Cruce | Uniforme por bloques, probabilidad 0.9 |
| Mutación | Probabilidad 2/(2N + 6) por gen, con N parcelas (1/9 en la finca de prueba) |
| Reemplazo | Generacional, con 2 élites |
| Parada | 100 generaciones, o 40 sin mejorar |

Esta es la configuración **combinada**, adoptada tras los experimentos (sección 5.4). La inicial era población 100, mutación 1/(2N + 6) y 200 generaciones.

Detalles: un hijo por cada par de padres (si no hay cruce, copia del primero y puede mutar); mutación gaussiana con desviación de 60 min en el inicio (circular), 20 min en la duración y 0.1 en la potencia; mejora mínima de 0.000000001; las élites no se reevalúan. La función `optimizar` recibe la semilla y un aviso de progreso `al_avanzar`, que permite cancelar.

### 5.2 Experimentos acordados

1. Repetir cada experimento con 10 semillas y reportar mejor, promedio y desviación.
2. Comparar con una búsqueda aleatoria con el mismo número de evaluaciones y con un horario manual.
3. Variar población y mutación para justificar los valores elegidos.

### 5.3 Horario manual de referencia

Para la finca de prueba: riego de madrugada, una parcela tras otra desde las 00:00 en el orden P4, P6, P3, P1, P2, con potencia máxima y las duraciones estimadas para no quedar bajo el mínimo en el día normal (51, 53, 63, 92, 0 y 84 minutos para P1 a P6; 343 en total). Es una referencia bien informada para el día normal; no se ajustó para el día seco.

### 5.4 Resultados

**Cómo reproducirlos:** `python -m src.experimentos variaciones` y `python -m src.experimentos confirmacion --candidatos poblacion_200_100_gen mutacion_1_9 combinada`. Los datos quedan en [variaciones.csv](../resultados/variaciones.csv) y [confirmacion.csv](../resultados/confirmacion.csv).

La aptitud es mejor cuanto menor. "Gana" cuenta las semillas en que supera a la configuración base. "p" es una prueba de permutación pareada contra la base; no está corregida por hacer varias comparaciones.

**Etapa 1: variaciones** (día normal, semillas 0 a 9)

| Configuración | Aptitud media | Desviación | Gana | p |
|---|---|---|---|---|
| Base | 0.01176 | 0.00196 | | |
| Población 50 | 0.01518 | 0.00220 | 2/10 | 0.029 |
| Población 200 | 0.01154 | 0.00134 | 5/10 | 0.81 |
| Población 50, 400 generaciones | 0.01464 | 0.00219 | 2/10 | 0.046 |
| Población 200, 100 generaciones | 0.01169 | 0.00127 | 5/10 | 0.95 |
| Mutación 1/36 | 0.01312 | 0.00170 | 2/10 | 0.034 |
| Mutación 1/9 | 0.01198 | 0.00131 | 4/10 | 0.77 |
| Mutación 1/6 | 0.01213 | 0.00126 | 4/10 | 0.57 |
| Torneo 2 | 0.01205 | 0.00202 | 6/10 | 0.82 |
| Torneo 5 | 0.01261 | 0.00133 | 3/10 | 0.27 |
| Cruce 0.7 | 0.01249 | 0.00125 | 4/10 | 0.34 |
| 5 élites | 0.01313 | 0.00169 | 2/10 | 0.15 |
| Cambios de mutación a la mitad | 0.01311 | 0.00169 | 4/10 | 0.08 |
| Cambios de mutación al doble | 0.01237 | 0.00126 | 4/10 | 0.32 |
| Parada 500 generaciones, paciencia 80 | 0.01169 | 0.00201 | 8/10 | 0.007 |

La parada más larga casi duplica las evaluaciones y mejora menos de 1%.

**Etapa 2: confirmación** (20 semillas nuevas, 100 a 119; día seco = 8 puntos menos de humedad inicial)

| Método | Normal: aptitud (estrés) | Gana / p | Seco: aptitud (estrés) | Gana / p |
|---|---|---|---|---|
| Base | 0.01239 (0.0020) | | 0.04839 (0.0570) | |
| Población 200, 100 generaciones | 0.01106 (0.0003) | 16/20, 0.003 | 0.04737 (0.0573) | 12/20, 0.49 |
| Mutación 1/9 | 0.01164 (0.0008) | 14/20, 0.075 | 0.04436 (0.0518) | 15/20, 0.009 |
| **Combinada** (población 200, 100 generaciones, mutación 1/9) | 0.01117 (0.0005) | 14/20, 0.032 | 0.04443 (0.0516) | 14/20, 0.008 |
| Búsqueda aleatoria | 0.02284 (0.0062) | 0/20 | 0.10442 (0.1236) | 0/20 |
| Horario manual | 0.01708 (0) | | 0.11700 (0.1665) | |
| No regar | 0.02708 (0.0451) | | 0.14829 (0.2472) | |

**Conclusiones**

- El algoritmo genético supera a la búsqueda aleatoria en todas las semillas de ambos días.
- La configuración combinada es la única candidata que mejora a la base en los dos días (cerca de 10% en el normal y 8% en el seco), con un presupuesto similar de evaluaciones. Es una mejora modesta, medida en una sola finca ficticia.
- El algoritmo sigue abriendo las válvulas mucho más que el horario manual (unos 630 a 645 minutos frente a 343 en el día normal).
- **Decidido:** la configuración combinada es la configuración por defecto.

**Trabajo futuro: penalizar el agua en exceso** (prototipo, no incorporado al modelo)

Se probó añadir una métrica con peso 0.10: el agua de riego que deja una parcela, al final del día, más de 2 puntos sobre su mínimo, dividida entre el agua máxima posible. Con 10 semillas, el agua media bajó de 21 212 a 14 964 L en el día normal y de 38 644 a 32 762 L en el seco; el estrés medio pasó de 0.0014 a 0.0008 y de 0.049 a 0.051. El margen de 2 puntos no se comparó con otros valores.

**Verificación de la fase 3** (algoritmo definitivo, finca y día de prueba, semillas 0 a 9, pesos 0.6 / 0.2 / 0.2; medido el 29/11/2026):

| Medida | Resultado |
|---|---|
| Aptitud: mejor / promedio / peor | 0.00978 / 0.01176 / 0.01554 |
| Desviación entre semillas | 0.00196 |
| No regar | 0.02708 (las 10 semillas lo superan) |
| Estrés de la mejor solución | 0 a 0.0072 |
| Minutos de válvula abierta | 536 a 768 |
| Paradas por el máximo de generaciones | 5 de 10 |

**Preliminar (prototipo desechable de la revisión de la fase 2, no el algoritmo final):** finca y día de prueba, 3 ejecuciones por configuración.

| Configuración | No regar | Prototipo del algoritmo |
|---|---|---|
| Pesos 0.4 / 0.3 / 0.3 | 0.0181 | 0.0176 a 0.0192 (2 de 3 peores que no regar) |
| Pesos 0.6 / 0.2 / 0.2 | 0.0271 | 0.011 a 0.013 |
| Pesos 0.8 / 0.1 / 0.1 | 0.0361 | 0.005 a 0.007 |
| Pesos 0.4 / 0.3 / 0.3, humedad inicial 8 puntos menor | 0.0989 | 0.040 a 0.047 |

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

**Implementado (29/11/2026):** además de lo siguiente, la pestaña Optimización permite elegir 1 o 5 ejecuciones (con semillas consecutivas; se conserva la mejor y el Top 3 se forma con las poblaciones finales de todas), la tabla del Top 3 muestra los litros de cada opción y los resultados se exportan a JSON junto con la finca, el día, los pesos, la semilla y la configuración. Si se abre otra finca, la humedad se borra para no reutilizar la de la anterior.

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
| Pesos | No negativos y que sumen 1 (por defecto 0.6 / 0.2 / 0.2) |

Generan una **advertencia**, sin bloquear: una parcela que no alcanza la presión mínima ni regando sola a potencia máxima, y una cuyo caudal supera la capacidad de la bomba.

**Responsabilidades:** `datos.py` lee, valida y guarda los JSON; `ui.py` muestra las tablas y usa esas mismas validaciones.

**Fuera de la primera versión:** base de datos, importación de Excel, pronóstico automático de internet y sensores conectados.

**Parámetros del algoritmo:** fijos en la pantalla normal. Una sección avanzada para mostrarlos está _por definir_.

### 7.3 Pantallas y diseño

Una ventana con cuatro pestañas: Finca, Día, Optimización y Resultados. Resultados tiene la tabla del Top 3 y, para la opción elegida, tres vistas: cronograma con potencias, línea de tiempo y evolución de la aptitud (promedio y mejor individuo). 

**Diseño visual:**

- Tema claro propio en tonos verdes, con azul para el agua y naranja para la potencia; no depende del tema del sistema.
- Encabezado con el nombre y el propósito, y pestañas numeradas como pasos con icono: 1. Mi finca, 2. El día, 3. Optimizar, 4. Resultados.
- Jerarquía de texto: marca, título de página, subtítulo de sección, texto normal y ayuda en gris.
- Cada página empieza con una instrucción de qué hacer; los datos se agrupan en tarjetas y tienen ayuda al dejar el cursor encima.
- El cultivo de cada parcela se elige de una lista; la suma de los pesos se muestra al momento.
- Botones principales destacados y botones para avanzar entre pasos.
- Resultados muestra tarjetas con cada calificación y su significado.

## 8. Riesgos y limitaciones

### 8.1 Limitaciones declaradas

- Regar de más no empeora la métrica de desperdicio.
- La reducción del caudal por presión baja es una aproximación.
- La finca de prueba usa datos ficticios, no mediciones reales.
- No se optimiza el consumo de energía de la bomba.
- El resultado depende de los pesos: con poco peso al estrés, el sistema puede preferir no regar.
- El algoritmo abre las válvulas bastante más de lo necesario (536 a 768 minutos en 10 semillas, frente a unos 343 estimados).
- Los resultados varían según la semilla, y 5 de 10 ejecuciones llegan al máximo de generaciones, así que podrían seguir mejorando.

### 8.2 Riesgos del proyecto

_Por definir._

## 9. Cronograma y responsables

_Por definir._
