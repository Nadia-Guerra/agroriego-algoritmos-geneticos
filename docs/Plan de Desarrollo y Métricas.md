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

El modelo, las fórmulas y las restricciones están en [Agroriego.md](../Agroriego.md).

## 2. Flujo de implementación (fases)

| Fase | Contenido | Entregable | Criterio de terminado |
|---|---|---|---|
| 0. Cierre de diseño | Interfaz, versiones, entorno, formato de datos, pruebas y control de versiones | Sección 3 completa | Interfaz y versiones decididas, entorno instalado sin errores y sin dudas del modelo que bloqueen la programación |
| 1. Datos | _Por definir_ | _Por definir_ | _Por definir_ |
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
- Gráficas: Plotly. Pendiente de comprobar su integración con PySide6, que requiere el componente web de Qt (Qt WebEngine).
- Datos de entrada: archivos JSON para la finca y el clima.
- Pruebas: pytest, empezando por los ejemplos del modelo.
- Entorno: entorno virtual y `requirements.txt`.
- Control de versiones: Git, con repositorio en <https://github.com/Nadia-Guerra/agroriego-algoritmos-geneticos>.
- Versión de Python: _por confirmar_. En el equipo de desarrollo se detectó Python 3.14; falta comprobar que todas las librerías funcionen con él.

**Decisiones del modelo confirmadas al cerrar el diseño:**

- Regar de más se deja sin cambios, como limitación declarada.
- El caudal real incluye el factor de capacidad de la bomba.
- Si hay válvulas abiertas y no se entrega ningún litro, la evaporación vale 1.

### 3.2 Módulos

_Por definir._

### 3.3 Estructura de carpetas

_Por definir._

## 4. Métricas y criterios de aprobación

### 4.1 Corrección del modelo

Ejemplos de [Agroriego.md](../Agroriego.md) disponibles para validar:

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

La salida presenta los 3 mejores individuos que no sean clones entre sí. La definición de clon está en la sección 7 de [Agroriego.md](../Agroriego.md).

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
| Mutación | Probabilidad 1/18 por gen (finca de prueba) |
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

Los datos de la finca de prueba están en la sección 4 de [Agroriego.md](../Agroriego.md).

## 7. Salida esperada e interfaz

### 7.1 Salidas del sistema

- Tabla de los 3 mejores individuos distintos: cronogramas de válvulas, niveles de potencia y desglose de métricas.
- Gráfica de línea de tiempo con la activación de las válvulas y la potencia de la bomba durante las 24 horas.
- Gráficas de evolución de la aptitud: mejor individuo y promedio poblacional por generación.

### 7.2 Entradas desde la interfaz

_Por definir._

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
