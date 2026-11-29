# Resumen {-}

Este proyecto aborda la calendarización del riego en fincas agrícolas donde varias parcelas comparten una bomba y una red de tuberías, mediante técnicas de Inteligencia Artificial. Se implementó un algoritmo genético que decide, para las próximas 24 horas, la hora de apertura y la duración del riego de cada parcela, así como la potencia de la bomba por franja horaria. Cada propuesta se evalúa con un simulador que considera el estrés hídrico de los cultivos, el agua perdida por evaporación y la estabilidad de la presión. El sistema presenta hasta tres planes de riego distintos en una interfaz gráfica. En las pruebas con una finca ficticia de seis parcelas, el algoritmo obtuvo mejores resultados que una búsqueda aleatoria y que no regar; entre sus limitaciones destaca que no minimiza el volumen de agua utilizado.

# Abstract {-}

This project addresses irrigation scheduling on farms where several plots share a single pump and pipe network, using Artificial Intelligence techniques. A genetic algorithm was implemented to decide, for the next 24 hours, the opening time and irrigation duration of each plot, as well as the pump power for each time band. Every candidate schedule is evaluated by a simulator that considers crop water stress, water lost to evaporation and pressure stability. The system presents up to three different irrigation plans through a graphical interface. In tests with a fictitious six-plot farm, the algorithm outperformed both random search and not irrigating; its main limitation is that it does not minimize the volume of water used.

# AGRORIEGO: SISTEMA EVOLUTIVO DE CALENDARIZACIÓN PARA EL RIEGO AGRÍCOLA DE PRESIÓN CONTROLADA

## Planteamiento del problema

En las fincas agrícolas grandes, los cultivos se dividen en parcelas que comparten una misma red de tuberías y bombeo. Cada cultivo (por ejemplo, tomate o maíz) tiene requerimientos distintos de humedad, y regar en horas de alta insolación provoca que parte del agua se evapore antes de llegar a la raíz.

Si se abren demasiadas válvulas al mismo tiempo, la presión cae y las parcelas, en especial las más lejanas, no se riegan correctamente. Una mala calendarización genera estrés hídrico en los cultivos o desperdicia agua, un recurso costoso y escaso.

El problema consiste en encontrar un cronograma diario de riego que mantenga los cultivos sobre su humedad mínima, pierda poca agua por evaporación y conserve una presión suficiente y estable. El número de combinaciones posibles es demasiado grande para revisarlas todas, por lo que se utiliza un algoritmo genético.

## Variables de decisión

Son los valores que el algoritmo puede modificar.

| Variable | Cantidad | Rango | Tipo |
| :--- | :--- | :--- | :--- |
| **Hora de apertura** de la válvula de cada parcela | Una por parcela | 0 a 1439 (minuto del día) | Entero |
| **Duración del riego** de cada parcela | Una por parcela | 0 a 180 minutos (0: no se riega) | Entero |
| **Potencia de la bomba** principal | Una por cada una de las 6 franjas | 0.3 a 1.0 | Real |

Las franjas de potencia son 0–6, 6–9, 9–11, 11–16, 16–19 y 19–24 horas. Con $N$ parcelas, cada solución tiene $2N + 6$ valores (18 en la finca de prueba).

## Variables de optimización

Son las magnitudes que se miden en cada solución. Las tres se expresan entre 0 y 1, donde 0 es lo ideal.

| Variable | Qué mide | Cómo se calcula |
| :--- | :--- | :--- |
| **Evaporación** ($E$) | Fracción del agua aplicada que se pierde antes de llegar a la raíz | Litros perdidos entre litros aplicados, con un porcentaje por hora según la franja y la temperatura |
| **Inestabilidad de la presión** ($P$) | Falta de presión y variaciones a lo largo del día | $0.6 \times$ insuficiencia $+ 0.4 \times$ variabilidad, minuto a minuto |
| **Estrés hídrico** ($H$) | Déficit de humedad de los cultivos | $0.5 \times$ promedio de las parcelas $+ 0.5 \times$ la parcela peor librada, hora por hora |

## Objetivos de optimización

* Minimizar el desperdicio de agua por evaporación.
* Maximizar la estabilidad de la presión (equivalente a minimizar $P$).
* Minimizar el estrés hídrico de los cultivos.

Los tres objetivos se combinan en una función de aptitud que se **minimiza**:

$$\text{Aptitud} = 0.6 \times H + 0.2 \times E + 0.2 \times P$$

Los pesos se pueden modificar en la interfaz; deben ser no negativos y sumar 1.

## Base de conocimiento

Son los datos fijos de la finca.

| Elemento | Contenido |
| :--- | :--- |
| **Topología de la finca** | Por parcela: cultivo, área (m²), caudal (L/min) y distancia de tubería a la bomba (m) |
| **Catálogo de cultivos** | Humedad mínima (%) y consumo diario de humedad |
| **Bomba** | Presión máxima (bar) y capacidad máxima de flujo (L/min) |
| **Red de tuberías** | Presión mínima requerida (bar) y coeficientes de pérdida por flujo compartido y por distancia |
| **Reglas del modelo** | Porcentajes base de evaporación por franja y lámina aprovechable de 100 mm |

## Entradas al sistema

Son los datos que cambian cada día o en cada ejecución.

| Entrada | Detalle |
| :--- | :--- |
| **Pronóstico del clima** de 24 horas | Por hora: temperatura (°C), probabilidad de lluvia (0 a 1) y lluvia esperada (mm) |
| **Lecturas de los sensores** | Humedad inicial del suelo en cada parcela (%) |
| **Preferencias de la búsqueda** | Pesos de la aptitud, semilla y número de búsquedas (1 o 5) |

Las lecturas se capturan en la interfaz o se cargan desde un archivo JSON; el sistema no está conectado a sensores físicos ni a un servicio de pronóstico.

## Salidas esperadas del sistema

* **Tabla de los mejores individuos:** hasta tres cronogramas distintos, con su aptitud, el desglose de métricas y los litros utilizados.
* **Horarios:** apertura, cierre y duración de cada válvula, y potencia de la bomba por franja.
* **Gráfica de línea de tiempo:** activación de las válvulas y potencia de la bomba a lo largo de las 24 horas.
* **Gráficas de evolución de la aptitud:** promedio poblacional y mejor individuo por generación.
* **Exportación:** archivo JSON con los planes y los datos y la configuración usados.

## Cambios respecto a la propuesta inicial

Las entradas y salidas propuestas se conservan, con las siguientes precisiones y diferencias.

| Aspecto | Propuesta inicial | Sistema implementado |
| :--- | :--- | :--- |
| Potencia de la bomba | Un nivel asignado | Seis niveles, uno por franja horaria |
| Duración del riego | Sin límite indicado | 0 a 180 minutos, un riego por parcela al día |
| Horas de insolación | Evitar regar en ellas | No se prohíben: se penalizan con mayor evaporación |
| Cuota hídrica diaria | Asegurar que todas la reciban | **No se garantiza:** el déficit se penaliza como estrés hídrico |
| Desperdicio de agua | Evitar desperdiciar miles de litros | Solo se minimiza la evaporación; **el volumen aplicado no se penaliza** |
| Cultivos | Requerimiento ideal de humedad | Humedad mínima y consumo diario |
| Base de conocimiento | Distancias, cultivos y capacidad de flujo | Se añadieron área, caudal, presión y coeficientes de la red |
| Presión baja | No especificado | Reduce proporcionalmente el agua que entrega la válvula |
| Entradas del clima | Temperatura y probabilidad de lluvia | Se añadió la cantidad de lluvia esperada |
| Salidas | Tres mejores, línea de tiempo y evolución | Igual; pueden ser menos de tres si no hay planes distintos, y se añadieron litros y exportación |
| Pesos de la aptitud | No especificados (el diseño inicial usaba 0.4 / 0.3 / 0.3) | 0.6 / 0.2 / 0.2 |

El cambio de pesos se debió a que, con 0.4 / 0.3 / 0.3, no regar podía obtener mejor calificación que regar aun con cultivos bajo su mínimo.

## Especificación del algoritmo genético

### Representación del individuo

Cada individuo es un cronograma diario completo:

$$X = (i_1, \dots, i_N,\; d_1, \dots, d_N,\; p_1, \dots, p_6)$$

donde $i$ es el minuto de inicio, $d$ la duración y $p$ la potencia por franja. El día es circular: un riego de las 23:30 durante 60 minutos termina a las 00:30.

### Población inicial

200 individuos generados al azar dentro de los rangos de cada variable.

### Restricciones

| Tipo | Restricción |
| :--- | :--- |
| **Duras** | Una sola bomba; un riego por parcela al día; inicio, duración y potencia dentro de sus rangos |
| **Blandas** (se penalizan) | Capacidad máxima de flujo, presión mínima y humedad mínima del cultivo |

### Operadores

| Elemento | Configuración |
| :--- | :--- |
| **Selección** | Torneo de 3 individuos |
| **Cruce** | Uniforme por bloques (inicio y duración de una parcela van juntos), probabilidad 0.9 |
| **Mutación** | Probabilidad $2/(2N+6)$ por gen; desviación de 60 min en el inicio, 20 min en la duración y 0.1 en la potencia |
| **Reemplazo** | Generacional con 2 élites |
| **Parada** | 100 generaciones, o 40 sin mejorar |
| **Diversidad** | El Top 3 descarta clones |

# Implementación

El sistema está programado en Python. El cálculo usa NumPy, la interfaz PySide6 y las gráficas Matplotlib. La lógica del modelo y del algoritmo está separada de la interfaz.

| Módulo | Responsabilidad |
| :--- | :--- |
| `datos.py` | Carga, validación y guardado de los datos |
| `simulador.py` | Presión, evaporación, humedad y aptitud |
| `genetico.py` | Algoritmo genético y Top 3 |
| `experimentos.py` | Comparaciones y variación de parámetros |
| `ui.py`, `graficas.py`, `estilo.py` | Interfaz gráfica |

Para comprobar el simulador se reprodujeron los ejemplos de cálculo de la especificación y se contrastó con una versión escrita con bucles.

```python
# label: CODE::Aptitud caption: "Evaluación de un individuo (función de aptitud)"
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

# label: CODE::Cruce caption: "Cruce uniforme por bloques"
def cruzar(a, b, rng):
    """Cruce uniforme por bloques: inicio y duración de una parcela van juntos."""
    de_b = rng.random(len(a.inicios)) < 0.5
    potencia_de_b = rng.random(N_FRANJAS) < 0.5
    return Individuo(
        np.where(de_b, b.inicios, a.inicios),
        np.where(de_b, b.duraciones, a.duraciones),
        np.where(potencia_de_b, b.potencias, a.potencias),
    )

# label: CODE::Mutacion caption: "Mutación de un individuo"
def mutar(individuo, config, rng):
    """Desplaza cada gen, con cierta probabilidad, sin salir de sus rangos."""
    n = len(individuo.inicios)
    prob = config.prob_mutacion
    if prob is None:
        prob = min(1.0, 2 / (2 * n + N_FRANJAS))

    inicios = individuo.inicios + np.where(
        rng.random(n) < prob, np.rint(rng.normal(0, config.sigma_inicio, n)), 0).astype(int)
    duraciones = individuo.duraciones + np.where(
        rng.random(n) < prob, np.rint(rng.normal(0, config.sigma_duracion, n)), 0).astype(int)
    potencias = individuo.potencias + np.where(
        rng.random(N_FRANJAS) < prob, rng.normal(0, config.sigma_potencia, N_FRANJAS), 0)
    return Individuo(
        inicios % sim.MINUTOS,  # el día es circular
        np.clip(duraciones, 0, sim.DURACION_MAX),
        np.clip(potencias, sim.POTENCIA_MIN, sim.POTENCIA_MAX),
    )

# label: CODE::Genetico caption: "Ciclo principal del algoritmo genético"
def optimizar(finca, dia, config=Config(), pesos=sim.PESOS_POR_DEFECTO,
              semilla=0, al_avanzar=None):
    """Busca los mejores cronogramas.

    ``al_avanzar(generacion, mejor, promedio)`` se llama tras cada generación;
    si devuelve ``False`` la búsqueda se detiene. La población final nunca es
    peor que las anteriores gracias a las élites.
    """
    rng = np.random.default_rng(semilla)
    n = len(finca.parcelas)
    evaluaciones = 0

    def evaluar(individuo):
        nonlocal evaluaciones
        evaluaciones += 1
        return Solucion(individuo, sim.evaluar(
            finca, dia, individuo.inicios, individuo.duraciones,
            individuo.potencias, pesos))

    poblacion = [evaluar(individuo_aleatorio(n, rng)) for _ in range(config.poblacion)]
    historial_mejor, historial_promedio = [], []
    record, sin_mejora, generacion = float("inf"), 0, 0

    while True:
        aptitudes = [s.aptitud for s in poblacion]
        mejor, promedio = min(aptitudes), float(np.mean(aptitudes))
        historial_mejor.append(mejor)
        historial_promedio.append(promedio)
        if mejor < record - MEJORA_MINIMA:
            record, sin_mejora = mejor, 0
        else:
            sin_mejora += 1

        if al_avanzar is not None and al_avanzar(generacion, mejor, promedio) is False:
            motivo = "cancelado"
        elif generacion >= config.max_generaciones:
            motivo = "maximo"
        elif sin_mejora >= config.paciencia:
            motivo = "paciencia"
        else:
            nueva = sorted(poblacion, key=lambda s: s.aptitud)[:config.elites]
            while len(nueva) < config.poblacion:
                padre = torneo(poblacion, config.torneo, rng)
                madre = torneo(poblacion, config.torneo, rng)
                hijo = padre.individuo
                if rng.random() < config.prob_cruce:
                    hijo = cruzar(padre.individuo, madre.individuo, rng)
                nueva.append(evaluar(mutar(hijo, config, rng)))
            poblacion = nueva
            generacion += 1
            continue
        break

    return ResultadoGenetico(
        mejores_distintos(poblacion), tuple(historial_mejor), tuple(historial_promedio),
        generacion, evaluaciones, semilla, motivo)
```

# Resultados

A continuación se presentan tres casos ejecutados en la aplicación con la finca de prueba (Anexo A), semilla 0, una búsqueda y los pesos por defecto. Los datos son ficticios.

## Caso 1

### Descripción

Día normal: día cálido sin lluvia, con la humedad inicial del Anexo A.

### Datos de entrada y objetivo

* **Entrada:** temperaturas de 18 a 32 °C, sin lluvia. sin riego, P1, P2, P3, P4 y P6 terminarían el día bajo su mínimo; P5 no necesita agua.
* **Objetivo:** mantener los cultivos sobre su mínimo con poca evaporación y presión estable.

![Datos del día normal](images/caso1_estado_inicial.png)

### Solución

| Parcela | Abrir | Cerrar | Duración (min) |
| :--- | :--- | :--- | :--- |
| P1 | 00:20 | 02:00 | 100 |
| P2 | 19:21 | 22:21 | 180 |
| P3 | 04:33 | 05:49 | 76 |
| P4 | 04:31 | 05:50 | 79 |
| P5 | No se riega | | 0 |
| P6 | 00:02 | 02:02 | 120 |

![Tres mejores planes del día normal](images/caso1_solucion.png)

![Línea de tiempo del día normal](images/caso1_linea_de_tiempo.png)

### Ejecución

100 generaciones, 20 000 evaluaciones y unos 18 segundos. Mejor plan: aptitud 0.0118, estrés 0.0023, evaporación 4.4 %, estabilidad 0.0081 y 20 640 L.

![Evolución de la aptitud en el día normal](images/caso1_ejecucion.png)

### Comentarios

El algoritmo concentra los riegos en la noche y la madrugada, cuando la evaporación es menor, y no riega P5. El estrés es casi nulo, aunque no cero. Los otros dos planes tienen una aptitud muy parecida pero usan más agua (23 690 y 23 350 L).

## Caso 2

### Descripción

Suelo seco: el mismo día con 8 puntos menos de humedad inicial en todas las parcelas.

### Datos de entrada y objetivo

* **Entrada:** P1 a P6 con 30, 25, 34, 28, 37 y 33 % de humedad.
* **Objetivo:** reducir el estrés de las parcelas que empiezan bajo su mínimo.

![Datos del día con suelo seco](images/caso2_estado_inicial.png)

### Solución

| Parcela | Abrir | Cerrar | Duración (min) |
| :--- | :--- | :--- | :--- |
| P1 | 23:59 | 02:49 | 170 |
| P2 | 02:49 | 05:49 | 180 |
| P3 | 05:44 | 08:44 | 180 |
| P4 | 23:59 | 02:59 | 180 |
| P5 | No se riega | | 0 |
| P6 | 03:00 | 06:00 | 180 |

![Tres mejores planes del día con suelo seco](images/caso2_solucion.png)

![Línea de tiempo del día con suelo seco](images/caso2_linea_de_tiempo.png)

### Ejecución

100 generaciones, 20 000 evaluaciones y unos 18 segundos. Mejor plan: aptitud 0.0436, estrés 0.0510, evaporación 4.6 %, estabilidad 0.0186 y 32 800 L.

![Evolución de la aptitud en el día con suelo seco](images/caso2_ejecucion.png)

### Comentarios

Los riegos se alargan hasta el máximo permitido o cerca de él (P1: 170 minutos) y se reparten a lo largo de la madrugada. Queda estrés porque P1, P2, P3, P4 y P6 no pueden terminar el día sobre su mínimo ni regando 180 minutos (P1 por muy poco): es un límite del alcance, que permite un solo riego por parcela, no del algoritmo.

## Caso 3

### Descripción

Lluvia: el día normal con 5 mm de lluvia segura a las 00:00 y otros 5 mm a la 01:00.

### Datos de entrada y objetivo

* **Entrada:** humedad del Anexo A y 10 mm de lluvia en la madrugada.
* **Objetivo:** reconocer si todavía hace falta regar.

![Datos del día con lluvia](images/caso3_estado_inicial.png)

### Solución

El mejor plan es **no regar** ninguna parcela.

![Tres mejores planes del día con lluvia](images/caso3_solucion.png)

![Línea de tiempo del día con lluvia](images/caso3_linea_de_tiempo.png)

### Ejecución

La búsqueda se detuvo tras 55 generaciones al no encontrar mejoras (11 090 evaluaciones, unos 8 segundos). Mejor plan: aptitud 0, sin estrés y 0 L.

![Evolución de la aptitud en el día con lluvia](images/caso3_ejecucion.png)

### Comentarios

La lluvia basta para mantener los cultivos sobre su mínimo. Los planes 2 y 3 riegan un poco (1 480 y 1 080 L) y por eso obtienen una aptitud peor. Cuando no se riega, las potencias mostradas no tienen efecto.

## Comparación con otros métodos

Aptitud media con 20 semillas (**menor es mejor**):

| Método | Día normal | Suelo seco |
| :--- | :--- | :--- |
| **Algoritmo genético** | **0.0112** | **0.0444** |
| Búsqueda aleatoria con evaluaciones similares | 0.0228 | 0.1044 |
| Horario manual | 0.0171 | 0.1170 |
| No regar | 0.0271 | 0.1483 |

El horario manual (riego de madrugada, una parcela tras otra, con 343 minutos en total) se diseñó para el día normal, por lo que la comparación en el día seco lo desfavorece. En el día normal ese horario no tiene estrés y usa menos agua que el algoritmo, aunque obtiene peor aptitud.

# Conclusiones y recomendaciones

## Conclusiones

El algoritmo genético resultó útil para calendarizar el riego en el escenario de prueba: superó a la búsqueda aleatoria en todas las semillas evaluadas y propuso planes coherentes ante un día normal, un suelo seco y la lluvia.

El diseño de la función de aptitud fue decisivo. Con los pesos iniciales el sistema podía preferir no regar, lo que obligó a revisarlos. También se observó que lo que no se mide no se optimiza: al no penalizar el volumen de agua, el algoritmo puede regar bastante más de lo necesario.

Los resultados se obtuvieron con una finca ficticia de seis parcelas; el sistema no está validado en campo y no garantiza encontrar el óptimo.

## Recomendaciones

* **Penalizar el agua en exceso.** En un prototipo, añadir una métrica con peso 0.10 redujo el agua media de 21 212 a 14 964 L en el día normal sin aumentar el estrés medio (de 0.0014 a 0.0008). No se incorporó al modelo.
* **Validar con datos reales** de una finca y calibrar los coeficientes de la red y los datos de cada cultivo.
* **Ampliar el modelo** para admitir más de un riego por parcela, distintos tipos de suelo y etapas del cultivo.
* **Conectar fuentes automáticas** de sensores y pronóstico del clima.
* **Considerar el consumo de energía** de la bomba como objetivo.

# Anexos

## Anexo A - Finca de prueba (datos ficticios)

Bomba de 6 bar y 140 L/min; presión mínima de 2 bar; pérdida de 0.0002 bar/(L/min)² por flujo y 0.004 bar/m por distancia.

| Parcela | Cultivo | Área (m²) | Caudal (L/min) | Distancia (m) | Humedad inicial |
| :--- | :--- | :--- | :--- | :--- | :--- |
| P1 | Tomate | 800 | 50 | 100 | 38 % |
| P2 | Maíz | 1000 | 40 | 500 | 33 % |
| P3 | Chile | 600 | 30 | 250 | 42 % |
| P4 | Tomate | 700 | 40 | 350 | 36 % |
| P5 | Maíz | 900 | 45 | 150 | 45 % |
| P6 | Chile | 500 | 25 | 450 | 41 % |

| Cultivo | Humedad mínima | Consumo diario (puntos) |
| :--- | :--- | :--- |
| Tomate | 35 % | 6 |
| Maíz | 30 % | 5 |
| Chile | 40 % | 5 |

## Anexo B - Manual de Uso del Sistema

El paso a paso de la instalación, las pestañas, los botones, los casos de uso y los errores comunes está en el [Manual de Uso](manual_de_uso.md).

## Anexo C - Especificación del modelo

Las fórmulas completas, los ejemplos de validación y los casos límite están en [Agroriego.md](Agroriego.md). Los experimentos están en el [Plan de Desarrollo y Métricas](<Plan de Desarrollo y Métricas.md>).
