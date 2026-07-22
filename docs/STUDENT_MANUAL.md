# Manual explicado para el estudiante

## 1. Que problema resuelve este proyecto

El proyecto simula una ciudad inteligente con muchos sensores IoT. Cada sensor mide temperatura y humedad. Esos datos se envian por MQTT a un broker. Luego una interfaz grafica recibe los datos y muestra que sensores estan activos.

La parte importante del curso es que no se hace de forma secuencial. Se usa programacion paralela:

- MPI divide el trabajo entre procesos.
- OpenMP divide el trabajo dentro de cada proceso usando hilos.
- MQTT comunica el simulador con la interfaz.

## 2. Que es un sensor virtual

Un sensor virtual no es un dispositivo fisico. Es un registro generado por software con:

- ID.
- Posicion `x,y`.
- Temperatura.
- Humedad.
- Tiempo de envio.

Ejemplo:

```json
{
  "sensor_id": "sensor_000123",
  "x": 245,
  "y": 180,
  "temperature": 24.7,
  "humidity": 61.3,
  "timestamp": 1717450000
}
```

## 3. Por que se usa MPI

MPI permite ejecutar varios procesos. Cada proceso recibe una parte de los sensores.

Si hay 100 000 sensores y 4 procesos:

```text
Proceso 0 -> 25 000 sensores
Proceso 1 -> 25 000 sensores
Proceso 2 -> 25 000 sensores
Proceso 3 -> 25 000 sensores
```

Asi el trabajo se reparte y puede ejecutarse mas rapido.

## 4. Por que se usa OpenMP

Dentro de cada proceso MPI tambien se usan hilos. Eso permite que cada proceso aproveche varios nucleos del procesador.

Ejemplo:

```text
Proceso MPI 0
  Hilo 0 -> sensores 0 a 6249
  Hilo 1 -> sensores 6250 a 12499
  Hilo 2 -> sensores 12500 a 18749
  Hilo 3 -> sensores 18750 a 24999
```

## 5. Por que no hay un hilo por sensor

Porque seria inviable. Para 100 000 sensores, crear 100 000 hilos podria bloquear el sistema operativo.

La solucion correcta es:

- Un proceso maneja muchos sensores.
- Un hilo maneja muchos sensores.
- Cada sensor existe como dato virtual.

## 6. Que hace MQTT

MQTT es un protocolo de mensajeria. Tiene tres partes:

- Publicador: el simulador C++.
- Broker: Mosquitto.
- Suscriptor: la interfaz Python.

El simulador publica mensajes en:

```text
smartcity/sensors/zone_0
```

La interfaz escucha:

```text
smartcity/sensors/#
```

El simbolo `#` significa todos los subtopicos.

## 7. Que hace el broker Mosquitto

Mosquitto recibe mensajes MQTT y los reenvia a los clientes suscritos.

En este proyecto se levanta con Docker:

```powershell
docker compose up -d
```

## 8. Que hace la interfaz grafica

La interfaz recibe los mensajes MQTT y dibuja sensores como puntos:

- Gris: sensor inactivo.
- Verde: sensor que acaba de enviar datos.

Tambien calcula:

- Mensajes por segundo.
- Latencia promedio.
- Sensores activos.
- Uso de CPU.
- Uso de memoria.

## 9. Como se ejecuta todo en orden

Paso 1: iniciar broker.

```powershell
docker compose up -d
```

Paso 2: instalar librerias Python.

```powershell
python -m pip install -r requirements.txt
```

Paso 3: compilar.

```powershell
make
```

Paso 4: abrir interfaz.

```powershell
python gui\dashboard.py
```

Paso 5: ejecutar simulador.

```powershell
mpiexec -n 4 .\build\iot_mpi_simulator.exe --sensors 10000 --threads 4 --interval 5 --duration 60
```

## 10. Como explicar el comando principal

```powershell
mpiexec -n 4 .\build\iot_mpi_simulator.exe --sensors 10000 --threads 4 --interval 5 --duration 60
```

Significa:

- `mpiexec -n 4`: ejecutar 4 procesos MPI.
- `iot_mpi_simulator.exe`: programa simulador.
- `--sensors 10000`: simular 10 000 sensores.
- `--threads 4`: usar 4 hilos por proceso.
- `--interval 5`: cada sensor envia cada 5 segundos.
- `--duration 60`: la prueba dura 60 segundos.

Total de unidades paralelas:

```text
4 procesos x 4 hilos = 16 unidades de trabajo
```

## 11. Como defender el proyecto

Frase recomendada:

> El sistema usa MPI para distribuir zonas de la ciudad entre procesos y OpenMP para paralelizar la generacion de sensores dentro de cada proceso. Los sensores publican datos por MQTT hacia Mosquitto y una interfaz Python se suscribe en tiempo real para calcular metricas y visualizar actividad.

## 12. Que decir sobre escalabilidad

La escalabilidad se evalua aumentando:

- Cantidad de sensores.
- Cantidad de procesos MPI.
- Cantidad de hilos OpenMP.

Si el throughput aumenta al agregar procesos o hilos, el sistema escala. Si deja de aumentar, aparecio un cuello de botella.

Posibles cuellos de botella:

- CPU saturada.
- Broker MQTT saturado.
- Demasiados mensajes por segundo.
- Interfaz grafica dibujando demasiados puntos.
- Memoria insuficiente.

## 13. Que son throughput, latencia y speedup

Throughput:

```text
cuantos mensajes se procesan por segundo
```

Latencia:

```text
cuanto tarda un mensaje desde que se publica hasta que llega a la interfaz
```

Speedup:

```text
cuanto mas rapido es el sistema paralelo frente al caso base
```

## 14. Que archivos entregar

Entregar:

- Carpeta completa del proyecto.
- `docs/INSTALLATION_MANUAL.md`.
- `docs/TECHNICAL_REPORT.md`.
- `results/experiments.csv`.
- Graficas de `results/*.svg`.
- Video demostrativo grabado.
- Presentacion basada en `docs/PRESENTATION_OUTLINE.md`.

## 15. Preguntas probables del docente

Pregunta: Por que no se creo un cliente MQTT por cada sensor?

Respuesta: Porque 100 000 conexiones reales pueden saturar el sistema. Para una simulacion masiva, se modela cada sensor como entidad virtual y se agrupan publicaciones por hilo.

Pregunta: Donde se aplica MPI?

Respuesta: En la division del total de sensores entre procesos. Cada rank MPI administra una zona o rango de sensores.

Pregunta: Donde se aplica OpenMP?

Respuesta: Dentro de cada proceso MPI, dividiendo los sensores locales entre hilos.

Pregunta: Como se calcula la latencia?

Respuesta: El simulador envia `published_ms` y la interfaz resta ese valor del tiempo de recepcion.

Pregunta: Como se calcula el throughput?

Respuesta: Mensajes procesados divididos entre segundos de ejecucion.

