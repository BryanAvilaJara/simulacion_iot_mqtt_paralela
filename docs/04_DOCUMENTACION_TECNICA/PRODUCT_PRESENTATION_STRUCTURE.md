# Presentación de NexaGrid IoT

Este esquema respalda la presentación incluida en `docs/02_PRESENTACION/PRESENTACION_NEXAGRID_IOT.pptx`.

## Diapositiva 1 - Titulo

NexaGrid IoT: plataforma paralela de simulacion y monitoreo masivo de sensores.

## Diapositiva 2 - Problema

Se necesita simular una red masiva de sensores ambientales que envian datos en tiempo real. El reto es escalar desde 10 000 hasta 100 000 sensores, con opcion de 1 000 000.

## Diapositiva 3 - Capacidades

- Distribuir sensores usando MPI.
- Paralelizar generacion con OpenMP.
- Publicar mediciones con MQTT.
- Visualizar actividad en tiempo real.
- Medir throughput, latencia, CPU, memoria y escalabilidad.

## Diapositiva 4 - Arquitectura

```text
C++ MPI/OpenMP -> MQTT -> Mosquitto -> Python Dashboard
```

## Diapositiva 5 - Modelo paralelo

- Cada rank MPI representa una zona.
- Cada hilo OpenMP administra un subconjunto de sensores.
- No se crea un hilo por sensor.

## Diapositiva 6 - Mensaje MQTT

Mostrar el JSON con `sensor_id`, `x`, `y`, `temperature`, `humidity`, `published_ms`, `rank`, `thread` y `zone`.

## Diapositiva 7 - Interfaz

Explicar:

- Punto gris: sensor inactivo.
- Punto verde: sensor activo.
- Metricas en tiempo real.
- Total de sensores, conectados, activos y desconectados.

## Diapositiva 8 - Validación

Variables:

- Procesos MPI: 1, 2, 4, 8.
- Hilos: 1, 2, 4, 8, 16, 32.
- Sensores: 10 000, 50 000, 100 000.
- Escala ampliada disponible: 1 000 000.
- Intervalos: 5, 10, 15 segundos.

## Diapositiva 9 - Resultados

Insertar:

- Tabla `docs/03_ANEXOS_RESULTADOS/experiments.csv`.
- Gráfica `docs/03_ANEXOS_RESULTADOS/throughput_by_sensors.svg`.
- Gráfica `docs/03_ANEXOS_RESULTADOS/throughput_by_parallelism.svg`.
- Gráfica `docs/03_ANEXOS_RESULTADOS/latency_by_sensors.svg`.
- Gráfica `docs/03_ANEXOS_RESULTADOS/loss_by_sensors.svg`.
- Tabla `docs/03_ANEXOS_RESULTADOS/speedup_efficiency.csv`.

## Diapositiva 10 - Analisis

Explicar:

- Como cambia el throughput al aumentar sensores, procesos e hilos.
- Si la latencia aumenta bajo mayor carga.
- Si existe perdida de mensajes.
- En que punto aparece saturacion.
- Que configuracion tuvo mejor eficiencia.

## Diapositiva 11 - Resultado consolidado

La solucion integra programacion paralela, sistemas distribuidos, MQTT y visualizacion en tiempo real.

## Diapositiva 12 - Operación

Mostrar:

1. Broker activo.
2. Dashboard abierto.
3. Simulador ejecutandose.
4. Puntos verdes apareciendo.
5. Metricas cambiando.
