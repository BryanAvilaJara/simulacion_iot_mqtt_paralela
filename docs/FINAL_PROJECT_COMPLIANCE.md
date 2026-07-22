# Cumplimiento del Proyecto Final

Este documento mapea el proyecto contra el enunciado oficial: "Simulacion Paralela Masiva de Sensores IoT MQTT para una Ciudad Inteligente".

## 1. Componentes obligatorios

| Requisito del PDF | Implementacion en el proyecto | Estado |
|---|---|---|
| Simulador en C/C++ | `src/simulator.cpp` | Cumple |
| MPI para distribucion entre procesos | `MPI_Init`, `MPI_Comm_rank`, `MPI_Comm_size`, `MPI_Reduce` en `src/simulator.cpp` | Cumple en codigo |
| OpenMP o Pthreads dentro de cada proceso | `#pragma omp parallel` en `src/simulator.cpp` | Cumple |
| MQTT como mecanismo de comunicacion | `libmosquitto` en C++ y Mosquitto en Docker | Cumple |
| Python + PyQt/PySide | `gui/dashboard.py` con PySide6 | Cumple |
| Visualizacion en tiempo real | Dashboard suscrito a `smartcity/sensors/#` | Cumple |
| Nube de puntos por sensor | PyQtGraph con sensores en coordenadas `x,y` sobre mapa urbano estilizado | Cumple |
| Verde cuando transmite, gris/inactivo despues | `ACTIVE_TTL_SECONDS` en dashboard | Cumple |
| Metricas de sensores y rendimiento | total, conectados, activos, desconectados, msgs/s, latencia, CPU, memoria, mensajes | Cumple |
| Experimentos con procesos, hilos y sensores | `results/experiments.csv` y `scripts/run_experiment_metrics.py` | Cumple con evidencia real |
| Graficas de rendimiento | `scripts/generate_report.py` | Cumple |
| Perdida de mensajes | `scripts/run_experiment_metrics.py` compara enviados vs recibidos | Cumple con evidencia real |
| CPU y memoria del broker/simulador | `scripts/run_experiment_metrics.py` usa `psutil` durante cada corrida | Cumple con evidencia real |
| Conexiones MQTT activas | Se reporta `mqtt_clients_estimated = procesos x hilos` | Cumple |

## 2. Comandos oficiales de ejecucion

Levantar broker MQTT:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
docker compose up -d
```

Abrir dashboard:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe gui\dashboard.py
```

Compilar en Windows con MSYS2:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
powershell.exe -ExecutionPolicy Bypass -File .\scripts\build_windows_msys2.ps1
```

Ejecutar demo funcional con C++ + MPI inicializado + OpenMP + MQTT:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
powershell.exe -ExecutionPolicy Bypass -File .\scripts\run_final_simulation.ps1 -Processes 1 -Threads 8 -Sensors 10000 -Interval 2 -Duration 60
```

Ejecutar con varios procesos MPI:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
powershell.exe -ExecutionPolicy Bypass -File .\scripts\run_final_simulation.ps1 -Processes 4 -Threads 4 -Sensors 10000 -Interval 2 -Duration 60
```

Nota: en Windows, `-Processes 2`, `-Processes 4` o `-Processes 8` requiere que el servicio `MsMpiLaunchSvc` este activo. Si no lo esta, abrir PowerShell como administrador y ejecutar:

```powershell
Start-Service MsMpiLaunchSvc
```

## 3. Experimentos exigidos por el PDF

El PDF pide variar:

- Procesos MPI: `1, 2, 4, 8`
- Hilos: `1, 2, 4, 8, 16, 32`
- Sensores: `10 000, 50 000, 100 000`
- Frecuencias: `5, 10, 15` segundos
- Bonus: `1 000 000`

Para ejecutar la matriz completa desde cero:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
python scripts\run_experiment_metrics.py --duration 60
```

Para completar solo combinaciones faltantes sin repetir resultados existentes:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
powershell.exe -ExecutionPolicy Bypass -File .\scripts\run_missing_100_percent.ps1 -Duration 60
```

Resultados:

```text
results/experiments.csv
```

Graficas:

```powershell
C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe scripts\generate_report.py
```

Salidas:

```text
results/throughput_by_sensors.svg
results/throughput_by_parallelism.svg
results/latency_by_sensors.svg
results/loss_by_sensors.svg
results/speedup_efficiency.csv
```

Nota operativa: la matriz completa `3 sensores x 3 intervalos x 4 procesos x 6 hilos` ejecuta 216 corridas. Actualmente `results/experiments.csv` ya contiene las 216 corridas reales `ok`, cubriendo todas las combinaciones obligatorias de sensores, intervalos, procesos e hilos.

## 4. Frase correcta para exposicion

El sistema implementa una arquitectura hibrida. MPI distribuye la carga de sensores entre procesos o zonas de la ciudad. Dentro de cada proceso, OpenMP divide los sensores entre varios hilos. Cada hilo publica mediciones de multiples sensores virtuales por MQTT hacia Mosquitto. El dashboard Python se suscribe a los topicos MQTT y muestra en tiempo real actividad, latencia, throughput, CPU, memoria y estado de sensores sobre un mapa urbano estilizado.

## 5. Estado de cumplimiento

El proyecto cumple el nucleo tecnico del enunciado: C++ con MPI/OpenMP, MQTT, dashboard Python, metricas y resultados reales. La matriz experimental obligatoria esta completa en `results/experiments.csv`.
