# Estado final de entrega

## Completado

- Codigo C++ con MPI, OpenMP y MQTT.
- Broker Mosquitto configurado con Docker Compose.
- Dashboard Python con PySide6 y PyQtGraph.
- Manual de instalacion y ejecucion.
- Informe tecnico del core.
- Script de experimentos con metricas reales: `scripts/run_experiment_metrics.py`.
- Resultados reales en `results/experiments.csv`.
- Graficas regeneradas:
  - `results/throughput_by_sensors.svg`
  - `results/throughput_by_parallelism.svg`
  - `results/latency_by_sensors.svg`
  - `results/loss_by_sensors.svg`
- Resumen de speedup y eficiencia: `results/speedup_efficiency.csv`.
- Presentacion final: `output/presentation/presentacion_final_iot_mqtt.pptx`.
- Guion de video demostrativo: `docs/VIDEO_SCRIPT.md`.

## Evidencia experimental generada

Las pruebas reales registradas en `results/experiments.csv` contienen 216 corridas con estado `ok`, es decir, la matriz completa:

- 10 000 sensores.
- 50 000 sensores.
- 100 000 sensores.
- Intervalos de 5, 10 y 15 segundos.
- Procesos MPI: 1, 2, 4 y 8.
- Hilos OpenMP: 1, 2, 4, 8, 16 y 32.
- Perdida de mensajes medida: 0.00% en las corridas registradas.
- Broker Mosquitto medido con `docker stats` en al menos una corrida.

## Pendiente manual obligatorio

- Grabar el video demostrativo mostrando broker, dashboard, simulador y resultados.

## Corridas adicionales

No faltan corridas obligatorias. La matriz completa ya esta registrada.

Si se desea regenerar todo desde cero o repetir pruebas en otra maquina:

```powershell
python scripts\run_experiment_metrics.py --duration 60
```

Si se agregan corridas parciales nuevas y solo se quieren completar faltantes:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\run_missing_100_percent.ps1 -Duration 60
```
