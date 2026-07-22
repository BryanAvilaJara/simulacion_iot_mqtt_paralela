# Manual de instalacion y ejecucion

## 1. Requisitos

Instalar previamente:

- Docker Desktop.
- Compilador C++ compatible con C++17.
- MPI: Microsoft MPI en Windows u OpenMPI/MPICH en Linux.
- Libreria Mosquitto para desarrollo: `libmosquitto`.
- Python 3.10 o superior.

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

En Windows, si se usa MSYS2/MinGW con MPI:

```powershell
make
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

## 7. Ejecutar experimentos requeridos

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
results/experiments.csv
```

Prueba rapida para validar antes de ejecutar la matriz completa:

```powershell
python scripts\run_experiment_metrics.py --processes 1 --threads 1,4 --sensors 10000 --intervals 5 --duration 15
```

Importante: la matriz completa puede tardar varias horas porque combina sensores, intervalos, procesos e hilos.

En Windows con Docker Desktop, las columnas de CPU/memoria del broker se toman con `docker stats`. Si el usuario actual no tiene permiso para consultar Docker, ejecutar el comando desde una terminal con permisos suficientes; de lo contrario esas columnas pueden quedar en 0 aunque la prueba MQTT sea valida.

## 8. Generar graficas

```powershell
python scripts\generate_report.py
```

Salida:

- `results/throughput_by_sensors.svg`
- `results/throughput_by_parallelism.svg`
- `results/latency_by_sensors.svg`
- `results/loss_by_sensors.svg`
- `results/speedup_efficiency.csv`

## 9. Apagar el broker

```powershell
docker compose down
```
