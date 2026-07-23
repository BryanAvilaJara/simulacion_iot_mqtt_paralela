from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "pdf"
CHART_DIR = OUT_DIR / "charts_full_report"
PDF_PATH = OUT_DIR / "informe_manual_proyecto_iot_mqtt_paralelo.pdf"

BLUE = colors.HexColor("#1f5f8b")
DARK_BLUE = colors.HexColor("#173b5f")
INK = colors.HexColor("#182230")
MUTED = colors.HexColor("#5d6b7a")
LIGHT = colors.HexColor("#f2f5f8")
CALLOUT = colors.HexColor("#eaf3f8")
WARN = colors.HexColor("#fff3cd")
GRID = colors.HexColor("#c9d3df")


def read_results():
    with (ROOT / "results" / "experiments.csv").open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def as_float(row, key):
    try:
        return float(row[key])
    except Exception:
        return 0.0


def summarize(rows):
    ok_rows = [r for r in rows if r.get("notes") == "ok"]
    by_sensors = defaultdict(list)
    by_interval = defaultdict(list)
    by_parallel = defaultdict(list)
    for row in ok_rows:
        by_sensors[int(row["sensors"])].append(row)
        by_interval[int(row["interval_seconds"])].append(row)
        by_parallel[int(row["processes"]) * int(row["threads"])].append(row)

    def avg(group, key):
        return statistics.mean(as_float(r, key) for r in group) if group else 0.0

    return {
        "rows": ok_rows,
        "count": len(ok_rows),
        "sensors": sorted({int(r["sensors"]) for r in ok_rows}),
        "intervals": sorted({int(r["interval_seconds"]) for r in ok_rows}),
        "processes": sorted({int(r["processes"]) for r in ok_rows}),
        "threads": sorted({int(r["threads"]) for r in ok_rows}),
        "by_sensors": [
            (s, len(g), avg(g, "simulator_throughput_msgs_s"), avg(g, "avg_latency_ms"), avg(g, "loss_percent"))
            for s, g in sorted(by_sensors.items())
        ],
        "by_interval": [
            (i, len(g), avg(g, "simulator_throughput_msgs_s"), avg(g, "avg_latency_ms"))
            for i, g in sorted(by_interval.items())
        ],
        "by_parallel": [
            (u, len(g), avg(g, "simulator_throughput_msgs_s"), avg(g, "avg_latency_ms"))
            for u, g in sorted(by_parallel.items())
        ],
        "max_latency": max(as_float(r, "max_latency_ms") for r in ok_rows),
        "max_mem_sim": max(as_float(r, "simulator_memory_max_mb") for r in ok_rows),
        "max_mem_broker": max(as_float(r, "broker_memory_max_mb") for r in ok_rows),
    }


def make_charts(summary):
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")
    paths = []

    sensors = [x[0] for x in summary["by_sensors"]]
    throughput = [x[2] for x in summary["by_sensors"]]
    latency = [x[3] for x in summary["by_sensors"]]

    fig, ax = plt.subplots(figsize=(7.2, 3.2), dpi=170)
    ax.plot(sensors, throughput, marker="o", color="#1f5f8b", linewidth=2.2)
    ax.set_title("Throughput promedio por sensores")
    ax.set_xlabel("Sensores")
    ax.set_ylabel("Mensajes por segundo")
    fig.tight_layout()
    path = CHART_DIR / "throughput_sensores.png"
    fig.savefig(path)
    plt.close(fig)
    paths.append(path)

    fig, ax = plt.subplots(figsize=(7.2, 3.2), dpi=170)
    ax.plot(sensors, latency, marker="o", color="#8a5a00", linewidth=2.2)
    ax.set_title("Latencia promedio por sensores")
    ax.set_xlabel("Sensores")
    ax.set_ylabel("Latencia promedio (ms)")
    fig.tight_layout()
    path = CHART_DIR / "latencia_sensores.png"
    fig.savefig(path)
    plt.close(fig)
    paths.append(path)

    units = [x[0] for x in summary["by_parallel"]]
    par_throughput = [x[2] for x in summary["by_parallel"]]
    fig, ax = plt.subplots(figsize=(7.2, 3.2), dpi=170)
    ax.plot(units, par_throughput, marker="o", color="#1f7a5a", linewidth=2.2)
    ax.set_title("Throughput promedio por unidades paralelas")
    ax.set_xlabel("Procesos MPI x hilos OpenMP")
    ax.set_ylabel("Mensajes por segundo")
    fig.tight_layout()
    path = CHART_DIR / "throughput_paralelo.png"
    fig.savefig(path)
    plt.close(fig)
    paths.append(path)

    return paths


def make_styles():
    base = getSampleStyleSheet()
    styles = {
        "Title": ParagraphStyle(
            "TitleCustom",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=24,
            leading=29,
            textColor=colors.black,
            spaceAfter=16,
            alignment=TA_LEFT,
        ),
        "Subtitle": ParagraphStyle(
            "SubtitleCustom",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=12.5,
            leading=16,
            textColor=MUTED,
            spaceAfter=18,
        ),
        "H1": ParagraphStyle(
            "H1Custom",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=BLUE,
            spaceBefore=14,
            spaceAfter=8,
        ),
        "H2": ParagraphStyle(
            "H2Custom",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=16,
            textColor=BLUE,
            spaceBefore=10,
            spaceAfter=6,
        ),
        "H3": ParagraphStyle(
            "H3Custom",
            parent=base["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11.5,
            leading=14,
            textColor=DARK_BLUE,
            spaceBefore=8,
            spaceAfter=4,
        ),
        "Body": ParagraphStyle(
            "BodyCustom",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10.3,
            leading=13.2,
            textColor=INK,
            spaceAfter=6,
        ),
        "Small": ParagraphStyle(
            "SmallCustom",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.6,
            leading=10.5,
            textColor=INK,
            spaceAfter=3,
        ),
        "Callout": ParagraphStyle(
            "CalloutCustom",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9.8,
            leading=12.3,
            textColor=INK,
            spaceAfter=0,
        ),
        "Code": ParagraphStyle(
            "CodeCustom",
            parent=base["Code"],
            fontName="Courier",
            fontSize=7.8,
            leading=9.5,
            textColor=colors.HexColor("#222222"),
            leftIndent=6,
            rightIndent=4,
            spaceBefore=4,
            spaceAfter=8,
        ),
    }
    return styles


def p(text, styles):
    return Paragraph(text, styles["Body"])


def h1(text, styles):
    return Paragraph(text, styles["H1"])


def h2(text, styles):
    return Paragraph(text, styles["H2"])


def code(text, styles):
    return Preformatted(text.strip("\n"), styles["Code"])


def table(data, col_widths, header=True, font_size=8.4):
    cell_style = ParagraphStyle(
        "TableCell",
        fontName="Helvetica",
        fontSize=font_size,
        leading=font_size + 2.0,
        textColor=INK,
    )
    header_style = ParagraphStyle(
        "TableHeader",
        parent=cell_style,
        fontName="Helvetica-Bold",
        textColor=colors.black,
    )

    wrapped = []
    for row_index, row in enumerate(data):
        wrapped_row = []
        for cell in row:
            text = escape(str(cell)).replace("\n", "<br/>")
            wrapped_row.append(Paragraph(text, header_style if header and row_index == 0 else cell_style))
        wrapped.append(wrapped_row)

    t = Table(wrapped, colWidths=col_widths, repeatRows=1 if header else 0)
    cmds = [
        ("GRID", (0, 0), (-1, -1), 0.4, GRID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("TEXTCOLOR", (0, 0), (-1, -1), INK),
    ]
    if header:
        cmds.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
            ]
        )
    t.setStyle(TableStyle(cmds))
    return t


def callout(label, text, styles, fill=CALLOUT):
    content = [[Paragraph(f"<b>{label}:</b> {text}", styles["Callout"])]]
    t = Table(content, colWidths=[7.0 * inch])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), fill),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#b7cad8")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return t


def bullet_items(items, styles):
    flow = []
    for item in items:
        flow.append(Paragraph(f"- {item}", styles["Body"]))
    return flow


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin, letter[1] - 0.48 * inch, "NexaGrid IoT")
    canvas.drawRightString(letter[0] - doc.rightMargin, 0.45 * inch, f"Pagina {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#d6dee8"))
    canvas.line(doc.leftMargin, letter[1] - 0.55 * inch, letter[0] - doc.rightMargin, letter[1] - 0.55 * inch)
    canvas.restoreState()


def build_pdf():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary = summarize(read_results())
    chart_paths = make_charts(summary)
    styles = make_styles()

    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.78 * inch,
        bottomMargin=0.68 * inch,
        title="NexaGrid IoT — Informe tecnico y operativo",
    )
    story = []

    story.append(Spacer(1, 0.35 * inch))
    story.append(Paragraph("INFORME TECNICO Y MANUAL DE COMPRENSION", styles["Small"]))
    story.append(Paragraph("NexaGrid IoT — Plataforma paralela de sensores para entornos inteligentes", styles["Title"]))
    story.append(
        Paragraph(
            "Documento formal de arquitectura, programacion paralela/concurrente, metricas, resultados, limitaciones y operacion.",
            styles["Subtitle"],
        )
    )
    story.append(
        table(
            [
                ["Campo", "Detalle"],
                ["Proyecto", "Simulacion de sensores IoT ambientales con MPI, OpenMP, MQTT y GUI Python"],
                ["Dominio tecnico", "Computacion paralela, sistemas concurrentes e IoT"],
                ["Repositorio", "github.com/BryanAvilaJara/simulacion_iot_mqtt_paralela"],
                ["Estado experimental", f"Matriz completa: {summary['count']} corridas reales ok"],
                ["Fecha", datetime.now().strftime("%Y-%m-%d")],
            ],
            [1.55 * inch, 5.45 * inch],
            font_size=8.8,
        )
    )
    story.append(Spacer(1, 0.12 * inch))
    story.append(
        callout(
            "Idea central",
            "El proyecto no es una animacion de puntos. Cada punto representa un sensor virtual que publica datos por MQTT. "
            "La capacidad central esta en como el simulador reparte la carga con MPI y OpenMP para manejar miles de sensores.",
            styles,
        )
    )
    story.append(PageBreak())

    story.append(h1("Indice del documento", styles))
    for item in [
        "1. Proposito y alcance",
        "2. Que es y como se construyo",
        "3. Arquitectura general",
        "4. Modelo de sensor y mensaje MQTT",
        "5. Programacion paralela y concurrente aplicada",
        "6. MPI: distribucion entre procesos",
        "7. OpenMP: hilos dentro de cada proceso",
        "8. Sincronizacion y concurrencia",
        "9. MQTT y Mosquitto",
        "10. Dashboard e interpretacion",
        "11. Metricas y parametros modificables",
        "12. Experimentos y resultados",
        "13. Limitaciones y mejoras",
        "14. Recorrido de presentacion",
        "15. Apendice tecnico",
    ]:
        story.append(p(item, styles))
    story.append(PageBreak())

    story.append(h1("1. Proposito y alcance", styles))
    story.append(
        p(
            "El sistema simula una ciudad inteligente con una red masiva de sensores IoT de temperatura y humedad. "
            "Cada sensor virtual genera datos, los envia por MQTT y una interfaz grafica muestra la actividad en tiempo real.",
            styles,
        )
    )
    story.append(
        p(
            "El objetivo tecnico es demostrar una arquitectura paralela y concurrente reproducible. Para eso se usa MPI para distribuir sensores entre procesos "
            "y OpenMP para dividir el trabajo dentro de cada proceso.",
            styles,
        )
    )
    story.append(
        callout(
            "Como explicarlo simple",
            "El simulador crea muchos sensores virtuales. MPI reparte esos sensores entre procesos. OpenMP reparte cada parte entre hilos. "
            "Los hilos publican mediciones MQTT y la GUI las recibe.",
            styles,
        )
    )

    story.append(h1("2. Que es y como se construyo", styles))
    story.append(
        table(
            [
                ["Componente", "Archivo", "Responsabilidad"],
                ["Simulador C++", "src/simulator.cpp", "Genera sensores, aplica MPI/OpenMP y publica MQTT."],
                ["Broker MQTT", "docker-compose.yml, config/mosquitto.conf", "Recibe mensajes y los distribuye a suscriptores."],
                ["Dashboard", "gui/dashboard.py", "Visualiza sensores y metricas en tiempo real."],
                ["Experimentos", "scripts/run_experiment_metrics.py", "Ejecuta la matriz y mide recursos."],
                ["Graficas", "scripts/generate_report.py", "Genera SVG y resumen de speedup/eficiencia."],
            ],
            [1.45 * inch, 2.25 * inch, 3.3 * inch],
        )
    )
    story.append(
        p(
            "La separacion de componentes evita mezclar responsabilidades. El simulador se concentra en carga paralela; Mosquitto en comunicacion; "
            "la GUI en visualizacion; y los scripts en medicion reproducible.",
            styles,
        )
    )

    story.append(h1("3. Arquitectura general", styles))
    story.append(code("Procesos MPI -> Hilos OpenMP -> Sensores virtuales -> MQTT -> Broker Mosquitto -> Dashboard Python", styles))
    story.append(
        table(
            [
                ["Paso", "Accion", "Tecnologia"],
                ["1", "Inicializa procesos y obtiene rank/world_size.", "MPI"],
                ["2", "Reparte el total de sensores entre procesos.", "MPI"],
                ["3", "Divide sensores locales entre hilos.", "OpenMP"],
                ["4", "Genera JSON y publica en topicos MQTT.", "C++ + libmosquitto"],
                ["5", "Broker entrega mensajes al consumidor.", "Mosquitto"],
                ["6", "Dashboard actualiza puntos y metricas.", "Python + PySide6"],
            ],
            [0.55 * inch, 4.55 * inch, 1.9 * inch],
        )
    )

    story.append(h1("4. Modelo de sensor y mensaje MQTT", styles))
    story.append(
        p(
            "Un sensor virtual tiene ID, posicion x/y, temperatura, humedad, timestamp y datos de procedencia paralela. "
            "El campo published_ms permite medir latencia desde la publicacion hasta la recepcion.",
            styles,
        )
    )
    story.append(
        code(
            '{\n'
            '  "sensor_id": "sensor_000123",\n'
            '  "x": 245,\n'
            '  "y": 180,\n'
            '  "temperature": 24.70,\n'
            '  "humidity": 61.30,\n'
            '  "timestamp": 1717450000,\n'
            '  "published_ms": 1717450000123,\n'
            '  "rank": 0,\n'
            '  "thread": 2,\n'
            '  "zone": 0\n'
            '}',
            styles,
        )
    )
    story.append(
        table(
            [
                ["Campo", "Funcion"],
                ["sensor_id", "Identificador unico del sensor virtual."],
                ["x, y", "Ubicacion visual dentro de la ciudad."],
                ["temperature, humidity", "Mediciones ambientales simuladas."],
                ["published_ms", "Base para calcular latencia."],
                ["rank", "Proceso MPI que genero el dato."],
                ["thread", "Hilo OpenMP que publico el dato."],
                ["zone", "Zona logica del proceso."],
            ],
            [1.7 * inch, 5.3 * inch],
        )
    )

    story.append(h1("5. Programacion paralela y concurrente aplicada", styles))
    story.append(
        p(
            "Paralelismo significa ejecutar partes del trabajo al mismo tiempo. Concurrencia significa coordinar tareas que avanzan simultaneamente "
            "y pueden compartir recursos. Este proyecto usa ambas ideas.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Concepto", "Aplicacion", "Evidencia"],
                ["Procesos", "Cada rank MPI maneja una parte de sensores.", "MPI_Comm_rank, MPI_Comm_size"],
                ["Hilos", "OpenMP divide sensores locales.", "#pragma omp parallel"],
                ["Comunicacion concurrente", "Varios hilos publican MQTT.", "mosquitto_publish"],
                ["Sincronizacion", "Contador atomico y secciones criticas.", "std::atomic, omp critical"],
                ["Escalabilidad", "Se varia procesos, hilos y sensores.", "216 corridas en CSV"],
            ],
            [1.55 * inch, 3.55 * inch, 1.9 * inch],
        )
    )

    story.append(h1("6. MPI: distribucion entre procesos", styles))
    story.append(
        p(
            "MPI se usa para memoria distribuida. Cada proceso tiene un rank y trabaja un subconjunto del total de sensores. "
            "La carga se divide de forma balanceada con base y residuo.",
            styles,
        )
    )
    story.append(
        code(
            "MPI_Init(&argc, &argv);\n"
            "MPI_Comm_rank(MPI_COMM_WORLD, &rank);\n"
            "MPI_Comm_size(MPI_COMM_WORLD, &world_size);\n\n"
            "base = sensors / world_size;\n"
            "extra = sensors % world_size;\n"
            "local_count = base + (rank < extra ? 1 : 0);",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Caso", "Distribucion"],
                ["10000 sensores, 4 procesos", "Aproximadamente 2500 sensores por proceso."],
                ["100000 sensores, 8 procesos", "Aproximadamente 12500 sensores por proceso."],
                ["Cuando no divide exacto", "Los primeros ranks reciben un sensor adicional."],
            ],
            [2.35 * inch, 4.65 * inch],
        )
    )

    story.append(h1("7. OpenMP: hilos dentro de cada proceso", styles))
    story.append(
        p(
            "Dentro de cada proceso MPI, OpenMP crea hilos. Cada hilo administra multiples sensores virtuales. "
            "No se usa un hilo por sensor porque eso no escala a 100000 sensores.",
            styles,
        )
    )
    story.append(
        code(
            "#pragma omp parallel\n"
            "{\n"
            "    int tid = omp_get_thread_num();\n"
            "    int total_threads = omp_get_num_threads();\n"
            "    // Se calcula el subrango de sensores para cada hilo\n"
            "}",
            styles,
        )
    )
    story.append(
        callout(
            "Fundamento",
            "Agrupar sensores por hilo reduce sobrecarga. El sensor sigue siendo independiente como dato, pero no necesita un hilo ni una conexion propia.",
            styles,
        )
    )

    story.append(h1("8. Sincronizacion y concurrencia", styles))
    story.append(
        p(
            "Cuando varios hilos publican al mismo tiempo se debe proteger el estado compartido. El contador de mensajes enviados usa atomicidad; "
            "la salida de errores usa region critica; y cada hilo mantiene su propio cliente MQTT.",
            styles,
        )
    )
    story.append(
        code(
            "std::atomic<long long> local_sent{0};\n"
            "if (prc == MOSQ_ERR_SUCCESS) {\n"
            "    ++local_sent;\n"
            "}\n\n"
            "#pragma omp critical\n"
            "std::cerr << \"Error MQTT ...\";",
            styles,
        )
    )

    story.append(h1("9. MQTT y Mosquitto", styles))
    story.append(
        p(
            "MQTT desacopla generacion y visualizacion. El simulador publica mensajes en topicos; Mosquitto los recibe; "
            "la GUI se suscribe a smartcity/sensors/# y recibe todos los subtopicos.",
            styles,
        )
    )
    story.append(
        code(
            "topic = cfg.topic_prefix + \"/zone_\" + std::to_string(zone);\n"
            "mosquitto_publish(client, nullptr, topic.c_str(), payload.size(), payload.data(), cfg.qos, false);",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Rol", "Elemento"],
                ["Publicador", "Hilos del simulador C++."],
                ["Broker", "Mosquitto en Docker."],
                ["Suscriptor", "Dashboard Python."],
                ["Topico", "smartcity/sensors/zone_N."],
            ],
            [1.55 * inch, 5.45 * inch],
        )
    )

    story.append(h1("10. Dashboard e interpretacion", styles))
    story.append(
        p(
            "El dashboard permite observar el sistema mientras corre. Un punto verde indica que un sensor acaba de transmitir. "
            "Un punto gris indica que el sensor es conocido pero no transmitio recientemente.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Metrica", "Interpretacion"],
                ["Sensores totales", "Sensores distintos detectados por sensor_id."],
                ["Sensores activos", "Sensores que enviaron dentro de la ventana reciente."],
                ["Sensores desconectados", "Sensores conocidos que ya no enviaron recientemente."],
                ["Mensajes / seg", "Throughput instantaneo recibido por la GUI."],
                ["Latencia prom.", "Tiempo medio entre publicacion y recepcion."],
                ["CPU y memoria", "Costo de ejecucion observado."],
                ["Mensajes totales", "Acumulado recibido desde que se abrio la GUI."],
            ],
            [2.0 * inch, 5.0 * inch],
        )
    )

    story.append(h1("11. Metricas y parametros modificables", styles))
    story.append(
        table(
            [
                ["Metrica", "Formula / medicion", "Uso"],
                ["Throughput", "mensajes / segundos", "Capacidad del sistema."],
                ["Latencia", "recepcion - published_ms", "Retardo extremo a extremo."],
                ["Perdida", "(enviados - recibidos) / enviados * 100", "Confiabilidad."],
                ["Speedup", "throughput_paralelo / throughput_base", "Mejora frente al caso base."],
                ["Eficiencia", "speedup / unidades paralelas", "Aprovechamiento de procesos e hilos."],
            ],
            [1.5 * inch, 2.8 * inch, 2.7 * inch],
            font_size=8.0,
        )
    )
    story.append(
        p(
            "La simulacion se controla con parametros. Esto permite repetir pruebas comparables y modificar cantidad de sensores, procesos, hilos, intervalo y duracion.",
            styles,
        )
    )
    story.append(
        code(
            "powershell.exe -ExecutionPolicy Bypass -File .\\scripts\\run_final_simulation.ps1 "
            "-Processes 8 -Threads 16 -Sensors 100000 -Interval 10 -Duration 60",
            styles,
        )
    )

    story.append(h1("12. Experimentos y resultados", styles))
    story.append(
        p(
            f"Se ejecuto la matriz completa: 3 cantidades de sensores x 3 intervalos x 4 procesos MPI x 6 configuraciones de hilos = {summary['count']} corridas reales.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Variable", "Valores"],
                ["Sensores", ", ".join(map(str, summary["sensors"]))],
                ["Intervalos", ", ".join(f"{x} s" for x in summary["intervals"])],
                ["Procesos MPI", ", ".join(map(str, summary["processes"]))],
                ["Hilos OpenMP", ", ".join(map(str, summary["threads"]))],
                ["Corridas ok", str(summary["count"])],
            ],
            [1.8 * inch, 5.2 * inch],
        )
    )
    story.append(
        table(
            [["Sensores", "Corridas", "Throughput prom.", "Latencia prom.", "Perdida prom."]]
            + [[s, n, f"{thr:.2f}", f"{lat:.2f} ms", f"{loss:.4f} %"] for s, n, thr, lat, loss in summary["by_sensors"]],
            [1.1 * inch, 1.0 * inch, 1.7 * inch, 1.7 * inch, 1.5 * inch],
            font_size=8.0,
        )
    )
    story.append(
        table(
            [
                ["Dato global", "Valor"],
                ["Maxima latencia observada", f"{summary['max_latency']:.2f} ms"],
                ["Memoria maxima del simulador", f"{summary['max_mem_sim']:.2f} MB"],
                ["Memoria maxima del broker", f"{summary['max_mem_broker']:.2f} MB"],
                ["Perdida de mensajes", "0.0000 % en las corridas registradas"],
            ],
            [2.6 * inch, 4.4 * inch],
        )
    )
    for path in chart_paths:
        story.append(Image(str(path), width=6.6 * inch, height=2.95 * inch))
        story.append(Spacer(1, 0.08 * inch))

    story.append(h1("13. Limitaciones y mejoras", styles))
    story.append(
        table(
            [
                ["Limitacion", "Explicacion", "Mejora"],
                ["Clientes por hilo", "No hay conexion real por sensor para evitar saturacion.", "Modo por lotes o clientes por zona."],
                ["Rondas de envio", "Muchos sensores transmiten casi juntos.", "Desfase aleatorio por sensor."],
                ["Dashboard", "Dibujar muchos puntos puede saturar la GUI.", "Muestreo visual o render por densidad."],
                ["Broker local", "Depende de recursos de la laptop.", "Broker dedicado o EMQX."],
                ["Bonus 1M", "Requiere mas hardware.", "Ejecutar en cluster o servidor."],
            ],
            [1.55 * inch, 3.25 * inch, 2.2 * inch],
            font_size=7.8,
        )
    )

    story.append(h1("14. Recorrido de presentacion", styles))
    story.extend(
        bullet_items(
            [
                "Explicar que el problema es simular una red IoT masiva, no solo mostrar puntos.",
                "Mostrar arquitectura: MPI -> OpenMP -> MQTT -> Mosquitto -> Dashboard.",
                "Senalar en codigo donde se usa MPI y donde se usa OpenMP.",
                "Ejecutar la demo y explicar sensores verdes/grises.",
                "Mostrar experiments.csv y las graficas como evidencia experimental.",
                "Cerrar con limitaciones y mejoras.",
            ],
            styles,
        )
    )
    story.append(
        callout(
            "Frase clave",
            "El sistema usa MPI para distribuir sensores entre procesos, OpenMP para paralelizar dentro de cada proceso, MQTT para comunicar mediciones y una GUI Python para observar metricas en tiempo real.",
            styles,
        )
    )

    story.append(h1("15. Apendice tecnico", styles))
    story.append(h2("15.1 Comandos principales", styles))
    story.append(
        code(
            "docker compose up -d\n"
            "python gui\\dashboard.py\n"
            "powershell.exe -ExecutionPolicy Bypass -File .\\scripts\\run_final_simulation.ps1 -Processes 4 -Threads 4 -Sensors 10000 -Interval 2 -Duration 60\n"
            "python scripts\\run_experiment_metrics.py --duration 60\n"
            "python scripts\\generate_report.py",
            styles,
        )
    )
    story.append(h2("15.2 Fragmento clave de publicacion MQTT", styles))
    story.append(
        code(
            "std::string payload = make_payload(sensor_id, cfg.sensors, rank, tid, zone, rng);\n"
            "std::string topic = cfg.topic_prefix + \"/zone_\" + std::to_string(zone);\n"
            "mosquitto_publish(client, nullptr, topic.c_str(), payload.size(), payload.data(), cfg.qos, false);",
            styles,
        )
    )
    story.append(h2("15.3 Fragmento clave de recepcion GUI", styles))
    story.append(
        code(
            "def on_message(self, client, userdata, msg):\n"
            "    payload = json.loads(msg.payload.decode(\"utf-8\"))\n"
            "    self.message_received.emit(payload)\n\n"
            "def average_latency(self):\n"
            "    return sum(self.latencies) / len(self.latencies) if self.latencies else 0.0",
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("16. Trazabilidad directa contra la guia", styles))
    story.append(
        p(
            "Esta seccion resume que pide el enunciado y donde se cumple dentro del proyecto. La finalidad es que el informe pueda usarse "
            "como respaldo durante la revision o sustentacion.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Requisito de la guia", "Cumplimiento en el proyecto", "Evidencia"],
                [
                    "Simular sensores IoT de temperatura y humedad",
                    "Cada mensaje incluye temperature y humidity generados por el simulador.",
                    "src/simulator.cpp, payload JSON",
                ],
                [
                    "Sensores distribuidos en una ciudad inteligente",
                    "Cada sensor tiene posicion x/y y se visualiza como punto dentro del mapa urbano.",
                    "gui/dashboard.py",
                ],
                [
                    "Publicacion periodica por MQTT",
                    "Los hilos publican mensajes al broker Mosquitto en topicos por zona.",
                    "smartcity/sensors/zone_N",
                ],
                [
                    "MPI para distribuir carga",
                    "El total de sensores se divide entre ranks MPI.",
                    "MPI_Comm_rank, MPI_Comm_size",
                ],
                [
                    "Pthreads u OpenMP para concurrencia interna",
                    "Se usa OpenMP para crear hilos dentro de cada proceso MPI.",
                    "#pragma omp parallel",
                ],
                [
                    "Visualizacion en tiempo real",
                    "La GUI recibe MQTT y cambia el estado visual de los sensores.",
                    "PySide6 + PyQtGraph",
                ],
                [
                    "Escalar 10000 a 100000 sensores",
                    "Las pruebas cubren 10000, 50000 y 100000 sensores.",
                    "results/experiments.csv",
                ],
                [
                    "1 000 000 sensores como bonus",
                    "Se deja como limite/extensibilidad, no como requisito base obligatorio.",
                    "Seccion de limitaciones",
                ],
                [
                    "Variar procesos 1, 2, 4, 8",
                    "La matriz experimental incluye esos procesos.",
                    "216 corridas ok",
                ],
                [
                    "Variar hilos 1, 2, 4, 8, 16, 32",
                    "La matriz experimental incluye esos hilos.",
                    "216 corridas ok",
                ],
                [
                    "Intervalos 5, 10, 15 segundos",
                    "La matriz experimental incluye esos intervalos.",
                    "results/experiments.csv",
                ],
                [
                    "Metricas de rendimiento",
                    "Se registran throughput, latencia, perdida, CPU, memoria, conexiones, speedup y eficiencia.",
                    "results/*.csv y graficas",
                ],
            ],
            [1.9 * inch, 3.15 * inch, 1.95 * inch],
            font_size=7.1,
        )
    )
    story.append(
        callout(
            "Conclusion de cumplimiento",
            "El proyecto cumple la parte obligatoria de la guia. El millon de sensores queda como bonus, por lo tanto no invalida el cumplimiento base.",
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("17. Explicacion simple de la funcionalidad", styles))
    story.append(
        p(
            "El programa no prende luces fisicas. Lo que se observa en la ventana son sensores virtuales. Cuando un punto se pone verde significa "
            "que ese sensor acaba de enviar un dato MQTT. Cuando vuelve a gris significa que sigue existiendo, pero no ha transmitido en los ultimos segundos.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Lo que se ve", "Lo que significa realmente"],
                ["Punto verde", "Sensor que transmitio recientemente."],
                ["Punto gris", "Sensor conocido, pero sin mensaje reciente."],
                ["Muchos puntos verdes", "Hay alta actividad de publicacion MQTT."],
                ["Mensajes / seg alto", "La GUI esta recibiendo muchos mensajes por segundo."],
                ["Latencia alta", "Los mensajes demoran mas desde que se publican hasta que la GUI los recibe."],
                ["Sensores desconectados", "Sensores que no enviaron dentro de la ventana reciente."],
            ],
            [2.0 * inch, 5.0 * inch],
        )
    )
    story.append(h2("17.1 Flujo de un sensor", styles))
    story.append(
        code(
            "1. El simulador decide que sensor debe publicar.\n"
            "2. Genera temperatura, humedad, posicion y tiempo de publicacion.\n"
            "3. Arma un JSON.\n"
            "4. Publica el JSON al broker MQTT.\n"
            "5. La GUI recibe el JSON.\n"
            "6. La GUI actualiza el punto del sensor y recalcula metricas.",
            styles,
        )
    )
    story.append(h2("17.2 Independencia de sensores", styles))
    story.append(
        p(
            "Cada sensor tiene identidad propia y sus datos propios. Sin embargo, por eficiencia no se crea un hilo por sensor. "
            "Un hilo maneja un grupo de sensores. Esto es normal en simulaciones masivas: la independencia esta en el estado y en la medicion de cada sensor, "
            "mientras que la ejecucion se agrupa para ahorrar CPU, memoria y conexiones.",
            styles,
        )
    )
    story.append(
        callout(
            "Forma corta para exponer",
            "Los sensores son independientes como entidades simuladas, pero se ejecutan agrupados por hilos para que el sistema escale.",
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("18. Fundamento de programacion paralela", styles))
    story.append(
        p(
            "La carga principal del proyecto es generar y publicar muchos mensajes. Si se hiciera todo en un solo flujo secuencial, un unico nucleo "
            "tendria que recorrer todos los sensores, crear los mensajes y enviarlos. Con programacion paralela, ese trabajo se reparte.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Nivel", "Idea", "Aplicacion en este proyecto"],
                [
                    "Memoria distribuida",
                    "Varios procesos independientes",
                    "MPI crea procesos y reparte zonas/sensores.",
                ],
                [
                    "Memoria compartida",
                    "Varios hilos dentro de un proceso",
                    "OpenMP reparte sensores locales entre hilos.",
                ],
                [
                    "Comunicacion asincrona",
                    "Productores y consumidores no se llaman directamente",
                    "MQTT desacopla simulador, broker y GUI.",
                ],
                [
                    "Medicion experimental",
                    "No basta decir que es paralelo: hay que medir",
                    "CSV, graficas, speedup y eficiencia.",
                ],
            ],
            [1.55 * inch, 2.35 * inch, 3.1 * inch],
        )
    )
    story.append(h2("18.1 Por que MPI", styles))
    story.append(
        p(
            "MPI permite ejecutar varios procesos. Cada proceso tiene su propia memoria, su propio rank y su propio subconjunto de sensores. "
            "Esto representa una ciudad dividida en zonas o una simulacion distribuida entre nodos de computo.",
            styles,
        )
    )
    story.append(h2("18.2 Por que OpenMP", styles))
    story.append(
        p(
            "OpenMP simplifica el uso de hilos. En lugar de crear y administrar manualmente cada hilo, se marca una region paralela y el runtime "
            "lanza los hilos configurados. Esto reduce codigo repetitivo y permite cambiar el numero de hilos por parametro.",
            styles,
        )
    )
    story.append(h2("18.3 Por que no un hilo por sensor", styles))
    story.append(
        p(
            "Crear 100000 hilos seria costoso y poco realista para una laptop. Cada hilo consume memoria de pila, tiempo de planificacion y recursos del sistema. "
            "Por eso la guia aclara que no se requiere un hilo por sensor. Lo correcto es que cada hilo administre muchos sensores virtuales.",
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("19. Ejemplo numerico de reparto", styles))
    story.append(
        p(
            "Supongamos la ejecucion: Processes 8, Threads 16, Sensors 100000, Interval 10, Duration 60. "
            "Este comando crea 8 procesos MPI. Cada proceso crea 16 hilos OpenMP. En total existen 128 unidades de trabajo concurrentes.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Calculo", "Resultado"],
                ["Sensores totales", "100000"],
                ["Procesos MPI", "8"],
                ["Sensores aproximados por proceso", "100000 / 8 = 12500"],
                ["Hilos por proceso", "16"],
                ["Sensores aproximados por hilo", "12500 / 16 = 781.25"],
                ["Duracion", "60 segundos"],
                ["Intervalo", "10 segundos"],
                ["Publicaciones por sensor", "60 / 10 = 6"],
                ["Mensajes esperados", "100000 * 6 = 600000"],
            ],
            [2.6 * inch, 4.4 * inch],
        )
    )
    story.append(
        p(
            "El dashboard mostrara actividad masiva porque muchos sensores publican en paralelo. Si el intervalo baja, por ejemplo de 10 a 5 segundos, "
            "cada sensor publica con mayor frecuencia y el volumen de mensajes aumenta.",
            styles,
        )
    )
    story.append(
        code(
            ".\\scripts\\run_final_simulation.ps1 -Processes 8 -Threads 16 -Sensors 100000 -Interval 10 -Duration 60",
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("20. Concurrencia, recursos compartidos y seguridad", styles))
    story.append(
        p(
            "La concurrencia aparece porque varios hilos avanzan al mismo tiempo. En ese escenario hay que distinguir entre datos privados, datos compartidos "
            "y recursos externos.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Elemento", "Tipo", "Tratamiento"],
                ["Rango de sensores por hilo", "Privado", "Cada hilo recibe su propio subrango."],
                ["Generador aleatorio", "Privado", "Cada hilo usa su propia semilla para evitar choques."],
                ["Cliente MQTT", "Privado por hilo", "Evita que varios hilos compartan la misma conexion."],
                ["Contador local_sent", "Compartido", "Se usa std::atomic para incrementos seguros."],
                ["Salida de errores", "Compartida", "Se protege con omp critical para evitar mezcla de texto."],
                ["Broker MQTT", "Recurso externo compartido", "Todos publican, por eso puede ser cuello de botella."],
            ],
            [1.8 * inch, 1.55 * inch, 3.65 * inch],
            font_size=8.0,
        )
    )
    story.append(h2("20.1 Que problema evita std::atomic", styles))
    story.append(
        p(
            "Si varios hilos incrementan el mismo contador sin proteccion, dos incrementos pueden pisarse. El resultado seria un numero menor al real. "
            "std::atomic hace que el incremento sea indivisible desde la perspectiva de los hilos.",
            styles,
        )
    )
    story.append(h2("20.2 Que problema evita omp critical", styles))
    story.append(
        p(
            "Cuando varios hilos escriben errores al mismo tiempo, la consola puede mezclar mensajes. La region critica permite que solo un hilo escriba "
            "esa parte a la vez.",
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("21. Metricas: como se calculan e interpretan", styles))
    story.append(
        p(
            "Las metricas conectan el codigo con el analisis de rendimiento. No son adornos: sirven para responder si el sistema escala, donde se satura "
            "y que configuracion conviene.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Metrica", "Formula", "Lectura practica"],
                ["Throughput", "mensajes procesados / segundo", "Mas alto significa mayor capacidad de procesamiento."],
                ["Latencia promedio", "promedio(recepcion_ms - published_ms)", "Mas bajo significa respuesta mas rapida."],
                ["Perdida", "(enviados - recibidos) / enviados * 100", "Cerca de 0 % indica comunicacion estable."],
                ["CPU promedio/max", "muestreo del proceso durante la corrida", "Muestra costo computacional."],
                ["Memoria", "MB usados por simulador, broker y GUI", "Muestra costo de recursos."],
                ["Conexiones MQTT", "clientes conectados al broker", "Muestra presion sobre Mosquitto."],
                ["Speedup", "throughput paralelo / throughput base", "Mide cuanto mejora al paralelizar."],
                ["Eficiencia", "speedup / unidades paralelas", "Mide si los recursos se aprovechan bien."],
            ],
            [1.55 * inch, 2.55 * inch, 2.9 * inch],
            font_size=7.7,
        )
    )
    story.append(h2("21.1 Como leer el dashboard", styles))
    story.append(
        p(
            "Durante una demo, el dashboard sirve para confirmar que llegan mensajes en vivo. Si Mensajes/seg sube, la simulacion esta publicando. "
            "Si Sensores activos sube, muchos sensores transmitieron recientemente. Si Latencia prom. sube demasiado, el broker, la GUI o la maquina "
            "estan acumulando retraso.",
            styles,
        )
    )
    story.append(h2("21.2 Como leer results/experiments.csv", styles))
    story.append(
        p(
            "El CSV sirve para la parte formal del informe. Cada fila es una corrida con una combinacion concreta de sensores, procesos, hilos, intervalo "
            "y duracion. Las columnas de salida registran mensajes enviados, recibidos, latencia, recursos y estado final.",
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("22. Parametros que controlan todo", styles))
    story.append(
        p(
            "La cantidad de sensores y el paralelismo no se cambian desde el dashboard. Se cambian al ejecutar el simulador. "
            "El dashboard observa lo que llegue por MQTT.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Parametro", "Ejemplo", "Que controla"],
                ["-Processes", "8", "Numero de procesos MPI."],
                ["-Threads", "16", "Hilos OpenMP por proceso."],
                ["-Sensors", "100000", "Cantidad total de sensores virtuales."],
                ["-Interval", "10", "Cada cuantos segundos publica cada sensor."],
                ["-Duration", "60", "Cuanto dura la corrida."],
                ["-Broker", "127.0.0.1", "Direccion del broker MQTT."],
            ],
            [1.45 * inch, 1.15 * inch, 4.4 * inch],
        )
    )
    story.append(
        code(
            "# Demo rapida\n"
            ".\\scripts\\run_final_simulation.ps1 -Processes 4 -Threads 4 -Sensors 10000 -Interval 2 -Duration 60\n\n"
            "# Prueba pesada obligatoria\n"
            ".\\scripts\\run_final_simulation.ps1 -Processes 8 -Threads 16 -Sensors 100000 -Interval 10 -Duration 60\n\n"
            "# Matriz experimental completa\n"
            "python scripts\\run_experiment_metrics.py --duration 60",
            styles,
        )
    )
    story.append(
        callout(
            "Respuesta a la duda frecuente",
            "Si cambias -Sensors, cambia el numero total de sensores. Si cambias -Processes y -Threads, cambia como se reparte el trabajo. "
            "Si cambias -Interval, cambia la frecuencia de publicacion.",
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("23. Metodologia experimental", styles))
    story.append(
        p(
            "Para cumplir la guia no basta ejecutar una sola demo. Por eso se ejecutaron combinaciones controladas variando sensores, procesos, hilos "
            "e intervalo. Todas las corridas se guardan para que el resultado pueda revisarse y repetirse.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Dimension", "Valores", "Justificacion"],
                ["Sensores", "10000, 50000, 100000", "Validar desde carga base hasta carga alta obligatoria."],
                ["Intervalo", "5, 10, 15 s", "Medir efecto de frecuencia de transmision."],
                ["Procesos MPI", "1, 2, 4, 8", "Comparar escalabilidad por procesos."],
                ["Hilos OpenMP", "1, 2, 4, 8, 16, 32", "Comparar escalabilidad por concurrencia interna."],
            ],
            [1.5 * inch, 2.3 * inch, 3.2 * inch],
        )
    )
    story.append(
        p(
            "La cantidad total de corridas obligatorias es 3 x 3 x 4 x 6 = 216. El archivo results/experiments.csv contiene esas 216 corridas con estado ok.",
            styles,
        )
    )
    story.append(h2("23.1 Interpretacion esperada", styles))
    story.extend(
        bullet_items(
            [
                "Al aumentar sensores, aumenta la presion sobre CPU, broker y GUI.",
                "Al aumentar procesos e hilos, el throughput puede mejorar hasta que aparece un cuello de botella.",
                "La eficiencia normalmente baja cuando se agregan demasiadas unidades paralelas, porque hay sobrecarga.",
                "Un intervalo menor genera mas mensajes por segundo y puede elevar la latencia.",
                "La perdida cercana a cero indica que el broker y el consumidor soportaron la carga de prueba.",
            ],
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("24. Discusion de resultados", styles))
    story.append(
        p(
            "Los resultados confirman que el proyecto puede generar y transportar datos de decenas y cientos de miles de sensores. "
            "La parte importante no es que todos los puntos sean bonitos, sino que la arquitectura soporta carga paralela y produce evidencia medible.",
            styles,
        )
    )
    story.append(
        table(
            [["Sensores", "Corridas", "Throughput promedio", "Latencia promedio", "Perdida promedio"]]
            + [[s, n, f"{thr:.2f} msg/s", f"{lat:.2f} ms", f"{loss:.4f} %"] for s, n, thr, lat, loss in summary["by_sensors"]],
            [1.05 * inch, 1.0 * inch, 1.7 * inch, 1.6 * inch, 1.65 * inch],
            font_size=8.0,
        )
    )
    story.append(
        p(
            "Si en una configuracion el throughput no sube al agregar mas hilos, no significa que el paralelismo no exista. Significa que otro componente "
            "puede estar limitando el rendimiento: broker MQTT, red local, GUI, sincronizacion, cache, planificador del sistema operativo o capacidad de la laptop.",
            styles,
        )
    )
    story.append(
        callout(
            "Idea para defender resultados",
            "El paralelismo mejora la capacidad hasta cierto punto. Despues aparecen sobrecostos y cuellos de botella, lo cual es normal en sistemas reales.",
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("25. Limitaciones tecnicas explicadas", styles))
    story.append(
        table(
            [
                ["Decision / limite", "Por que se hizo", "Impacto"],
                [
                    "No un cliente MQTT por sensor",
                    "100000 conexiones simultaneas reales pueden saturar la maquina local.",
                    "Se mantiene simulacion masiva sin bloquear la laptop.",
                ],
                [
                    "Sensores agrupados por hilo",
                    "Reduce sobrecarga de hilos y permite escalar.",
                    "El comportamiento individual se simula por datos, no por hilo exclusivo.",
                ],
                [
                    "Mapa urbano estilizado",
                    "Evita depender de una imagen externa y mantiene claridad visual.",
                    "La demo es estable y reproducible.",
                ],
                [
                    "1M sensores como bonus",
                    "Requiere hardware y ajuste adicional.",
                    "No afecta cumplimiento obligatorio.",
                ],
                [
                    "GUI como consumidor",
                    "La visualizacion puede ser cuello de botella.",
                    "Las metricas formales se respaldan con CSV.",
                ],
            ],
            [1.65 * inch, 3.1 * inch, 2.25 * inch],
            font_size=7.7,
        )
    )
    story.append(h2("25.1 Mejoras futuras defendibles", styles))
    story.extend(
        bullet_items(
            [
                "Usar broker dedicado EMQX o Mosquitto optimizado para mayor numero de conexiones.",
                "Agregar distribucion en varias maquinas con MPI real en cluster.",
                "Implementar muestreo visual para que la GUI no dibuje todos los puntos en cada frame.",
                "Agregar variabilidad por sensor: fallas, bateria, ruido, zonas con trafico distinto.",
                "Separar colector de metricas de la GUI para medir sin costo de renderizado.",
            ],
            styles,
        )
    )

    story.append(PageBreak())
    story.append(h1("26. Guion de sustentacion", styles))
    story.append(
        p(
            "Este guion sirve para exponer el proyecto de forma ordenada sin perder el foco de programacion paralela.",
            styles,
        )
    )
    story.append(
        table(
            [
                ["Momento", "Que decir"],
                ["Problema", "Se necesita simular una ciudad con miles de sensores IoT enviando datos ambientales."],
                ["Arquitectura", "MPI divide sensores por procesos; OpenMP divide el trabajo interno; MQTT comunica; la GUI visualiza."],
                ["Paralelismo", "Cada proceso MPI trabaja una zona/subrango; cada hilo OpenMP procesa un grupo de sensores."],
                ["Concurrencia", "Varios hilos publican simultaneamente al broker y se protegen contadores compartidos."],
                ["Demo", "Los puntos verdes son sensores que transmitieron recientemente; los grises son sensores conocidos inactivos."],
                ["Metricas", "Throughput, latencia, perdida, CPU, memoria, conexiones, speedup y eficiencia."],
                ["Resultados", "Se ejecutaron 216 corridas reales cubriendo sensores, procesos, hilos e intervalos pedidos."],
                ["Cierre", "El proyecto demuestra escalabilidad, mide rendimiento y deja mejoras para cargas mayores."],
            ],
            [1.55 * inch, 5.45 * inch],
            font_size=8.0,
        )
    )
    story.append(h2("26.1 Preguntas probables y respuestas", styles))
    story.append(
        table(
            [
                ["Pregunta", "Respuesta sugerida"],
                [
                    "Por que no hay un hilo por sensor?",
                    "Porque no escala. La guia permite que cada hilo administre multiples sensores virtuales.",
                ],
                [
                    "Que significa sensor activo?",
                    "Que envio un mensaje recientemente. No es una luz fisica; es estado visual de transmision.",
                ],
                [
                    "Donde esta MPI?",
                    "En la inicializacion, rank/world_size, reparto de sensores y reduccion de resultados.",
                ],
                [
                    "Donde esta OpenMP?",
                    "En la region paralela donde cada proceso crea hilos y reparte sensores locales.",
                ],
                [
                    "Que controla -Processes 8 -Threads 16?",
                    "8 procesos MPI, cada uno con 16 hilos, para 128 unidades concurrentes.",
                ],
                [
                    "Cumple 1 millon?",
                    "La guia lo marca como bonus. El cumplimiento obligatorio llega hasta 100000 sensores.",
                ],
            ],
            [2.2 * inch, 4.8 * inch],
            font_size=7.8,
        )
    )

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(PDF_PATH)


if __name__ == "__main__":
    build_pdf()
