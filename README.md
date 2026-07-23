# NexaGrid IoT

NexaGrid IoT es el entregable final de una plataforma paralela para simular sensores de temperatura y humedad distribuidos en una ciudad inteligente. La solución genera mediciones con C++, distribuye la carga con MPI, paraleliza cada proceso con OpenMP, transmite los datos mediante MQTT y los visualiza en tiempo real con Python y PySide6.

Este README funciona como punto de entrada, guía de ejecución y mapa de cumplimiento del documento oficial **“Proyecto Final: Simulación Paralela Masiva de Sensores IoT MQTT para una Ciudad Inteligente”**.

## Cumplimiento de la guía

| Requisito de la guía | Implementación | Evidencia |
|---|---|---|
| Simulador en C/C++ | Generación de sensores virtuales de temperatura y humedad | `src/simulator.cpp` |
| Distribución con MPI | Reparto balanceado de sensores entre procesos o zonas | `MPI_Init`, `MPI_Comm_rank`, `MPI_Comm_size` y `MPI_Reduce` |
| Concurrencia con Pthreads u OpenMP | OpenMP distribuye los sensores locales entre hilos | `#pragma omp parallel` |
| Comunicación MQTT | Clientes virtuales publican mediciones hacia Mosquitto | `libmosquitto`, `config/mosquitto.conf` y `docker-compose.yml` |
| Interfaz Python + PyQt/PySide | Dashboard desarrollado con PySide6 y PyQtGraph | `gui/dashboard.py` |
| Nube de puntos | Cada sensor se representa según sus coordenadas `x,y` | Dashboard en tiempo real |
| Estado visual | Verde al transmitir; gris después del tiempo de actividad | `ACTIVE_TTL_SECONDS` en el dashboard |
| Información de sensores | Total, conectados, activos y desconectados | Panel de métricas del dashboard |
| Rendimiento | Throughput, latencia, pérdida, CPU, memoria y clientes MQTT | `results/experiments.csv` |
| Escalabilidad | 10 000, 50 000 y 100 000 sensores; 1 000 000 es bonus | Matriz experimental y generador de resultados |
| Configuraciones paralelas | 1, 2, 4 y 8 procesos; 1, 2, 4, 8, 16 y 32 hilos | `scripts/run_experiment_metrics.py` |
| Frecuencias requeridas | 5, 10 y 15 segundos | Parámetro `--intervals` |
| Gráficas | Throughput, paralelismo, latencia, pérdida, speedup y eficiencia | `results/` |

### Aclaración sobre los sensores MQTT virtuales

Cada sensor existe como una entidad virtual independiente con identificador, posición, temperatura, humedad y frecuencia de transmisión. Para permitir cargas de hasta 100 000 sensores sin crear 100 000 hilos o sockets reales, cada hilo OpenMP mantiene un cliente MQTT y publica los mensajes de múltiples sensores. La guía indica expresamente que cada hilo puede administrar múltiples sensores virtuales y que no se requiere un hilo por sensor.

## Arquitectura

```text
Sensores virtuales
        |
        v
Procesos MPI -> Hilos OpenMP -> Clientes MQTT
                                      |
                                      v
                              Broker Mosquitto
                                      |
                                      v
                        Dashboard Python/PySide6
```

Cada proceso MPI representa una zona o rango de sensores. Dentro del proceso, OpenMP divide la carga entre hilos. Los mensajes se publican en tópicos por zona y el dashboard se suscribe a `smartcity/sensors/#`.

Ejemplo de mensaje:

```json
{
  "sensor_id": "sensor_000123",
  "x": 245,
  "y": 180,
  "temperature": 24.7,
  "humidity": 61.3,
  "timestamp": 1717450000,
  "published_ms": 1717450000123,
  "rank": 0,
  "thread": 2,
  "zone": 0
}
```

## Estructura del entregable

```text
src/                         Código fuente C++ del simulador
gui/                         Dashboard Python
config/                      Configuración de Mosquitto
scripts/                     Compilación, experimentos y gráficas
results/                     Resultados y gráficas experimentales
docs/INSTALLATION_MANUAL.md  Manual de instalación y ejecución
docs/TECHNICAL_REPORT.md     Informe técnico del core
docs/VIDEO_SCRIPT.md         Guion del video demostrativo
docs/PRESENTATION_OUTLINE.md Contenido de la presentación final
output/pdf/                  Informe técnico en PDF
output/presentation/         Presentación final en PPTX
```

## Ejecución rápida

### 1. Iniciar Mosquitto

```powershell
docker compose up -d
```

### 2. Instalar dependencias Python

```powershell
python -m pip install -r requirements.txt
```

### 3. Compilar en Windows

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\build_windows_msys2.ps1
```

En Linux también puede utilizarse:

```bash
make
```

### 4. Abrir el dashboard

```powershell
python gui\dashboard.py
```

### 5. Ejecutar la simulación

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\run_final_simulation.ps1 -Processes 4 -Threads 4 -Sensors 10000 -Interval 5 -Duration 60
```

En Windows, las ejecuciones con varios procesos requieren que `MsMpiLaunchSvc` esté activo.

## Experimentos requeridos

La matriz obligatoria contiene:

- Procesos MPI: `1, 2, 4, 8`.
- Hilos OpenMP: `1, 2, 4, 8, 16, 32`.
- Sensores: `10 000, 50 000, 100 000`.
- Intervalos: `5, 10, 15` segundos.
- Escala bonus opcional: `1 000 000` de sensores.

La evidencia incluida contiene 216 configuraciones:

```text
3 escalas x 3 intervalos x 4 procesos x 6 cantidades de hilos = 216
```

Para ejecutar o completar la matriz:

```powershell
python scripts\run_experiment_metrics.py --duration 60
```

Para una validación rápida:

```powershell
python scripts\run_experiment_metrics.py --processes 1 --threads 1,4 --sensors 10000 --intervals 5 --duration 15
```

## Métricas y resultados

`results/experiments.csv` registra:

- Mensajes enviados y recibidos.
- Throughput del simulador y del receptor en mensajes por segundo.
- Latencia promedio y máxima en milisegundos.
- Mensajes perdidos y porcentaje de pérdida.
- CPU promedio y máxima del simulador.
- Memoria máxima del simulador.
- CPU promedio y máxima del broker.
- Memoria máxima del broker.
- Cantidad estimada de clientes MQTT activos.

Las gráficas se regeneran con:

```powershell
python scripts\generate_report.py
```

Salidas:

- `results/throughput_by_sensors.svg`
- `results/throughput_by_parallelism.svg`
- `results/latency_by_sensors.svg`
- `results/loss_by_sensors.svg`
- `results/speedup_efficiency.csv`

## Entregables finales exigidos

1. **Código fuente completo:** `src/`, `gui/`, `config/`, `scripts/`, `Makefile` y `docker-compose.yml`.
2. **Manual de instalación y ejecución:** `docs/INSTALLATION_MANUAL.md`.
3. **Informe técnico del core:** `docs/TECHNICAL_REPORT.md` y su versión PDF en `output/pdf/`.
4. **Resultados experimentales:** `results/experiments.csv`.
5. **Gráficas de rendimiento:** archivos SVG y CSV de `results/`.
6. **Video demostrativo:** debe grabarse siguiendo `docs/VIDEO_SCRIPT.md`.
7. **Presentación final:** `output/presentation/presentacion_final_iot_mqtt.pptx`, respaldada por `docs/PRESENTATION_OUTLINE.md`.

El video es el único entregable que requiere grabación manual. El repositorio contiene el guion completo y los comandos que deben mostrarse.

## Documentación

- [Manual de instalación y ejecución](docs/INSTALLATION_MANUAL.md)
- [Informe técnico del core](docs/TECHNICAL_REPORT.md)
- [Guion del video demostrativo](docs/VIDEO_SCRIPT.md)
- [Estructura de la presentación final](docs/PRESENTATION_OUTLINE.md)

Los binarios de `build/`, cachés, temporales y logs están excluidos de Git. Después de clonar el repositorio es necesario compilar nuevamente el simulador.
