# Manual de instalacion y ejecucion de NexaGrid IoT

Este documento permite instalar, compilar, ejecutar y validar NexaGrid IoT desde una copia limpia del repositorio.

## 1. Requisitos

Instalar previamente:

- Docker Desktop.
- Compilador C++ compatible con C++17.
- MPI: Microsoft MPI en Windows u OpenMPI/MPICH en Linux.
- Libreria Mosquitto para desarrollo: `libmosquitto`.
- Python 3.10 o superior.
- Docker Compose.

En Windows, verificar que existan estos comandos:

```powershell
docker --version
mpiexec
python --version
```

## 2. Levantar el broker MQTT

Desde la carpeta del proyecto:

```powershell
docker compose up -d
```

Verificar:

```powershell
docker ps
```

El broker escucha en:

- MQTT TCP: `localhost:1883`
- MQTT WebSocket: `localhost:9001`

## 3. Instalar dependencias de la interfaz

```powershell
python -m pip install -r requirements.txt
```

## 4. Compilar el simulador

En Linux o entornos con `make`:

```bash
make
```

En Windows con MSYS2/MinGW, usar el script incluido:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\build_windows_msys2.ps1
```

Si no existe `make`, compilar manualmente con el compilador MPI disponible. Ejemplo generico:

```powershell
mpicxx -O3 -std=c++17 -fopenmp src\simulator.cpp -o build\iot_mpi_simulator.exe -lmosquitto
```

## 5. Ejecutar la interfaz grafica

```powershell
python gui\dashboard.py
```

La interfaz muestra:

- Nube de puntos de sensores.
- Sensores activos en verde.
- Sensores inactivos en gris.
- Mensajes por segundo.
- Latencia promedio.
- Uso de CPU.
- Uso de memoria.
- Sensores conectados.
- Sensores desconectados.

## 6. Ejecutar una simulacion

Ejemplo con 10 000 sensores, 4 procesos MPI y 4 hilos por proceso:

```powershell
mpiexec -n 4 .\build\iot_mpi_simulator.exe --sensors 10000 --threads 4 --interval 5 --duration 60 --broker 127.0.0.1
```

Parametros principales:

- `--sensors`: cantidad total de sensores virtuales.
- `--threads`: hilos OpenMP por proceso MPI.
- `--interval`: frecuencia de envio en segundos.
- `--duration`: duracion total de la prueba.
- `--broker`: IP o host del broker MQTT.
- `--port`: puerto MQTT, por defecto `1883`.
- `--topic-prefix`: prefijo de topicos MQTT.
- `--qos`: QoS MQTT, por defecto `0`.

## 7. Ejecutar la validación experimental

```powershell
python scripts\run_experiment_metrics.py --duration 60
```

El script recorre por defecto:

- Procesos MPI: 1, 2, 4, 8.
- Hilos: 1, 2, 4, 8, 16, 32.
- Sensores: 10 000, 50 000, 100 000.
- Intervalos: 5, 10, 15 segundos.

Los resultados se guardan en:

```text
docs/03_ANEXOS_RESULTADOS/experiments.csv
```

Prueba rapida para validar antes de ejecutar la matriz completa:

```powershell
python scripts\run_experiment_metrics.py --processes 1 --threads 1,4 --sensors 10000 --intervals 5 --duration 15
```

Importante: la matriz completa puede tardar varias horas porque combina sensores, intervalos, procesos e hilos.

La escala de `1 000 000` de sensores está disponible como prueba ampliada y no forma parte de las 216 corridas de referencia. Puede ejecutarse de forma explícita con:

```powershell
python scripts\run_experiment_metrics.py --processes 1 --threads 8 --sensors 1000000 --intervals 15 --duration 60
```

En Windows con Docker Desktop, las columnas de CPU/memoria del broker se toman con `docker stats`. Si el usuario actual no tiene permiso para consultar Docker, ejecutar el comando desde una terminal con permisos suficientes; de lo contrario esas columnas pueden quedar en 0 aunque la prueba MQTT sea valida.

## 8. Generar graficas

```powershell
python scripts\generate_report.py
```

Salida:

- `docs/03_ANEXOS_RESULTADOS/throughput_by_sensors.svg`
- `docs/03_ANEXOS_RESULTADOS/throughput_by_parallelism.svg`
- `docs/03_ANEXOS_RESULTADOS/latency_by_sensors.svg`
- `docs/03_ANEXOS_RESULTADOS/loss_by_sensors.svg`
- `docs/03_ANEXOS_RESULTADOS/speedup_efficiency.csv`

## 9. Apagar el broker

```powershell
docker compose down
```

## 10. Verificación de la instalación

Para verificar la operación:

1. Confirmar que `docker ps` muestre el broker.
2. Abrir el dashboard y comprobar la conexion MQTT.
3. Ejecutar una prueba con 10 000 sensores.
4. Verificar puntos verdes y grises en la nube de sensores.
5. Confirmar total, conectados, activos, desconectados, mensajes/s, latencia, CPU y memoria.
6. Abrir `docs/03_ANEXOS_RESULTADOS/experiments.csv` y las gráficas del mismo directorio.
7. Utilizar `docs/02_PRESENTACION/PRESENTACION_NEXAGRID_IOT.pptx` como presentación del producto.
8. Consultar `docs/01_INFORME_ACADEMICO/INFORME_ACADEMICO_NEXAGRID_IOT_UNMSM.pdf` como documento académico principal.
