# Proyecto Final - Simulacion Paralela Masiva de Sensores IoT MQTT

Solucion completa para simular una ciudad inteligente con sensores IoT de temperatura y humedad.

## Componentes

- `src/simulator.cpp`: simulador C++ con MPI + OpenMP + MQTT.
- `gui/dashboard.py`: interfaz grafica Python en tiempo real.
- `config/mosquitto.conf`: configuracion del broker MQTT Mosquitto.
- `docker-compose.yml`: broker MQTT en Docker.
- `scripts/run_experiment.ps1`: ejecucion automatizada de experimentos.
- `scripts/run_experiment_metrics.py`: ejecucion de experimentos con perdida, latencia y recursos.
- `scripts/build_windows_msys2.ps1`: compilacion Windows/MSYS2.
- `scripts/run_final_simulation.ps1`: ejecucion final parametrizada.
- `scripts/generate_report.py`: genera graficas SVG desde resultados CSV.
- `docs/INSTALLATION_MANUAL.md`: manual de instalacion y ejecucion.
- `docs/TECHNICAL_REPORT.md`: informe tecnico del core.
- `docs/STUDENT_MANUAL.md`: manual explicado paso a paso.
- `docs/PRESENTATION_OUTLINE.md`: guion para presentacion final.
- `docs/VIDEO_SCRIPT.md`: guion para video demostrativo.
- `docs/FINAL_PROJECT_COMPLIANCE.md`: mapeo contra el enunciado oficial.

## Ejecucion rapida

1. Levantar broker MQTT:

```powershell
docker compose up -d
```

2. Compilar simulador:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\build_windows_msys2.ps1
```

3. Instalar dependencias Python:

```powershell
python -m pip install -r requirements.txt
```

4. Abrir interfaz:

```powershell
python gui\dashboard.py
```

5. Ejecutar una prueba:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\run_final_simulation.ps1 -Processes 1 -Threads 8 -Sensors 10000 -Interval 2 -Duration 60
```

Para varios procesos MPI, iniciar `MsMpiLaunchSvc` como administrador y ejecutar:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\run_final_simulation.ps1 -Processes 4 -Threads 4 -Sensors 10000 -Interval 2 -Duration 60
```

## Entregables cubiertos

- Codigo fuente completo.
- Manual de instalacion y ejecucion.
- Informe tecnico del core.
- Resultados experimentales reales generables con `scripts/run_experiment_metrics.py`.
- Generador de graficas de rendimiento.
- Guion para video demostrativo.
- Esquema de presentacion final.
- Mapeo de cumplimiento del enunciado oficial.

## Experimentos con metricas completas

Prueba rapida:

```powershell
python scripts\run_experiment_metrics.py --processes 1 --threads 1,4 --sensors 10000 --intervals 5 --duration 15
```

Matriz completa solicitada por la guia:

```powershell
python scripts\run_experiment_metrics.py --duration 60
```

Regenerar graficas:

```powershell
python scripts\generate_report.py
```

## Nota para GitHub

Los binarios de `build/`, caches de Python, temporales y logs estan ignorados por Git. Si clonas el repositorio en otra maquina, compila de nuevo con:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\build_windows_msys2.ps1
```
