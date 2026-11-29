# AgroRiego — Documentación de Especificación y Modelo

**Riego Agrícola Inteligente (Nicho: Agricultura de Precisión)**

**Nombre largo:** Sistema evolutivo de calendarización para el riego agrícola de presión controlada

**Nombre corto:** AgroRiego

> **🆕 AÑADIDO (29/11/2026): Cómo leer este documento**
>
> *Por qué se añadió:* para distinguir el texto original de las decisiones tomadas al revisarlo.
>
> Todo lo que está en un recuadro marcado con 🆕 AÑADIDO es nuevo. El resto es el texto original. Cuando un añadido cambia o precisa una regla original, manda el añadido.

## 1. Contexto y problemática

En fincas agrícolas grandes, los cultivos se dividen en parcelas que comparten una misma red de tuberías y bombeo. Cada cultivo (por ejemplo, tomate vs. maíz) tiene requerimientos distintos de humedad, y regar en horas de alta insolación provoca que buena parte del agua se evapore antes de llegar a la raíz.

Si se abren demasiadas válvulas al mismo tiempo, la presión en la red cae y las parcelas —especialmente las más lejanas— no se riegan correctamente. Por otro lado, una mala calendarización genera estrés hídrico en los cultivos o desperdicia miles de litros de agua, un recurso costoso y escaso.

## 2. Descripción del proyecto y alcance

AgroRiego utiliza algoritmos genéticos para planificar a qué hora exacta abrir y cerrar la válvula de cada parcela y con qué nivel de potencia operar la bomba principal a lo largo de un ciclo de 24 horas (1,440 minutos). El sistema evalúa distintas combinaciones para mantener una presión estable en las tuberías, reducir pérdidas por evaporación y asegurar que todas las parcelas reciban su cuota hídrica diaria.

**Alcance del modelo (v1):**

- Se modela una sola bomba principal que alimenta a N parcelas/válvulas conectadas a la misma red.
- Cada parcela tiene un evento de riego al día, con duración entre 0 y 180 minutos (0 significa que la parcela no se riega ese día).
- El horizonte es de 24 horas continuas en modo circular (módulo 1,440 minutos), de modo que un riego iniciado cerca de medianoche (por ejemplo, 23:30 por 60 minutos) continúa sin cortes en la madrugada (00:00 a 00:30).

> **🆕 AÑADIDO (29/11/2026): Contexto académico e implementación**
>
> *Por qué se añadió:* es un trabajo académico que debe modelar e implementar una solución a un problema real.
>
> - Implementación en **Python**, con **interfaz gráfica**.
> - El algoritmo genético se programa **a mano con NumPy**, para poder explicar cada operador y controlar los genes mixtos y el horario circular.
> - Interfaz gráfica: **PySide6** (aplicación de escritorio), con gráficas en **Matplotlib**.

## 3. Variables de decisión (cromosoma)

Cada individuo del algoritmo genético representa un cronograma diario completo compuesto por:

- Por cada parcela:
  - Hora de apertura de la válvula (minuto de inicio entre 0 y 1439).
  - Duración del riego en minutos (0 a 180).
- Para la bomba principal:
  - Nivel de potencia asignado en cada una de las 6 franjas horarias del día (6 valores continuos en el rango [0.3, 1.0]). Esto permite subir la potencia solo en las franjas donde hace falta sin generar ruido excesivo minuto a minuto.

> **🆕 AÑADIDO (29/11/2026): Representación y precisión de los tiempos**
>
> *Por qué se añadió:* el documento no decía si los tiempos admiten decimales.
>
> - El inicio y la duración son **minutos enteros**; las potencias son valores reales.
> - Con N parcelas, cada individuo tiene 2N + 6 genes (18 en la finca de prueba).

## 4. Base de conocimiento, entradas y salidas

### Base de conocimiento (datos fijos de la finca)

- **Topología de la finca:** distancia de tubería desde la bomba a cada parcela (en metros), caudal de cada parcela (en litros/minuto) y área de cada parcela (en m²).
- **Catálogo de cultivos:** humedad mínima soportada (%) y consumo diario de humedad del cultivo.
- **Parámetros de la bomba y red:** presión máxima de la bomba (bar), capacidad máxima de flujo (litros/minuto), presión mínima requerida por parcela (bar), coeficiente de pérdida por flujo compartido y coeficiente de pérdida por metro de tubería.

### Entradas al sistema (datos diarios)

- **Pronóstico del clima para las próximas 24 horas:** temperatura pronosticada por hora (°C), probabilidad de lluvia por hora (0 a 1) y cantidad de lluvia esperada por hora (en mm).
- **Lecturas iniciales de sensores:** humedad actual de la tierra (%) en cada parcela al inicio del día.

> **🆕 AÑADIDO (29/11/2026): Finca de prueba (datos ficticios)**
>
> *Por qué se añadió:* faltaban datos para ejecutar y probar el sistema. Los valores son ilustrativos, no mediciones reales.
>
> **Bomba y red:** capacidad máxima de flujo de 140 L/min. Los demás parámetros son los de referencia de la Variable 2.
>
> | Parcela | Cultivo | Área (m²) | Caudal (L/min) | Distancia (m) | Humedad inicial |
> |---|---|---|---|---|---|
> | P1 | Tomate | 800 | 50 | 100 | 38% |
> | P2 | Maíz | 1000 | 40 | 500 | 33% |
> | P3 | Chile | 600 | 30 | 250 | 42% |
> | P4 | Tomate | 700 | 40 | 350 | 36% |
> | P5 | Maíz | 900 | 45 | 150 | 45% |
> | P6 | Chile | 500 | 25 | 450 | 41% |
>
> | Cultivo | Humedad mínima | Consumo diario (puntos) |
> |---|---|---|
> | Tomate | 35% | 6 |
> | Maíz | 30% | 5 |
> | Chile | 40% | 5 |
>
> La asignación de un cultivo a cada parcela forma parte de los datos fijos de la finca.
>
> **Clima de prueba:** sin lluvia (probabilidad 0 y cantidad 0 mm en las 24 horas).
>
> | Franja | Temperatura |
> |---|---|
> | 12 am – 6 am | 18 °C |
> | 6 am – 9 am | 22 °C |
> | 9 am – 11 am | 27 °C |
> | 11 am – 4 pm | 32 °C |
> | 4 pm – 7 pm | 28 °C |
> | 7 pm – 12 am | 21 °C |

### Salidas esperadas

- **Tabla de los 3 mejores individuos distintos:** cronogramas de válvulas, niveles de potencia y desglose de métricas, filtrando clones para presentar tres alternativas reales.
- **Gráfica de línea de tiempo:** muestra la activación de las válvulas de cada parcela y el nivel de potencia de la bomba principal a lo largo de las 24 horas.
- **Gráficas de evolución de aptitud:** seguimiento del mejor individuo y del promedio poblacional generación tras generación.

> **🆕 AÑADIDO (29/11/2026): Diseño del algoritmo genético**
>
> *Por qué se añadió:* el documento no especificaba población, operadores ni criterio de parada. Son valores de partida, todavía sin probar.
>
> | Elemento | Decisión | Motivo |
> |---|---|---|
> | Población inicial | Aleatoria dentro de los rangos | Es neutral y permite ver cuánto aprende |
> | Tamaño | 100 individuos | Equilibrio inicial entre variedad y tiempo |
> | Selección | Torneo de 3 | Funciona directamente al minimizar |
> | Cruce | Uniforme por bloques, probabilidad 0.9 | No separa el inicio y la duración de una parcela |
> | Mutación | Probabilidad 1/(2N + 6) por gen, con N parcelas (1/18 en la finca de prueba) | Cambios pequeños que afinan el horario |
> | Reemplazo | Generacional, con 2 élites | No se pierden las mejores soluciones |
> | Parada | 200 generaciones, o 40 sin mejorar | Evita cálculos inútiles |
>
> **Mutación de cada gen:**
>
> - Inicio: desplazamiento aleatorio con desviación de 60 min, circular (1439 + 1 = 0).
> - Duración: desviación de 20 min, limitada a 0–180.
> - Potencia: desviación de 0.1, limitada a 0.3–1.0.
> - Inicios y duraciones se redondean a enteros.
>
> **Validación experimental:**
>
> 1. Repetir cada experimento con 10 semillas y reportar mejor, promedio y desviación.
> 2. Comparar con una búsqueda aleatoria con el mismo número de evaluaciones y con un horario manual.
> 3. Variar población y mutación para justificar los valores elegidos.

## 5. Variables y objetivos de optimización

El sistema optimiza tres métricas. Todas están normalizadas en el rango de 0 a 1, donde 0 representa el valor óptimo:

- Minimizar el desperdicio de agua por evaporación térmica.
- Minimizar la inestabilidad de la presión en la red (equivalente a maximizar la estabilidad).
- Minimizar el estrés hídrico de los cultivos.

### Variable 1: Desperdicio de agua por evaporación (por franjas horarias)

Mide qué fracción del agua aplicada por las válvulas se evapora antes de llegar a la raíz. En lugar de fórmulas meteorológicas complejas, el día se divide en 24 franjas de una hora agrupadas en 6 rangos base según la insolación, ajustados con la temperatura pronosticada.

| Franja horaria | Porcentaje de pérdida base |
|---|---|
| 12 am – 6 am | 5% |
| 6 am – 9 am | 7% |
| 9 am – 11 am | 9% |
| 11 am – 4 pm | 12% |
| 4 pm – 7 pm | 9% |
| 7 pm – 12 am | 5% |

**Cálculo paso a paso:**

1. **Ajuste por temperatura de cada hora:**

   `Porcentaje de pérdida = Porcentaje base × (1 + 0.02 × (Temperatura pronosticada − 25))`

   El resultado se acota siempre entre un mínimo de 3% (0.03) y un máximo de 15% (0.15). Si hace más de 25 °C la pérdida sube; si hace menos, baja.

2. **Litros por parcela y por franja:** para cada parcela y cada hora en que su válvula esté abierta (si un riego cruza dos horas, se divide en dos cálculos):

   `Litros aplicados = Caudal de la parcela (L/min) × Minutos abierta en esa franja`

   `Litros perdidos = Litros aplicados × Porcentaje de pérdida de esa franja`

3. **Totales y normalización:**

   `Evaporación = Litros perdidos totales ÷ Litros aplicados totales`

> **🆕 AÑADIDO (29/11/2026): Se usa el caudal real y nuevo caso límite**
>
> *Por qué se añadió:* con presión baja no llega todo el caudal; y si no se entrega ningún litro, la fórmula daría 0 ÷ 0.
>
> - `Litros aplicados` se calcula minuto a minuto con el **caudal real** (ver Variable 2), no con el nominal.
> - Sin válvulas abiertas en todo el día → Evaporación = **0**.
> - Con válvulas abiertas y ningún litro entregado → Evaporación = **1**, para que un horario que no entrega agua no puntúe como perfecto.

**Ejemplo de validación (temperatura constante de 25 °C):**

- Tomate: 50 L/min de 1:00 a 2:00 pm (franja de 12%). Aplica 50 × 60 = 3,000 L y pierde 3,000 × 0.12 = 360 L.
- Maíz: 30 L/min de 5:00 a 6:40 am:
  - De 5:00 a 6:00 am (5%): aplica 1,800 L, pierde 90 L.
  - De 6:00 a 6:40 am (7%): aplica 1,200 L, pierde 84 L.
- Resultado: perdidos = 360 + 90 + 84 = 534 L, aplicados = 6,000 L. Evaporación = 534 ÷ 6,000 = 0.089 (8.9% de pérdida).

> **🆕 AÑADIDO (29/11/2026): Limitación declarada: regar de más**
>
> *Por qué se añadió:* se decidió **no cambiar** el modelo en este punto; queda documentado como limitación de la versión 1.
>
> El agua aplicada que el cultivo no necesita no empeora la métrica de desperdicio, que solo considera la evaporación. El exceso sobre 100% de humedad se drena sin castigo. No se define una humedad máxima por cultivo.

### Variable 2: Estabilidad de la presión (minuto a minuto con distancias)

Evalúa cuánta presión llega realmente a cada parcela abierta considerando el mapa de la finca (distancia de tubería), cuántas válvulas trabajan juntas y la potencia de la bomba en esa franja. Castiga tanto quedarse sin presión suficiente como tener variaciones bruscas de presión a lo largo del día.

**Parámetros de referencia del modelo (calibrables según la finca):**

- Presión máxima de la bomba: 6 bar
- Coeficiente de pérdida por flujo compartido: 0.0002 bar / (L/min)²
- Coeficiente de pérdida por metro de tubería: 0.004 bar / m
- Presión mínima requerida por parcela: 2 bar

**Cálculo paso a paso (para cada uno de los 1,440 minutos del día):**

1. **Presión de salida de la bomba:**

   `Presión de salida = Presión máxima de la bomba × Nivel de potencia de la franja`

2. **Flujo total del minuto:**

   `Flujo total = Suma de caudales (L/min) de todas las válvulas abiertas en ese minuto`

3. **Verificación de capacidad máxima de flujo (restricción blanda):** Si Flujo total > Capacidad máxima de flujo de la bomba, ese minuto cuenta automáticamente como presión insuficiente para todas las parcelas abiertas.

4. **Pérdida por flujo compartido:**

   `Pérdida por flujo = Coeficiente de flujo × (Flujo total)²`

5. **Pérdida por distancia y presión entregada a cada parcela abierta:**

   `Pérdida por distancia = Coeficiente por metro × Distancia de la parcela (m)`

   `Presión que llega = max(0, Presión de salida − Pérdida por flujo − Pérdida por distancia)`

   Si Presión que llega < Presión mínima requerida, ese momento (minuto, parcela) cuenta como presión insuficiente.

**Castigos y resultado final:**

- **Castigo por presión insuficiente:**

  `Castigo insuficiencia = Momentos de riego con presión insuficiente ÷ Momentos de riego totales`

- **Castigo por variabilidad:** para cada minuto en que haya al menos una válvula abierta, se calcula el promedio de la presión que llega a las parcelas activas. Con esa serie del día:

  `Castigo variabilidad = min(1, Desviación estándar ÷ Promedio)`

- **Estabilidad combinada:**

  `Estabilidad = 0.6 × Castigo insuficiencia + 0.4 × Castigo variabilidad`

**Ejemplo de validación (bomba de 6 bar, potencia 0.8 → salida 4.8 bar):**

- Tomate: a 100 m, 50 L/min.
- Maíz: a 500 m, 30 L/min.
- Ambos abiertos a la vez: Flujo total = 80 L/min. Pérdida por flujo = 0.0002 × 80² = 1.28 bar.
  - Tomate recibe 4.8 − 1.28 − (0.004 × 100) = 3.12 bar (suficiente).
  - Maíz recibe 4.8 − 1.28 − (0.004 × 500) = 1.52 bar (insuficiente, requiere 2 bar).
- Maíz solo: Flujo total = 30 L/min. Pérdida por flujo = 0.0002 × 30² = 0.18 bar.
  - Maíz recibe 4.8 − 0.18 − 2.0 = 2.62 bar (suficiente).

> **🆕 AÑADIDO (29/11/2026): La presión baja reduce el agua entregada**
>
> *Por qué se añadió:* antes, una parcela sin presión suficiente recibía toda su agua en la simulación, y el estrés podía salir optimista. La reducción proporcional es una aproximación.
>
> Para cada minuto y cada parcela abierta:
>
> `Factor de presión = min(1, Presión que llega ÷ Presión mínima requerida)`
>
> `Factor de capacidad = min(1, Capacidad máxima de flujo ÷ Flujo total)`
>
> `Caudal real = Caudal nominal × Factor de presión × Factor de capacidad`
>
> - El **caudal real** se usa para la evaporación y el estrés hídrico.
> - El **caudal nominal** se sigue usando para el flujo total y las pérdidas de presión (evita un cálculo circular).
> - La métrica de estabilidad no cambia.
>
> **Ejemplo:** el maíz del ejemplo anterior recibe 1.52 bar con las dos válvulas abiertas. Su caudal real es 30 × (1.52 ÷ 2) = 22.8 L/min.

### Variable 3: Estrés hídrico (simulación hora por hora)

Simula la evolución de la humedad del suelo en cada parcela hora por hora durante las 24 horas. Revisar cada hora —en lugar de solo al final del día— garantiza que las parcelas que amanecen secas sean atendidas temprano y no pasen medio día sufriendo déficit.

**Regla de conversión y topes físicos:** Se asume una lámina aprovechable estándar de 100 mm de suelo agrícola. Dado que 1 mm de agua equivale a 1 L/m², la conversión queda unificada:

- **Agua que llegó a la raíz (puntos de humedad):** (Litros regados en la hora − Litros evaporados en la hora) ÷ Área de la parcela (m²)
- **Lluvia esperada (puntos de humedad):** Probabilidad de lluvia × Cantidad de lluvia esperada (mm)
- **Consumo del cultivo en la hora:** Consumo diario ÷ 24 en la versión inicial (el simulador queda preparado para recibir un vector de 24 pesos horarios si se desea concentrar mayor consumo al mediodía).
- **Límites físicos:** la humedad del suelo siempre se acota entre 0% y 100% (el excedente por encima de 100% se drena y no se acumula).

**Cálculo paso a paso (para cada parcela, horas 1 a 24):**

1. Partir de la humedad inicial reportada por el sensor de la parcela.
2. En cada hora:

   `Humedad final = clamp(Humedad inicial + Agua a la raíz + Lluvia esperada − Consumo del cultivo, 0, 100)`

3. Evaluar déficit horario:
   - Si Humedad final < Humedad mínima del cultivo: `Estrés de la hora = (Humedad mínima − Humedad final) ÷ Humedad mínima`
   - En caso contrario: `Estrés de la hora = 0`.
4. **Promedio diario por parcela:** `Estrés de la parcela = Suma del estrés de sus 24 horas ÷ 24`
5. **Estrés hídrico total (evitando sacrificar parcelas lejanas):** `Estrés hídrico = 0.5 × Promedio del estrés de todas las parcelas + 0.5 × Estrés de la parcela peor librada`

**Ejemplo de validación (tomate, humedad mínima 35%, inicia en 38%, consume 1.5 puntos/hora, riego en hora 5 aporta 10 puntos):**

| Hora | Humedad al final | ¿Debajo del mínimo? | Estrés de la hora |
|---|---|---|---|
| 1 | 36.5% | No | 0 |
| 2 | 35.0% | No | 0 |
| 3 | 33.5% | Sí | (35 − 33.5) ÷ 35 = 0.043 |
| 4 | 32.0% | Sí | (35 − 32.0) ÷ 35 = 0.086 |
| 5 | 40.5% | No | 0 |

En estas 5 horas el estrés promedio es (0.043 + 0.086) ÷ 5 ≈ 0.026. Si el riego se adelanta a la hora 2, las horas 3 y 4 no acumulan castigo.

> **🆕 AÑADIDO (29/11/2026): Convenciones de la simulación horaria**
>
> *Por qué se añadió:* para que dos implementaciones den el mismo resultado.
>
> - La hora 1 es 00:00–00:59 y la hora 24 es 23:00–23:59.
> - La parte de un riego que cruza medianoche moja el suelo en las primeras horas del mismo día simulado, como un ciclo que se repite.
> - Los litros regados y evaporados de cada hora se calculan con el caudal real.
> - Al comparar con la humedad mínima se usa una tolerancia muy pequeña (por ejemplo, 0.000000001), para que un 35% calculado como 34.9999999… no cuente como déficit.

## 6. Función de aptitud (Fitness)

Las tres métricas se combinan en una suma ponderada que el algoritmo genético busca minimizar hacia 0:

`Aptitud = 0.4 × Estrés hídrico + 0.3 × Evaporación + 0.3 × Estabilidad`

Los pesos son configurables por escenario, manteniendo por defecto mayor prioridad sobre el estrés hídrico de los cultivos.

> **🆕 AÑADIDO (29/11/2026): Pesos válidos y energía fuera del alcance**
>
> *Por qué se añadió:* el documento no restringía los pesos; y el ahorro de energía no es un objetivo planteado, además de que añadirlo obligaría a repartir de nuevo los pesos.
>
> - Los pesos no pueden ser negativos y deben sumar 1.
> - El consumo de energía de la bomba **no** forma parte de la aptitud en la versión 1. Queda como mejora futura.

> **🆕 AÑADIDO (29/11/2026): Nuevos pesos por defecto**
>
> *Por qué se añadió:* al revisar el modelo antes de programarlo, con los pesos originales no regar podía puntuar mejor que regar, aun habiendo cultivos bajo su mínimo. El estrés es un número pequeño y la evaporación tiene un costo casi fijo en cuanto se riega.
>
> `Aptitud = 0.6 × Estrés hídrico + 0.2 × Evaporación + 0.2 × Estabilidad`
>
> Sustituye a los pesos 0.4 / 0.3 / 0.3 de esta sección. Siguen siendo configurables y mantienen la prioridad en el cultivo. Donde la sección 7 menciona `0.4 × Estrés hídrico`, ahora es `0.6 × Estrés hídrico`.
>
> **Evidencia en la finca y el día de prueba** (menor es mejor):
>
> | Horario | Pesos 0.4 / 0.3 / 0.3 | Pesos 0.6 / 0.2 / 0.2 |
> |---|---|---|
> | No regar | 0.0181 | 0.0271 |
> | Riego manual sin estrés | 0.0256 | 0.0171 |
>
> Con los pesos nuevos, un prototipo del algoritmo genético obtuvo entre 0.011 y 0.013 en 3 ejecuciones, con estrés casi nulo. Es evidencia preliminar: una sola finca ficticia y pocas ejecuciones.
>
> **Limitación que permanece:** el prototipo abrió las válvulas entre 510 y 715 minutos, cuando se estima que bastan unos 343, porque regar de más no se penaliza.

> **🆕 AÑADIDO (29/11/2026): Reglas de programación del simulador**
>
> *Por qué se añadió:* para poder comprobar cada cálculo por separado y que datos inválidos no den resultados sin avisar.
>
> 1. Presión, caudal real, evaporación, humedad, estrés y estabilidad son funciones separadas; `evaluar` las une.
> 2. Un horario que no respeta las restricciones duras se rechaza con un error.
> 3. La capacidad de la bomba se compara con la misma tolerancia que los mínimos (0.000000001).
> 4. Las métricas se calculan siempre; las curvas para graficar solo se devuelven si se piden.
> 5. Hay una prueba de sentido común: en la finca de prueba, un riego manual sin estrés debe puntuar mejor que no regar.

## 7. Supuestos técnicos y manejo de casos límite

Para garantizar consistencia durante la implementación del simulador y del algoritmo genético, quedan fijadas las siguientes reglas:

- **Potencia por franjas:** la bomba usa 6 valores de potencia correspondientes a las 6 franjas de evaporación, acotados en [0.3, 1.0].
- **Sin presión negativa:** cualquier cálculo de presión entregada menor a 0 se fija en 0 bar antes de evaluar promedios y desviación estándar.
- **Individuo sin riego (duración = 0 en todas las parcelas):** para evitar divisiones entre cero (0 ÷ 0), Evaporación y Estabilidad devuelven 0.0. Si no hacía falta regar (por lluvia o humedad alta) es una solución válida; si los cultivos necesitaban agua, el término 0.4 × Estrés hídrico penaliza al individuo automáticamente.
- **Variabilidad con un solo minuto o presión constante:** si la desviación estándar es 0 o el promedio de presión activa es 0, el castigo por variabilidad se define como 0 (o 1 si el promedio es 0 habiendo riego activo).
- **Diversidad en el Top 3:** la tabla de salida selecciona los 3 mejores individuos distintos de la población final para evitar mostrar copias repetidas tras la convergencia.

> **🆕 AÑADIDO (29/11/2026): Reglas que precisan los casos límite**
>
> *Por qué se añadió:* había puntos ambiguos que podían dar resultados distintos según la implementación.
>
> - **Presión promedio cero (precisa la regla de variabilidad), en este orden:** sin riego → 0; con riego y promedio 0 → 1; desviación 0 → 0; en otro caso, min(1, desviación ÷ promedio).
> - **Límites de franja:** incluyen la hora inicial y excluyen la final (las 6:00 pertenecen a la franja 6–9).
> - **Desviación estándar:** poblacional.
> - **Capacidad excedida:** en la variabilidad entra la presión que da la fórmula; además, esos momentos cuentan como insuficientes.
> - **Clones en el Top 3:** dos cronogramas son clones si en cada parcela los inicios difieren menos de 15 min (distancia circular) y las duraciones menos de 10 min, y en cada franja las potencias difieren menos de 0.05. Si una parcela no se riega en ninguno, se ignora su hora de inicio. Se recorren los individuos del mejor al peor y se toman los tres primeros que no sean clones entre sí.

> **🆕 AÑADIDO (29/11/2026): Detalles del algoritmo genético y del Top 3**
>
> *Por qué se añadió:* faltaba definir algunos pasos para programarlo, y se detectó que dos cronogramas iguales en la práctica podían contarse como distintos.
>
> - Cada par de padres produce un hijo. Si no hay cruce (10%), el hijo copia al primer padre y puede mutar.
> - Mejorar significa bajar la aptitud más de 0.000000001.
> - Las élites no se vuelven a evaluar.
> - La población inicial es la generación 0.
> - La misma semilla, con los mismos datos y versiones de las librerías, da el mismo resultado.
> - La búsqueda se puede cancelar y devuelve lo mejor de la población en ese momento.
> - **Clones (precisa la regla de la sección 7):** además de ignorar el inicio de una parcela sin riego, se ignora la potencia de las franjas donde ninguno de los dos cronogramas riega, porque no cambia el resultado.
> - **Top 3:** sale de la población final. Si hay menos de tres cronogramas que no sean clones, se muestran los que haya, sin inventar alternativas.

> **🆕 AÑADIDO (29/11/2026): Configuración del algoritmo adoptada y varias ejecuciones**
>
> *Por qué se añadió:* en los experimentos, la configuración combinada mejoró la aptitud cerca de 10% en el día normal y 8% en el día seco; y repetir la búsqueda reduce el efecto de una mala semilla.
>
> - Sustituye a la configuración anterior: población **200**, máximo **100** generaciones y mutación **2/(2N + 6)** por gen (1/9 en la finca de prueba). El resto no cambia.
> - Opcionalmente se hacen 5 ejecuciones con semillas consecutivas. Se conserva la mejor y el Top 3 se forma entre las poblaciones finales de todas, sin clones.
> - La tabla del Top 3 muestra además los litros de cada opción. Es informativo: el agua usada no forma parte de la aptitud.
>
> **Limitación:** el modelo no penaliza el agua aplicada de más. El sistema reduce las pérdidas por evaporación y reparte el riego para evitar estrés, pero no minimiza el volumen de agua.

## 8. Clasificación de las restricciones 🆕

> **🆕 AÑADIDO (29/11/2026): Sección nueva**
>
> *Por qué se añadió:* para separar lo que ningún individuo puede violar de lo que solo se penaliza, y no confundirlo con los supuestos.
>
> **Restricciones duras** (ningún individuo puede violarlas):
>
> - Una sola bomba.
> - Un riego por parcela al día.
> - Inicio entre 0 y 1439, en minutos enteros.
> - Duración entre 0 y 180 minutos, en minutos enteros.
> - Potencia entre 0.3 y 1.0.
>
> **Restricciones blandas** (se pueden violar, pero empeoran la aptitud):
>
> - No superar la capacidad máxima de flujo.
> - Cumplir la presión mínima en cada parcela.
> - Mantener la humedad por encima del mínimo del cultivo.
>
> **Supuestos y casos límite:** las reglas de la sección 7 y las convenciones añadidas en cada variable. Los pesos no negativos que suman 1 son una restricción de configuración, no de los cronogramas.
