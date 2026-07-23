# Checklist de entrega y evidencias

## 1. Codigo fuente completo

Incluido:

- `src/simulator.cpp`: simulador C++ con MPI, OpenMP y MQTT.
- `gui/dashboard.py`: interfaz grafica Python.
- `config/mosquitto.conf`: broker MQTT.
- `docker-compose.yml`: Mosquitto en Docker.
- `scripts/run_experiment.ps1`: experimentos automaticos.
- `scripts/generate_report.py`: generador de graficas.

## 2. Manual de instalacion y ejecucion

Incluido:

- `docs/INSTALLATION_MANUAL.md`

## 3. Informe tecnico del core de la aplicacion

Incluido:

- `docs/TECHNICAL_REPORT.md`

## 4. Resultados experimentales

Incluido archivo de resultados reales:

- `results/experiments.csv`

Ya contiene mediciones reales. Para completar o regenerar mediciones se usa:

```powershell
python scripts\run_experiment_metrics.py --duration 60
```

Estado actual: matriz completa con 216 corridas `ok`.

Para completar solo combinaciones faltantes:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\run_missing_100_percent.ps1 -Duration 60
```

Columnas cubiertas:

- Mensajes enviados y recibidos.
- Throughput del simulador y del receptor.
- Latencia promedio y maxima.
- Perdida de mensajes en cantidad y porcentaje.
- CPU y memoria del simulador.
- CPU y memoria del broker MQTT.
- Clientes MQTT estimados.

Para ejecutar una prueba rapida de validacion antes de la demo:

```powershell
python scripts\run_experiment_metrics.py --processes 1 --threads 1,4 --sensors 10000 --intervals 5 --duration 15
```

## 5. Graficas de rendimiento

Incluido:

- `results/throughput_by_sensors.svg`
- `results/throughput_by_parallelism.svg`
- `results/latency_by_sensors.svg`
- `results/loss_by_sensors.svg`
- `results/speedup_efficiency.csv`

Se regeneran con:

```powershell
python scripts\generate_report.py
```

## 6. Video demostrativo

Incluido guion:

- `docs/VIDEO_SCRIPT.md`

El video debe grabarse manualmente mostrando broker, dashboard, simulador y metricas.

## 7. Presentacion ejecutiva

Incluido esquema:

- `docs/PRESENTATION_OUTLINE.md`

## 8. Manual personal explicado

Incluido:

- `docs/OPERATIONS_GUIDE.md`

Este archivo explica el proyecto desde cero y sirve para estudiar la defensa.
