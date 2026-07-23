# Guia final para dejar la entrega al 100%

## Estado actual

El proyecto ya contiene:

- Simulador real en C++: `src/simulator.cpp`.
- MPI real: `MPI_Init`, `MPI_Comm_rank`, `MPI_Comm_size`, `MPI_Reduce`.
- OpenMP real: `#pragma omp parallel`.
- MQTT real con `libmosquitto`.
- Broker Mosquitto con Docker.
- Dashboard Python con PySide6/PyQtGraph.
- Fondo visual urbano estilizado para representar la ciudad inteligente.
- Resultados reales en `results/experiments.csv`.
- Graficas generadas desde resultados reales.

## Evidencia experimental actual

El archivo `results/experiments.csv` contiene 216 corridas reales con estado `ok`.

Cubre todos los valores pedidos por la guia:

- Sensores: `10000`, `50000`, `100000`.
- Procesos MPI: `1`, `2`, `4`, `8`.
- Hilos OpenMP: `1`, `2`, `4`, `8`, `16`, `32`.
- Intervalos: `5`, `10`, `15`.
- Metricas: enviados, recibidos, perdida, throughput, latencia, CPU, memoria y clientes MQTT estimados.

## Para completar absolutamente toda la matriz

La matriz total tiene:

```text
3 cantidades de sensores x 3 intervalos x 4 procesos x 6 hilos = 216 corridas
```

Actualmente hay 216 corridas reales. No faltan combinaciones obligatorias.

Para verificar o regenerar solo faltantes si el CSV se modifica:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
powershell.exe -ExecutionPolicy Bypass -File .\scripts\run_missing_100_percent.ps1 -Duration 60
```

Ese comando:

1. Levanta Mosquitto con Docker.
2. Lee `results/experiments.csv`.
3. Omite las corridas que ya existen.
4. Ejecuta solo las combinaciones faltantes, si existieran.
5. Regenera las graficas.

## Demostracion funcional

Broker:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
docker compose up -d
```

Dashboard:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
python gui\dashboard.py
```

Simulador real C++ con MPI/OpenMP/MQTT:

```powershell
cd D:\xampp\htdocs\PARALELA_FINAL
powershell.exe -ExecutionPolicy Bypass -File .\scripts\run_final_simulation.ps1 -Processes 4 -Threads 4 -Sensors 10000 -Interval 2 -Duration 60
```

## Frase para defender

El proyecto cumple la guia porque implementa un simulador C++ con MPI para distribuir sensores entre procesos, OpenMP para dividir el trabajo dentro de cada proceso, MQTT para publicar mediciones hacia Mosquitto y una interfaz Python que consume los datos en tiempo real sobre un mapa urbano estilizado. Ademas, registra resultados experimentales reales con throughput, latencia, perdida de mensajes, CPU, memoria y escalabilidad.
