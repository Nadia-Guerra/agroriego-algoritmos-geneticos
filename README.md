# 💧 AgroRiego

Sistema evolutivo de calendarización para el riego agrícola de presión controlada. Trabajo académico en Python.

AgroRiego usa un **algoritmo genético** para proponer a qué hora abrir y cerrar la válvula de cada parcela y con qué potencia operar la bomba principal en las próximas 24 horas. Busca reducir el estrés hídrico de los cultivos, las pérdidas por evaporación y la inestabilidad de la presión.

## Qué hace

- Edita, valida y guarda los datos de la finca y del día (archivos JSON).
- Propone hasta tres planes de riego distintos.
- Muestra horarios, línea de tiempo, evolución de la búsqueda y litros usados.
- Exporta los resultados junto con los datos y la configuración empleados.

## Requisitos

- Windows (donde se ha probado).
- Python 3.14.4.
- NumPy, PySide6, Matplotlib y pytest, con las versiones de [requirements.txt](requirements.txt).

## Instalación y uso

Desde PowerShell, en la carpeta del proyecto. La primera vez:

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Para abrir la aplicación:

```powershell
.\.venv\Scripts\python.exe main.py
```

La guía paso a paso está en el [manual de uso](docs/manual_de_uso.md).

## Pruebas y experimentos

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Los experimentos reemplazan los archivos de `resultados/` y tardan unos 20 minutos cada uno en el equipo de desarrollo:

```powershell
.\.venv\Scripts\python.exe -m src.experimentos variaciones
```

```powershell
.\.venv\Scripts\python.exe -m src.experimentos confirmacion --candidatos poblacion_200_100_gen mutacion_1_9 combinada
```

## Resultados principales

Aptitud media con 20 semillas (**menor es mejor**), finca de prueba:

| Método | Día normal | Día seco |
|---|---|---|
| Algoritmo genético (configuración actual) | 0.0112 | 0.0444 |
| Búsqueda aleatoria | 0.0228 | 0.1044 |
| Horario manual | 0.0171 | 0.1170 |
| No regar | 0.0271 | 0.1483 |

El horario manual se pensó para el día normal. El detalle está en el [plan de desarrollo y métricas](<docs/Plan de Desarrollo y Métricas.md>).

## Limitaciones

- No minimiza el volumen de agua: puede regar más de lo necesario.
- No garantiza el óptimo.
- Un riego por parcela al día, una sola bomba y una red simplificada.
- Probado con datos ficticios de 6 parcelas; no está validado en campo.

## Estructura del proyecto

```
agro-riego/
├── src/
│   ├── datos.py          # carga, validación y guardado
│   ├── simulador.py      # presión, evaporación, humedad y aptitud
│   ├── genetico.py       # algoritmo genético y Top 3
│   ├── experimentos.py   # comparaciones y variaciones
│   ├── ui.py             # interfaz (PySide6)
│   ├── graficas.py       # gráficas (Matplotlib)
│   └── estilo.py         # apariencia
├── escenarios/           # finca y día de prueba (JSON)
├── resultados/           # CSV de los experimentos
├── tests/                # pruebas con pytest
├── docs/                 # modelo, plan y manual
└── main.py               # punto de entrada
```

## Documentación

- [Manual de uso](docs/manual_de_uso.md)
- [Especificación y modelo](docs/Agroriego.md) (los recuadros 🆕 recogen los cambios sobre el [PDF original](docs/Agroriego.pdf))
- [Plan de desarrollo y métricas](<docs/Plan de Desarrollo y Métricas.md>)

## Estado

Funcionan los datos, el simulador, el algoritmo, los experimentos y la interfaz. Falta el reporte.
