# 💧 Manual de Uso — AgroRiego

> [!NOTE]
> AgroRiego usa un **algoritmo genético** para proponer **a qué hora abrir y cerrar la válvula de cada parcela** y **con qué potencia trabajar la bomba** durante las próximas 24 horas. Busca que ningún cultivo se quede seco, perder poca agua por evaporación y mantener una presión estable.

---

## Instalar y abrir la aplicación

Necesitas Windows y Python (probado con Python 3.14.4). Todos los comandos se escriben en PowerShell, dentro de la carpeta del proyecto.

**Solo la primera vez:**

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Cada vez que quieras usarla:**

```powershell
.\.venv\Scripts\python.exe main.py
```

---

## ¿Cómo se ve la app?

```
┌──────────────────────────────────────────────────────────────────────┐
│  💧 AgroRiego                                                        │
│  Planifica cuándo y cuánto regar cada parcela en las próximas 24 h   │
├──────────────────────────────────────────────────────────────────────┤
│  🌱 1. Mi finca   🌤️ 2. El día   ⚙️ 3. Optimizar   📊 4. Resultados   │
├──────────────────────────────────────────────────────────────────────┤
│  Título de la página                                                 │
│  ▌ Instrucción: qué hacer en este paso                               │
│                                                                      │
│  ┌ Tarjeta ───────────────────────────────────────────────────────┐  │
│  │ Datos, tablas y botones de la sección                          │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                              [ Siguiente → ]         │
└──────────────────────────────────────────────────────────────────────┘
```

Las pestañas se usan en orden, del 1 al 4. La aplicación **abre con una finca y un día de ejemplo** (datos ficticios), así que puedes probarla sin escribir nada.

> [!TIP]
> Deja el cursor encima de un campo o del título de una columna para ver qué significa. Si no ves algo, desplázate hacia abajo.

---

## Paso a paso para usarla

### 1️⃣ Mi finca: describe lo que casi no cambia

| Sección | Dato | Qué poner |
|---|---|---|
| Datos generales | Nombre de la finca | Un nombre para reconocerla |
| | Identificador | Un texto corto; relaciona la finca con sus archivos de día |
| Bomba | Presión máxima (bar) | Presión al 100 % de potencia. Mayor que 0 |
| | Capacidad máxima (L/min) | Litros por minuto que puede mover a la vez. Mayor que 0 |
| Red de tuberías | Pérdida por flujo (bar/(L/min)²) | Presión que se pierde al compartir la red. 0 o más |
| | Pérdida por distancia (bar/m) | Presión que se pierde por metro de tubería. 0 o más |
| | Presión mínima (bar) | La necesaria para regar bien. Mayor que 0 |
| Cultivos | Cultivo | Nombre, sin repetir |
| | Humedad mínima (%) | Debajo de este valor hay estrés. Mayor que 0 y hasta 100 |
| | Consumo diario (puntos) | Humedad que gasta al día (1 punto = 1 mm). 0 o más |
| Parcelas | Parcela | Identificador único, por ejemplo `P1` |
| | Cultivo | Doble clic y elige de la lista |
| | Área (m²) | Mayor que 0 |
| | Caudal (L/min) | Lo que entrega su válvula. Mayor que 0 |
| | Distancia (m) | Tubería desde la bomba. 0 o más |

> [!IMPORTANT]
> Registra primero los **cultivos** y después las **parcelas**. Si cambias el nombre de un cultivo, vuelve a elegirlo en las parcelas que lo usaban.

Puedes escribir decimales con punto o con coma (`800.5` u `800,5`).

### 2️⃣ El día: anota lo que cambia cada día

- **Nombre del día:** por ejemplo, `Lunes caluroso`.
- **Humedad del suelo:** la lectura de cada parcela al inicio del día, de 0 a 100.
- **Pronóstico de 24 horas:** para cada hora, temperatura (°C), probabilidad de lluvia (de 0 a 1) y lluvia esperada (mm). La fila `00:00` es de 00:00 a 00:59.

> [!TIP]
> Si no va a llover, deja `0` en las dos columnas de lluvia.

### 3️⃣ Optimizar: busca el plan

| Opción | Qué significa | Valor recomendado |
|---|---|---|
| 💧 Estrés hídrico | Importancia de que ningún cultivo se quede seco | 0.60 |
| ☀️ Evaporación | Importancia de perder poca agua por calor | 0.20 |
| 🔧 Estabilidad de la presión | Importancia de una presión suficiente y pareja | 0.20 |
| Semilla | Con los mismos datos y semilla sale el mismo plan | 0 |
| Búsquedas | 1 (más rápido) o 5 (conserva la mejor) | 1 para probar, 5 para el plan final |

Los tres pesos **deben sumar 1**; la pantalla te avisa. Pulsa **▶ Optimizar riego** y espera a que termine la barra de progreso.

Con la finca de ejemplo, en el equipo de desarrollo, 1 búsqueda tardó unos 16 a 20 segundos y 5 búsquedas unos 73.

> [!IMPORTANT]
> Si das poco peso al estrés hídrico, el programa puede recomendar **no regar** aunque haya cultivos bajo su mínimo.

### 4️⃣ Resultados: lee el plan

Verás **hasta tres planes distintos**. El marcado con ⭐ es el mejor. Haz clic en una fila para ver su detalle.

| Vista | Qué muestra |
|---|---|
| 🕒 Horarios | A qué hora abrir y cerrar cada válvula, y la potencia de la bomba por franja |
| 📅 Línea de tiempo | Válvulas abiertas y potencia a lo largo de las 24 horas |
| 📈 Evolución de la búsqueda | Cómo mejoraron el promedio y el mejor plan en cada generación |

---

## Botones

| Botón | Pestaña | ¿Para qué sirve? |
|---|---|---|
| **📂 Abrir finca… / Abrir día…** | 1 y 2 | Cargar un archivo guardado |
| **💾 Guardar finca… / Guardar día…** | 1 y 2 | Guardar lo que ves en un archivo `.json` |
| **➕ Agregar cultivo / parcela** | 1 | Añadir una fila vacía |
| **🗑 Quitar seleccionado / seleccionada** | 1 | Borrar la fila donde está el cursor |
| **Siguiente → / ← Mi finca** | 1 y 2 | Moverte entre pasos |
| **↺ Valores recomendados** | 3 | Volver a los pesos 0.60 / 0.20 / 0.20 |
| **▶ Optimizar riego** | 3 | El botón principal: busca los mejores planes |
| **■ Cancelar** | 3 | Detener la búsqueda y ver lo mejor encontrado hasta ese momento |
| **Ir a optimizar →** | 4 | Aparece cuando aún no hay resultados |
| **⬇ Exportar resultados…** | 4 | Guardar los planes junto con los datos, pesos, semilla y configuración usados |

> [!WARNING]
> Al guardar, usa un **nombre nuevo** si no quieres reemplazar los archivos de ejemplo.

---

## Cómo leer el resultado

Ejemplo real con la finca y el día de ejemplo, semilla 0 y 1 búsqueda:

```
Plan ⭐ 1                          Aptitud 0.0118
Estrés 0.0023 · Evaporación 4.4 % · Estabilidad 0.0081 · Agua 20 640 L

Parcela   Abrir    Cerrar   Duración
P1        00:20    02:00    100 min
P2        19:21    22:21    180 min
P3        04:33    05:49     76 min
P4        04:31    05:50     79 min
P5        No se riega
P6        00:02    02:02    120 min
```

**¿Qué significa cada dato?**

| Dato | Significado |
|---|---|
| **Aptitud** | Calificación total del plan. **Menor es mejor** |
| **Estrés hídrico** | 0 significa que ningún cultivo quedó bajo su humedad mínima |
| **Evaporación** | Parte del agua aplicada que se pierde antes de llegar a la raíz |
| **Estabilidad** | 0 significa presión suficiente y sin variaciones |
| **Agua usada (L)** | Litros del plan. Es informativo: **no** cuenta en la aptitud |
| **Potencia** | Fracción de la presión máxima de la bomba (1.00 = máxima) |

Los planes 2 y 3 son alternativas. Si dos se parecen en aptitud, puedes elegir el que **gaste menos agua**.

> [!NOTE]
> Un riego que empieza antes de medianoche puede terminar en la madrugada. Por ejemplo, abrir a las 23:30 y cerrar a las 00:30.

---

## Casos de uso típicos

Los resultados indicados se obtuvieron con la finca de ejemplo, semilla 0.

### 🟢 Caso 1: Día normal

1. Abre la aplicación.
2. Ve a **3. Optimizar** y pulsa **▶ Optimizar riego**.
3. Resultado: estrés casi nulo y P5 sin riego, porque no lo necesita.

### 🟡 Caso 2: Suelo más seco

1. En **2. El día**, resta 8 puntos a la humedad de cada parcela.
2. Optimiza.
3. Resultado: riegos mucho más largos (varios de 180 minutos) y un estrés cercano a 0.05.

> [!NOTE]
> En este caso queda estrés porque algunas parcelas **no alcanzan a recuperarse** ni regando los 180 minutos permitidos.

### 🔵 Caso 3: Va a llover

1. En **2. El día**, en las filas `00:00` y `01:00` pon probabilidad `1` y lluvia `5` mm.
2. Optimiza.
3. Resultado: el mejor plan es **no regar**.

### ⚪ Caso 4: El suelo ya tiene suficiente agua

1. Pon humedad `80` en todas las parcelas.
2. Optimiza.
3. Resultado: el mejor plan es **no regar** (aptitud 0).

Los planes 2 y 3 pueden proponer algún riego; son peores que el primero.

### 🟣 Caso 5: Usar tu propia finca

1. En **1. Mi finca**, cambia el nombre y el **identificador**.
2. Edita la bomba, la red, los cultivos y las parcelas.
3. En **2. El día**, escribe la humedad de cada parcela y el pronóstico.
4. Guarda la finca y el día con nombres nuevos.
5. Optimiza.

---

## Archivos que usa la aplicación

| Archivo | Contiene |
|---|---|
| `escenarios/finca_prueba.json` | Finca de ejemplo: bomba, red, cultivos y parcelas |
| `escenarios/dia_normal.json` | Día de ejemplo: humedad inicial y clima de 24 horas |
| Resultados exportados | Planes encontrados y todo lo necesario para repetirlos |

Cada archivo de día pertenece a una finca. Si abres **otra finca**, la humedad se borra para no mezclar datos: abre o captura el día correspondiente.

---

## Detalles del algoritmo (para el reporte)

Es un **algoritmo genético** programado con NumPy.

- **Individuo:** para cada parcela, minuto de inicio (0 a 1439) y duración (0 a 180); además, 6 potencias de bomba (0.3 a 1.0).
- **Franjas de potencia:** 0–6, 6–9, 9–11, 11–16, 16–19 y 19–24 horas.
- **Aptitud (se minimiza):** `0.6 × Estrés hídrico + 0.2 × Evaporación + 0.2 × Estabilidad`.

| Elemento | Valor |
|---|---|
| Población | 200, inicial aleatoria |
| Selección | Torneo de 3 |
| Cruce | Uniforme por bloques, probabilidad 0.9 |
| Mutación | 2/(2N + 6) por gen, con N parcelas |
| Reemplazo | Generacional, con 2 élites |
| Parada | 100 generaciones, o 40 sin mejorar |
| Top 3 | Sin clones |

Las fórmulas completas están en [Agroriego.md](Agroriego.md) y los experimentos en [Plan de Desarrollo y Métricas](<Plan de Desarrollo y Métricas.md>).

---

## Limitaciones: qué no hace

- **No minimiza el agua usada.** Puede regar más de lo necesario.
- **No garantiza el mejor plan posible.** Otra semilla puede dar un resultado distinto.
- Permite **un solo riego** por parcela al día, de hasta 180 minutos.
- Supone **una sola bomba** y una red simplificada.
- Describe cada cultivo solo con su humedad mínima y su consumo diario.
- **No decide la distribución física** de parcelas ni de tuberías.
- Se probó con una finca **ficticia** de 6 parcelas; no está validado en campo.

---

## Errores comunes

| Error / situación | Qué hacer |
|---|---|
| Sale **"Corrija los datos antes de optimizar"** | Lee la lista del mensaje. `parcelas[0]` es la **primera** fila de la tabla, `parcelas[1]` la segunda |
| `area_m2: debe ser un número mayor que 0` | Hay un texto, un cero o una celda vacía |
| `'Arroz' no está en el catálogo de cultivos` | Agrega ese cultivo o elige otro de la lista |
| `Los pesos deben sumar 1` | Pulsa **↺ Valores recomendados** o ajusta los números |
| Falta la humedad de una parcela | Complétala en **2. El día** |
| `el día es de la finca '…'` | Ese archivo de día es de otra finca; abre el correcto |
| ⚠ `no alcanza la presión mínima ni regando sola` | Revisa distancia, caudal y presión de la bomba. Se puede optimizar igual |
| La optimización tarda mucho | Es normal con 5 búsquedas o muchas parcelas. Puedes **Cancelar** |
| Solo aparecen 1 o 2 planes | No hubo tres planes realmente distintos |
| Quiero comparar dos escenarios | Exporta los resultados del primero, cambia los datos y optimiza de nuevo |
