# Guion para video demostrativo

Este guion corresponde al entregable 6 de la guia oficial. El video final debe mostrar evidencia visible de la arquitectura, la ejecucion y las metricas; este archivo no sustituye la grabacion.

## 1. Presentacion inicial

Duracion sugerida: 20 segundos.

Texto:

> NexaGrid IoT implementa una plataforma paralela de simulacion y monitoreo masivo de sensores para entornos urbanos inteligentes. Integra MPI, OpenMP, MQTT, Mosquitto y una interfaz grafica en Python.

## 2. Mostrar estructura del proyecto

Duracion sugerida: 20 segundos.

Mostrar carpetas:

- `src`
- `gui`
- `config`
- `scripts`
- `docs`
- `results`

## 3. Levantar broker MQTT

Duracion sugerida: 20 segundos.

Comando:

```powershell
docker compose up -d
```

Explicar:

> Mosquitto funciona como broker MQTT. Recibe los mensajes del simulador y los entrega al dashboard.

## 4. Abrir dashboard

Duracion sugerida: 30 segundos.

Comando:

```powershell
python gui\dashboard.py
```

Explicar:

> La interfaz se suscribe a todos los topicos de sensores y muestra los puntos activos en verde.

> El fondo representa un mapa urbano estilizado usado como escenario de ciudad inteligente para ubicar sensores virtuales.

## 5. Ejecutar simulador

Duracion sugerida: 40 segundos.

Comando:

```powershell
mpiexec -n 4 .\build\iot_mpi_simulator.exe --sensors 10000 --threads 4 --interval 5 --duration 60
```

Explicar:

> Se ejecutan 4 procesos MPI. Cada proceso usa 4 hilos OpenMP. En total se trabajan 16 unidades paralelas.

## 6. Mostrar metricas

Duracion sugerida: 40 segundos.

Mostrar:

- Mensajes por segundo.
- Latencia promedio.
- Sensores activos.
- Uso de CPU.
- Uso de memoria.
- Sensores conectados.
- Sensores desconectados.

## 7. Mostrar resultados

Duracion sugerida: 30 segundos.

Abrir:

- `results/experiments.csv`
- `results/throughput_by_sensors.svg`
- `results/throughput_by_parallelism.svg`
- `results/latency_by_sensors.svg`
- `results/loss_by_sensors.svg`
- `results/speedup_efficiency.csv`

Explicar:

> La tabla incluye mensajes enviados, recibidos, perdida, latencia, throughput, CPU, memoria y clientes MQTT estimados.

## 8. Cierre

Duracion sugerida: 20 segundos.

Texto:

> La solucion cumple con la distribucion MPI, concurrencia OpenMP, comunicacion MQTT, visualizacion en tiempo real y analisis de escalabilidad solicitado en el proyecto.

## Checklist de grabacion

- Broker Mosquitto activo.
- Dashboard conectado.
- Comando con procesos MPI, hilos OpenMP, sensores, intervalo y duracion.
- Cambio de sensores de gris a verde.
- Total, conectados, activos y desconectados.
- Throughput, latencia, CPU y memoria.
- Archivo CSV y graficas de rendimiento.
- Cierre con conclusiones de escalabilidad.
