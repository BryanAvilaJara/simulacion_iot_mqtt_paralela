# Informe tecnico del core de NexaGrid IoT

Este documento describe la arquitectura, el modelo paralelo, la comunicación MQTT, la visualización y la evaluación experimental del núcleo de NexaGrid IoT.

## 1. Resumen

Se implemento una plataforma paralela para simular sensores IoT ambientales en una ciudad inteligente. El sistema genera mediciones de temperatura y humedad, las publica mediante MQTT y las visualiza en una interfaz grafica en tiempo real.

La solucion combina:

- MPI para distribuir la carga entre procesos.
- OpenMP para concurrencia dentro de cada proceso.
- MQTT como mecanismo de comunicacion.
- Python con PySide6 y PyQtGraph para visualizacion.
- Mosquitto como broker MQTT.

## 2. Arquitectura

Flujo general:

```text
Procesos MPI -> Hilos OpenMP -> Sensores virtuales -> MQTT -> Broker Mosquitto -> Dashboard Python
```

Cada proceso MPI recibe una parte del total de sensores. Dentro de cada proceso, OpenMP divide los sensores entre varios hilos. Cada hilo mantiene un cliente MQTT y publica mensajes de varios sensores virtuales.

Esta decision evita crear un hilo o una conexion real por cada sensor. El sensor sigue existiendo como entidad virtual identificada por `sensor_id`, pero la comunicacion fisica se agrupa por hilo para soportar cargas masivas.

## 3. Modelo de datos

Cada mensaje MQTT tiene formato JSON:

```json
{
  "sensor_id": "sensor_000123",
  "x": 245,
  "y": 180,
  "temperature": 24.70,
  "humidity": 61.30,
  "timestamp": 1717450000,
  "published_ms": 1717450000123,
  "rank": 0,
  "thread": 2,
  "zone": 0
}
```

Campos principales:

- `sensor_id`: identificador unico del sensor.
- `x`, `y`: posicion dentro de la ciudad.
- `temperature`: temperatura simulada.
- `humidity`: humedad simulada.
- `timestamp`: tiempo Unix en segundos.
- `published_ms`: tiempo Unix en milisegundos para calcular latencia.
- `rank`: proceso MPI que genero el mensaje.
- `thread`: hilo OpenMP que genero el mensaje.
- `zone`: zona de la ciudad asignada al proceso.

## 4. Distribucion MPI

Si existen `N` sensores y `P` procesos MPI, cada proceso recibe aproximadamente:

```text
sensores_por_proceso = N / P
```

Si la division no es exacta, los primeros procesos reciben un sensor adicional hasta cubrir el residuo.

Ejemplo con 10 000 sensores y 4 procesos:

```text
Rank 0: sensores 0 - 2499
Rank 1: sensores 2500 - 4999
Rank 2: sensores 5000 - 7499
Rank 3: sensores 7500 - 9999
```

## 5. Concurrencia OpenMP

Cada proceso MPI usa `T` hilos. Los sensores locales se dividen entre esos hilos.

Ejemplo:

```text
Proceso MPI 0
  Hilo 0 -> subconjunto de sensores
  Hilo 1 -> subconjunto de sensores
  Hilo 2 -> subconjunto de sensores
  Hilo 3 -> subconjunto de sensores
```

No se crea un hilo por sensor porque eso no escala para 100 000 o 1 000 000 de sensores.

## 6. Comunicacion MQTT

El broker usado es Mosquitto. Los mensajes se publican en topicos por zona:

```text
smartcity/sensors/zone_0
smartcity/sensors/zone_1
smartcity/sensors/zone_2
```

La interfaz se suscribe a:

```text
smartcity/sensors/#
```

Con esto recibe todos los mensajes sin conocer previamente la cantidad de zonas.

## 7. Interfaz grafica

La interfaz grafica muestra la ciudad como una nube de puntos:

- Gris: sensor conocido pero inactivo.
- Verde: sensor que transmitio recientemente.

Tambien muestra:

- Total de sensores conocidos.
- Sensores activos.
- Mensajes por segundo.
- Latencia promedio.
- Uso de CPU.
- Uso de memoria.
- Mensajes totales.
- Estado de conexion MQTT.
- Sensores conectados y desconectados, derivados de los sensores conocidos y su ventana de actividad.

## 8. Metricas

Throughput:

```text
throughput = mensajes_procesados / tiempo_total
```

Latencia:

```text
latencia = tiempo_recepcion_dashboard - published_ms
```

Perdida de mensajes:

```text
perdida = (mensajes_enviados - mensajes_recibidos) / mensajes_enviados * 100
```

Speedup:

```text
speedup = throughput_paralelo / throughput_base
```

Eficiencia:

```text
eficiencia = speedup / unidades_paralelas
```

Clientes MQTT activos estimados:

```text
clientes_mqtt = procesos_mpi * hilos_por_proceso
```

En esta implementación cada hilo OpenMP crea un cliente MQTT. No se crea una conexión real por cada sensor porque esa estrategia no escala a poblaciones masivas. La agrupación por hilo permite administrar decenas o cientos de miles de sensores virtuales preservando su identidad lógica.

La frecuencia de transmisión se configura con `--interval`. La matriz de referencia utiliza 5, 10 y 15 segundos.

Recursos del broker y del simulador:

```text
CPU promedio/maximo = muestras de uso tomadas durante la corrida
Memoria maxima = mayor RSS observado durante la corrida
```

Estas muestras se registran con `scripts/run_experiment_metrics.py`.

## 9. Validación experimental

Configuraciones:

- Procesos MPI: 1, 2, 4, 8.
- Hilos: 1, 2, 4, 8, 16, 32.
- Sensores: 10 000, 50 000, 100 000.
- Escala ampliada disponible: 1 000 000 sensores.
- Intervalos: 5, 10 y 15 segundos.

Los resultados se registran en `docs/03_ANEXOS_RESULTADOS/experiments.csv`.

El archivo de resultados incluye:

- Mensajes enviados por el simulador.
- Mensajes recibidos por el contador MQTT.
- Perdida absoluta y porcentual.
- Throughput del simulador y del receptor.
- Latencia promedio y maxima.
- CPU y memoria del simulador.
- CPU y memoria del broker Mosquitto.
- Clientes MQTT estimados.

El dashboard muestra adicionalmente su propio consumo de memoria en tiempo real mediante `psutil`.

Para generar las graficas y el resumen de speedup/eficiencia:

```powershell
python scripts\generate_report.py
```

Salidas principales:

- `docs/03_ANEXOS_RESULTADOS/throughput_by_sensors.svg`
- `docs/03_ANEXOS_RESULTADOS/throughput_by_parallelism.svg`
- `docs/03_ANEXOS_RESULTADOS/latency_by_sensors.svg`
- `docs/03_ANEXOS_RESULTADOS/loss_by_sensors.svg`
- `docs/03_ANEXOS_RESULTADOS/speedup_efficiency.csv`

## 10. Resultados incluidos

La evidencia entregada contiene 216 corridas correspondientes a:

```text
3 escalas de sensores x 3 intervalos x 4 procesos x 6 cantidades de hilos
```

Se cubren 10 000, 50 000 y 100 000 sensores. La prueba de 1 000 000 queda disponible como evaluación ampliada fuera de la matriz de referencia.

## 11. Análisis de comportamiento

Al aumentar procesos e hilos, el throughput debe crecer hasta alcanzar el limite del equipo, del broker o de la red. Despues de cierto punto, agregar hilos puede dejar de mejorar el rendimiento por contencion en CPU, memoria, sockets MQTT o broker.

Para cargas grandes, la configuracion mas eficiente no siempre es la que usa mas hilos. Se debe comparar throughput, latencia y uso de recursos.

## 12. Limitaciones

- La simulacion usa clientes MQTT por hilo, no por sensor fisico real.
- El dashboard puede convertirse en cuello de botella si intenta dibujar cientos de miles de puntos en cada refresco.
- Mosquitto local tiene limites practicos de CPU, memoria y sockets.
- Para 1 000 000 de sensores se recomienda ejecutar en una maquina con varios nucleos y suficiente memoria.

## 13. Capacidades verificadas

- Arquitectura distribuida: implementada con MPI.
- Concurrencia interna: implementada con OpenMP.
- Sensores ambientales: temperatura y humedad en mensajes JSON.
- Comunicacion: publicacion y suscripcion MQTT mediante Mosquitto.
- Visualizacion: nube de puntos y metricas con PySide6/PyQtGraph.
- Evaluacion de cargas: matriz de procesos, hilos, sensores e intervalos.
- Rendimiento: throughput, latencia, perdida, CPU, memoria, speedup y eficiencia.

## 14. Conclusiones

NexaGrid IoT integra MPI, OpenMP, MQTT y visualización en tiempo real dentro de una solución operativa. El diseño permite escalar progresivamente desde 10 000 hasta 100 000 sensores y mantiene disponible una evaluación ampliada de 1 000 000 de sensores.
