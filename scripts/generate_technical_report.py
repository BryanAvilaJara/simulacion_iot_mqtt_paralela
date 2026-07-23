from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
    Spacer, Table, TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "01_INFORME_ACADEMICO"
CHARTS = ROOT / "docs" / "03_ANEXOS_RESULTADOS" / "graficos_informe_academico"
PDF = OUT / "INFORME_ACADEMICO_NEXAGRID_IOT_UNMSM.pdf"
DATA = ROOT / "docs" / "03_ANEXOS_RESULTADOS" / "experiments.csv"

NAVY = colors.HexColor("#16324F")
BLUE = colors.HexColor("#236B8E")
CYAN = colors.HexColor("#2A9D8F")
INK = colors.HexColor("#1E2933")
MUTED = colors.HexColor("#5D6B78")
PALE = colors.HexColor("#EEF4F7")
GRID = colors.HexColor("#C9D4DC")


def register_fonts():
    candidates = [
        ("C:/Windows/Fonts/calibri.ttf", "C:/Windows/Fonts/calibrib.ttf"),
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ]
    for regular, bold in candidates:
        if Path(regular).exists() and Path(bold).exists():
            pdfmetrics.registerFont(TTFont("Academic", regular))
            pdfmetrics.registerFont(TTFont("Academic-Bold", bold))
            return "Academic", "Academic-Bold"
    return "Helvetica", "Helvetica-Bold"


FONT, FONT_BOLD = register_fonts()


def read_rows():
    with DATA.open(newline="", encoding="utf-8") as handle:
        return [row for row in csv.DictReader(handle) if row.get("notes") == "ok"]


def number(row, key):
    try:
        return float(row[key])
    except (KeyError, TypeError, ValueError):
        return 0.0


def summarize(rows):
    by_sensors = defaultdict(list)
    by_interval = defaultdict(list)
    for row in rows:
        by_sensors[int(row["sensors"])].append(row)
        by_interval[int(row["interval_seconds"])].append(row)

    def mean(group, key):
        return statistics.mean(number(row, key) for row in group)

    speedup_group = [
        row for row in rows
        if int(row["sensors"]) == 100000 and int(row["interval_seconds"]) == 5
    ]
    speedup_baseline_row = next(
        (
            row for row in speedup_group
            if int(row["processes"]) == 1 and int(row["threads"]) == 1
        ),
        None,
    )
    speedup_baseline = (
        number(speedup_baseline_row, "simulator_throughput_msgs_s")
        if speedup_baseline_row else 0.0
    )
    speedup_peak = max(
        (number(row, "simulator_throughput_msgs_s") for row in speedup_group),
        default=0.0,
    )
    measured_speedup = speedup_peak / speedup_baseline if speedup_baseline else 0.0

    return {
        "count": len(rows),
        "sensors": sorted({int(r["sensors"]) for r in rows}),
        "processes": sorted({int(r["processes"]) for r in rows}),
        "threads": sorted({int(r["threads"]) for r in rows}),
        "intervals": sorted({int(r["interval_seconds"]) for r in rows}),
        "by_sensors": [(k, mean(v, "simulator_throughput_msgs_s"), mean(v, "avg_latency_ms"), mean(v, "loss_percent")) for k, v in sorted(by_sensors.items())],
        "by_interval": [(k, mean(v, "simulator_throughput_msgs_s"), mean(v, "avg_latency_ms")) for k, v in sorted(by_interval.items())],
        "min_avg_latency": min(number(r, "avg_latency_ms") for r in rows),
        "max_avg_latency": max(number(r, "avg_latency_ms") for r in rows),
        "max_latency": max(number(r, "max_latency_ms") for r in rows),
        "max_sim_memory": max(number(r, "simulator_memory_max_mb") for r in rows),
        "max_broker_memory": max(number(r, "broker_memory_max_mb") for r in rows),
        "max_broker_cpu": max(number(r, "broker_cpu_max_percent") for r in rows),
        "max_loss": max(number(r, "loss_percent") for r in rows),
        "speedup_example": {
            "baseline": speedup_baseline,
            "peak": speedup_peak,
            "speedup": measured_speedup,
        },
    }


def make_charts(summary):
    CHARTS.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")
    paths = []

    sensors = [x[0] for x in summary["by_sensors"]]
    throughput = [x[1] for x in summary["by_sensors"]]
    latency = [x[2] for x in summary["by_sensors"]]
    fig, ax = plt.subplots(figsize=(7.3, 3.6), dpi=180)
    ax.plot(sensors, throughput, "o-", color="#236B8E", linewidth=2.3)
    ax.set_xlabel("Número de sensores")
    ax.set_ylabel("Throughput promedio (mensajes/s)")
    ax.set_title("Throughput promedio según escala de simulación")
    ax.ticklabel_format(style="plain", axis="x")
    fig.tight_layout()
    path = CHARTS / "throughput_por_sensores.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    paths.append(path)

    fig, ax = plt.subplots(figsize=(7.3, 3.6), dpi=180)
    ax.plot(sensors, latency, "o-", color="#B05A3C", linewidth=2.3)
    ax.set_xlabel("Número de sensores")
    ax.set_ylabel("Latencia promedio (ms)")
    ax.set_title("Latencia promedio según escala de simulación")
    ax.ticklabel_format(style="plain", axis="x")
    fig.tight_layout()
    path = CHARTS / "latencia_por_sensores.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    paths.append(path)

    intervals = [x[0] for x in summary["by_interval"]]
    values = [x[1] for x in summary["by_interval"]]
    fig, ax = plt.subplots(figsize=(7.3, 3.6), dpi=180)
    ax.bar([str(x) for x in intervals], values, color=["#236B8E", "#2A9D8F", "#76A5AF"])
    ax.set_xlabel("Intervalo de publicación (s)")
    ax.set_ylabel("Throughput promedio (mensajes/s)")
    ax.set_title("Efecto del intervalo configurado sobre el throughput")
    fig.tight_layout()
    path = CHARTS / "throughput_por_intervalo.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    paths.append(path)
    return paths


def styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("Title", parent=base["Title"], fontName=FONT_BOLD, fontSize=24, leading=29, alignment=TA_CENTER, textColor=NAVY, spaceAfter=18),
        "subtitle": ParagraphStyle("Subtitle", parent=base["Normal"], fontName=FONT, fontSize=12, leading=16, alignment=TA_CENTER, textColor=MUTED),
        "h1": ParagraphStyle("H1", parent=base["Heading1"], fontName=FONT_BOLD, fontSize=15, leading=19, textColor=NAVY, spaceBefore=14, spaceAfter=8, keepWithNext=True),
        "h2": ParagraphStyle("H2", parent=base["Heading2"], fontName=FONT_BOLD, fontSize=12, leading=15, textColor=BLUE, spaceBefore=10, spaceAfter=5, keepWithNext=True),
        "body": ParagraphStyle("Body", parent=base["BodyText"], fontName=FONT, fontSize=10.2, leading=14.2, alignment=TA_JUSTIFY, textColor=INK, spaceAfter=7),
        "small": ParagraphStyle("Small", parent=base["BodyText"], fontName=FONT, fontSize=8.4, leading=10.5, textColor=MUTED, spaceAfter=4),
        "caption": ParagraphStyle("Caption", parent=base["BodyText"], fontName=FONT, fontSize=8.5, leading=10.5, alignment=TA_CENTER, textColor=MUTED, spaceAfter=8),
        "code": ParagraphStyle("Code", parent=base["Code"], fontName="Courier", fontSize=7.6, leading=9.5, textColor=INK, leftIndent=7, rightIndent=7, borderColor=GRID, borderWidth=.5, borderPadding=7, backColor=PALE, spaceBefore=4, spaceAfter=9),
        "toc": ParagraphStyle("TOC", parent=base["BodyText"], fontName=FONT, fontSize=10.5, leading=15, textColor=INK, leftIndent=8, spaceAfter=3),
    }


def P(text, st=None):
    if st is None:
        st = styles()
    return Paragraph(text, st["body"])


def H1(text, st):
    return Paragraph(text, st["h1"])


def H2(text, st):
    return Paragraph(text, st["h2"])


def bullets(items, st):
    return [Paragraph("• " + item, st["body"]) for item in items]


def code(text, st):
    return Preformatted(text.strip(), st["code"])


def academic_table(rows, widths, font_size=8.6):
    cell = ParagraphStyle("cell", fontName=FONT, fontSize=font_size, leading=font_size + 2, textColor=INK)
    head = ParagraphStyle("head", parent=cell, fontName=FONT_BOLD, textColor=colors.white)
    wrapped = []
    for ri, row in enumerate(rows):
        wrapped.append([Paragraph(escape(str(value)).replace("\n", "<br/>"), head if ri == 0 else cell) for value in row])
    table = Table(wrapped, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), .35, GRID),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
    ]))
    return table


def header_footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setStrokeColor(GRID)
    canvas.line(doc.leftMargin, h - 1.35 * cm, w - doc.rightMargin, h - 1.35 * cm)
    canvas.setFont(FONT, 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin, h - 1.08 * cm, "UNMSM — Ingeniería de Software — NexaGrid IoT")
    canvas.drawRightString(w - doc.rightMargin, .85 * cm, f"Página {doc.page}")
    canvas.restoreState()


def add_section_break(story):
    story.append(Spacer(1, 4))


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = read_rows()
    summary = summarize(rows)
    chart_paths = make_charts(summary)
    st = styles()
    doc = SimpleDocTemplate(
        str(PDF), pagesize=A4, rightMargin=2.2 * cm, leftMargin=2.5 * cm,
        topMargin=1.8 * cm, bottomMargin=1.7 * cm,
        title="Informe académico: NexaGrid IoT",
        author="Equipo de desarrollo NexaGrid IoT",
        subject="Producto de software para simulación IoT paralela y concurrente",
    )
    story = []

    story += [Spacer(1, 1.5 * cm),
              Paragraph("UNIVERSIDAD NACIONAL MAYOR DE SAN MARCOS", st["subtitle"]),
              Paragraph("Facultad de Ingeniería de Sistemas e Informática", st["subtitle"]),
              Paragraph("Escuela Profesional de Ingeniería de Software", st["subtitle"]),
              Spacer(1, 1.25 * cm), Paragraph("INFORME ACADÉMICO", st["subtitle"]), Spacer(1, .35 * cm),
              Paragraph("NexaGrid IoT", st["title"]),
              Paragraph("Plataforma de simulación paralela y concurrente de sensores para ciudades inteligentes", st["subtitle"]),
              Spacer(1, 1.25 * cm)]
    cover = [["Naturaleza", "Producto de software implementado y validado experimentalmente"],
             ["Área", "Computación paralela, sistemas concurrentes e Internet de las cosas"],
             ["Tecnologías", "C++, MPI, OpenMP, MQTT, Eclipse Mosquitto, Python y PySide6"],
             ["Capacidad validada", "Simulación y observación de hasta 100 000 sensores virtuales"],
             ["Fecha", date.today().strftime("%d/%m/%Y")]]
    story.append(academic_table(cover, [3.4 * cm, 11.4 * cm], 9.4))
    story += [Spacer(1, 1.3 * cm), Paragraph("Informe integral sustentado en el producto ejecutable, el código fuente y 216 ejecuciones experimentales registradas.", st["subtitle"]), PageBreak()]

    story += [H1("Resumen", st), P(
        "NexaGrid IoT es un producto de software terminado para simular, transmitir y visualizar la actividad de sensores ambientales en una ciudad inteligente. "
        "La solución distribuye el espacio de sensores entre procesos mediante Message Passing Interface (MPI) y subdivide la carga local entre hilos mediante OpenMP. "
        "Cada hilo mantiene un cliente MQTT que publica mediciones sintéticas de temperatura y humedad hacia un broker Eclipse Mosquitto; una interfaz gráfica en Python consume los mensajes y muestra actividad, throughput, latencia y uso de recursos. "
        f"La validación comprende {summary['count']} configuraciones exitosas con 10 000, 50 000 y 100 000 sensores, 1 a 8 procesos, 1 a 32 hilos e intervalos de 5, 10 y 15 segundos. En el conjunto registrado no se observó pérdida de mensajes en el entorno local. "
        "El análisis evidencia que la tasa nominal está determinada principalmente por el número de sensores y el intervalo de publicación, mientras que procesos e hilos aportan capacidad de ejecución hasta alcanzar límites del broker, del sistema operativo o del patrón periódico de carga. La principal contribución es una arquitectura reproducible que integra paralelismo distribuido, memoria compartida y mensajería asíncrona en un mismo caso de estudio.", st),
        Paragraph("<b>Palabras clave:</b> programación paralela, concurrencia, MPI, OpenMP, MQTT, IoT, escalabilidad, ciudad inteligente.", st["body"]),
        H1("Abstract", st), P(
        "This report describes the design, implementation, and evaluation of a hybrid platform for simulating environmental sensors in a smart-city scenario. MPI distributes virtual sensors among processes, while OpenMP partitions each process workload among threads. Each thread owns an MQTT client that publishes synthetic temperature and humidity measurements to an Eclipse Mosquitto broker. A Python dashboard subscribes to all zones and displays activity, throughput, latency, and resource usage. The experimental matrix contains 216 successful runs and evaluates 10,000 to 100,000 sensors, 1 to 8 processes, 1 to 32 threads, and publication intervals of 5, 10, and 15 seconds. The recorded dataset reports zero message loss. Results show that the configured publication rate dominates nominal throughput, whereas parallel resources provide execution capacity until communication, broker, operating-system, or workload-rate limits prevail.", st),
        Paragraph("<b>Keywords:</b> parallel programming, concurrency, MPI, OpenMP, MQTT, Internet of Things, scalability.", st["body"]), PageBreak()]

    contents = ["1. Introducción", "2. Problema y respuesta implementada", "3. Propósito, requisitos y calidad", "4. Fundamentos teóricos", "5. Arquitectura de la solución", "6. Diseño e implementación", "7. Concurrencia y seguridad", "8. Metodología de validación", "9. Resultados", "10. Discusión", "11. Limitaciones y evolución", "12. Conclusiones", "Referencias", "Anexos técnicos"]
    story.append(H1("Contenido", st))
    story.extend(Paragraph(item, st["toc"]) for item in contents)
    story.append(PageBreak())

    story += [H1("1. Introducción", st), P(
        "Las aplicaciones de Internet de las cosas producen flujos continuos de eventos provenientes de numerosos dispositivos. Reproducir ese comportamiento con sensores físicos resulta costoso y poco flexible; una simulación permite controlar la escala, la frecuencia de envío y la topología de comunicación. Sin embargo, cuando la cantidad de entidades alcanza decenas o cientos de miles, una implementación estrictamente secuencial enfrenta límites de tiempo de cómputo, administración de conexiones y capacidad de publicación."),
        P("NexaGrid IoT resuelve este escenario mediante un modelo híbrido. MPI representa el nivel de procesos y distribuye subconjuntos independientes de sensores. OpenMP explota el paralelismo de memoria compartida dentro de cada proceso. MQTT desacopla productores y consumidores mediante publicación/suscripción, y el dashboard funciona como consumidor concurrente y herramienta de observación. El producto integra reparto de carga, sincronización, comunicación y análisis de rendimiento en una solución cohesionada."),
        H1("2. Problema y respuesta implementada", st), P(
        "Se requiere simular una población masiva de sensores ambientales que publique periódicamente datos identificables y visualizables en tiempo real. El sistema debe conservar unicidad de identificadores, repartir equitativamente el trabajo, evitar condiciones de carrera, coordinar procesos independientes y registrar métricas suficientes para evaluar su comportamiento."),
        H2("2.1 Respuesta de ingeniería", st), P("La respuesta construida combina una arquitectura híbrida MPI/OpenMP, mensajería MQTT y una interfaz de observación desacoplada. La plataforma genera y transmite concurrentemente hasta 100 000 lecturas identificables por ciclo, mantiene trazabilidad por proceso e hilo y permite variar escala, frecuencia y recursos paralelos sin recompilar el núcleo."),
        H2("2.2 Alcance funcional", st), P("El producto cubre generación de temperatura y humedad, ubicación estable de sensores, publicación por zonas, recepción en tiempo real, representación de actividad, cálculo de throughput y latencia, automatización de experimentos y persistencia de resultados. No pretende reemplazar una red física ni modelar fenómenos climatológicos complejos.")]

    story += [H1("3. Propósito, requisitos y calidad", st), H2("3.1 Propósito general", st), P("Proporcionar una plataforma de simulación IoT que integre MPI, OpenMP y MQTT para producir, transmitir, observar y evaluar concurrentemente mediciones ambientales a gran escala."), H2("3.2 Capacidades verificables", st)]
    story += bullets([
        "Distribuir de forma balanceada la población de sensores entre procesos MPI.",
        "Paralelizar la generación y publicación local mediante hilos OpenMP.",
        "Representar cada lectura mediante un mensaje JSON trazable por sensor, proceso, hilo y zona.",
        "Implementar comunicación desacoplada con MQTT y un broker Mosquitto.",
        "Construir un dashboard concurrente para observar actividad, throughput y latencia.",
        "Medir rendimiento, pérdida y recursos en una matriz sistemática de configuraciones.",
        "Analizar límites de escalabilidad y proponer mejoras técnicamente justificadas.",
    ], st)
    story += [H2("3.3 Requisitos funcionales", st)]
    story += bullets([
        "RF-01: configurar cantidad de sensores, procesos, hilos, intervalo y duración.",
        "RF-02: asignar cada sensor a un único proceso y a un único hilo de ejecución.",
        "RF-03: generar lecturas JSON trazables con identidad, coordenadas, medición y marca temporal.",
        "RF-04: publicar lecturas en tópicos MQTT organizados por zona.",
        "RF-05: visualizar sensores conocidos, sensores activos, mensajes por segundo y latencia.",
        "RF-06: registrar resultados experimentales reproducibles en formato CSV.",
    ], st)
    story += [H2("3.4 Atributos de calidad", st), academic_table([
        ["Atributo", "Decisión incorporada"],
        ["Rendimiento", "Partición híbrida MPI/OpenMP y clientes MQTT por hilo"],
        ["Escalabilidad", "Parámetros de carga y matriz de hasta 100 000 sensores"],
        ["Modificabilidad", "Separación entre simulador, broker, dashboard y scripts"],
        ["Observabilidad", "Métricas de mensajes, latencia, pérdida, CPU y memoria"],
        ["Confiabilidad", "Rangos sin solapamiento, contadores atómicos y liberación de recursos"],
        ["Usabilidad", "Dashboard en tiempo real y comandos de ejecución parametrizados"],
    ], [4.2 * cm, 12.0 * cm])]

    story += [H1("4. Fundamentos teóricos", st), H2("4.1 Paralelismo y concurrencia", st), P(
        "La concurrencia describe la coexistencia de actividades cuyo progreso se solapa; el paralelismo implica ejecución simultánea efectiva. En este sistema existen ambos fenómenos: los hilos OpenMP generan publicaciones en paralelo, los procesos MPI avanzan independientemente y los bucles de red MQTT operan concurrentemente con la lógica principal. La distinción es importante porque una aplicación puede ser concurrente sin lograr aceleración si espera por entrada/salida o por un servicio compartido."),
        H2("4.2 MPI y memoria distribuida", st), P(
        "MPI define una interfaz estandarizada para programas de paso de mensajes. Cada proceso posee su propio espacio de memoria y un identificador denominado rank. En la solución se consultan el rank y el tamaño del comunicador global; al finalizar, MPI_Reduce agrega los contadores locales en el proceso raíz. La independencia de memoria reduce carreras entre procesos, pero exige coordinación explícita."),
        H2("4.3 OpenMP y memoria compartida", st), P(
        "OpenMP expresa paralelismo mediante directivas de compilación y una biblioteca de ejecución. La región parallel crea un equipo de hilos por proceso. Cada hilo obtiene un rango disjunto de sensores, su generador pseudoaleatorio y su cliente MQTT. Los contadores del proceso permanecen compartidos y se protegen con operaciones atómicas."),
        H2("4.4 MQTT", st), P(
        "MQTT es un protocolo cliente-servidor de publicación/suscripción. Los productores publican en tópicos, el broker enruta los mensajes y los consumidores se suscriben mediante filtros. NexaGrid IoT utiliza tópicos por zona y el comodín smartcity/sensors/#. Esta separación evita acoplar el simulador con el dashboard y permite incorporar consumidores adicionales."),
        H2("4.5 Escalabilidad, speedup y eficiencia", st), P(
        "Sea T1 el tiempo de una configuración base y Tp el tiempo con p unidades paralelas. El speedup clásico es S(p)=T1/Tp y la eficiencia E(p)=S(p)/p. Cuando la carga tiene una tasa fija, también puede compararse throughput, pero esa razón sólo representa aceleración si todas las configuraciones realizan trabajo equivalente sin estar limitadas deliberadamente por temporización. La ley de Amdahl advierte que la fracción serial y las sobrecargas acotan la aceleración alcanzable.")]

    story += [PageBreak(), H1("5. Arquitectura de la solución", st), code(
        "Sensores virtuales\n"
        "  -> procesos MPI (partición global)\n"
        "     -> hilos OpenMP (partición local)\n"
        "        -> clientes libmosquitto\n"
        "           -> broker Eclipse Mosquitto\n"
        "              -> dashboard Python / contador experimental", st),
        P("La arquitectura posee tres planos. El plano de generación está escrito en C++ y combina MPI con OpenMP. El plano de mensajería está constituido por clientes MQTT y el broker. El plano de observación está implementado en Python mediante Paho MQTT, PySide6 y PyQtGraph. Los scripts de experimentación automatizan ejecuciones, muestrean procesos con psutil y almacenan resultados en CSV."),
        H2("5.1 Responsabilidades por componente", st), academic_table([
            ["Componente", "Responsabilidad", "Tecnología"],
            ["Simulador", "Particionar sensores, generar lecturas y publicar mensajes", "C++, MPI, OpenMP, libmosquitto"],
            ["Broker", "Recibir, clasificar y reenviar publicaciones", "Eclipse Mosquitto"],
            ["Dashboard", "Consumir eventos, calcular métricas y visualizar la ciudad", "Python, Paho MQTT, PySide6, PyQtGraph"],
            ["Banco de pruebas", "Ejecutar configuraciones y registrar métricas", "Python, PowerShell, psutil"],
        ], [3.0 * cm, 8.7 * cm, 4.5 * cm]),
        H2("5.2 Flujo de ejecución", st)]
    story += bullets([
        "MPI inicializa el comunicador y asigna un rank a cada proceso.",
        "Cada proceso calcula un intervalo contiguo y balanceado de sensores.",
        "OpenMP crea el número configurado de hilos y divide el intervalo local.",
        "Cada hilo conecta un cliente MQTT, genera lecturas JSON y publica por zona.",
        "El dashboard y el contador experimental reciben publicaciones de todas las zonas.",
        "MPI_Reduce suma los mensajes enviados y el proceso raíz informa el throughput.",
    ], st)

    story += [H1("6. Diseño e implementación", st), H2("6.1 Configuración", st), academic_table([
        ["Parámetro", "Función", "Valor inicial"], ["--sensors", "Población virtual total", "10 000"],
        ["--threads", "Hilos OpenMP por proceso", "4"], ["--interval", "Periodo entre lotes", "5 s"],
        ["--duration", "Duración de la corrida", "60 s"], ["--broker / --port", "Destino MQTT", "127.0.0.1:1883"],
        ["--topic-prefix", "Prefijo jerárquico", "smartcity/sensors"], ["--qos", "Nivel de servicio", "0"],
    ], [3.2 * cm, 9.0 * cm, 4.0 * cm]),
        H2("6.2 Partición balanceada", st), P(
        "Para N sensores y P procesos se define base=floor(N/P) y extra=N mod P. Cada rank menor que extra recibe un elemento adicional. El inicio local se calcula como rank·base+min(rank,extra). El mismo patrón se repite para repartir la carga local entre hilos. Así se cubre exactamente el intervalo [0,N) sin solapamientos ni omisiones."),
        code("base = N / P\nextra = N % P\nlocal_count = base + (rank < extra ? 1 : 0)\nlocal_start = rank * base + min(rank, extra)", st),
        P("Ejemplo: con 10 003 sensores y cuatro procesos, los ranks 0, 1 y 2 reciben 2 501 sensores, mientras el rank 3 recibe 2 500. La diferencia máxima es uno."),
        H2("6.3 Modelo del sensor", st), P(
        "Un sensor es una entidad virtual y no un hilo. Posee identificador estable, coordenadas derivadas de una función hash y mediciones aleatorias de temperatura entre 18 y 34 °C y humedad entre 35 y 85 %. Esta decisión evita crear decenas de miles de hilos o conexiones, reduce memoria y conserva independencia lógica."),
        code('{"sensor_id":"sensor_000123","x":245,"y":180,\n "temperature":24.70,"humidity":61.30,\n "timestamp":1717450000,"published_ms":1717450000123,\n "rank":0,"thread":2,"zone":0}', st),
        H2("6.4 Publicación MQTT", st), P(
        "Cada hilo crea un cliente con identificador mpi_<rank>_thread_<tid>, inicia el bucle de red de libmosquitto y publica todos los sensores de su intervalo en smartcity/sensors/zone_<rank>. La unidad física de conexión es el hilo; por tanto, el número estimado de clientes es P×T y no N. Al terminar se detiene el bucle, se desconecta y libera el cliente."),
        H2("6.5 Dashboard", st), P(
        "El receptor MQTT se ejecuta mediante el bucle interno de Paho y emite señales de Qt. La interfaz conserva una cola temporal para mensajes del último segundo, una ventana de 2 000 latencias y diccionarios de posiciones y expiración. Un sensor se considera activo durante tres segundos después de su última lectura. El hilo de interfaz únicamente actualiza componentes gráficos, evitando acceso directo desde callbacks de red.")]

    story += [H1("7. Concurrencia y seguridad", st), academic_table([
        ["Recurso", "Riesgo", "Mecanismo aplicado"],
        ["Contador local_sent", "Actualizaciones perdidas entre hilos", "std::atomic<long long>"],
        ["Salida de error", "Líneas intercaladas", "Sección omp critical"],
        ["Generador aleatorio", "Estado compartido y carrera", "Instancia privada por hilo"],
        ["Cliente MQTT", "Uso simultáneo no controlado", "Cliente independiente por hilo"],
        ["Sensores", "Duplicación u omisión", "Rangos disjuntos calculados"],
        ["Métricas Python", "Escritura/lectura concurrente", "Señales Qt y lock en el contador"],
    ], [3.2 * cm, 6.2 * cm, 6.8 * cm]),
        P("No se requiere una barrera explícita dentro del ciclo porque los intervalos de sensores son independientes. Existe una sincronización implícita al final de la región parallel, después de la cual MPI_Reduce puede operar sobre el contador local consolidado. La propiedad de recursos por hilo disminuye la sección crítica y favorece el progreso concurrente."),
        H2("7.1 Posibles fallos controlados", st)]
    story += bullets([
        "Un cliente MQTT que no puede crearse o conectarse informa el error y libera sus recursos.",
        "Los argumentos incompletos provocan MPI_Abort para evitar procesos huérfanos con configuraciones divergentes.",
        "El dashboard descarta mensajes JSON inválidos sin detener la interfaz.",
        "La latencia se limita inferiormente a cero ante pequeñas diferencias de reloj local.",
    ], st)

    story += [PageBreak(), H1("8. Metodología de validación", st), P(
        "Se aplicó un diseño factorial sobre tres niveles de sensores (10 000, 50 000 y 100 000), cuatro cantidades de procesos (1, 2, 4 y 8), seis cantidades de hilos por proceso (1, 2, 4, 8, 16 y 32) y tres intervalos de publicación (5, 10 y 15 s). El producto 3×4×6×3 produce 216 configuraciones, todas registradas con estado correcto."),
        academic_table([
            ["Variable", "Niveles"], ["Sensores", "10 000; 50 000; 100 000"],
            ["Procesos MPI", "1; 2; 4; 8"], ["Hilos OpenMP", "1; 2; 4; 8; 16; 32"],
            ["Intervalo", "5; 10; 15 segundos"], ["Duración", "20 o 60 segundos según la etapa de la matriz"],
            ["QoS", "0"], ["Entorno", "Broker y simulador en el entorno local de prueba"],
        ], [4.5 * cm, 11.7 * cm]),
        H2("8.1 Métricas", st)]
    story += bullets([
        "Throughput del simulador = mensajes enviados / duración configurada.",
        "Throughput del receptor = mensajes recibidos / duración configurada.",
        "Latencia = instante de recepción − published_ms.",
        "Pérdida (%) = (enviados − recibidos) / enviados × 100.",
        "Clientes MQTT estimados = procesos × hilos.",
        "CPU y memoria se muestrean sobre el árbol de procesos y el broker mediante psutil y, cuando corresponde, Docker.",
    ], st)
    story += [P("La medición de CPU del simulador aparece en cero en el conjunto disponible y, por tanto, se considera una limitación instrumental: no debe interpretarse como ausencia de consumo. En cambio, memoria, latencia, mensajes y métricas del broker sí contienen variación observable."),
        H2("8.2 Validez", st), P(
        "La matriz permite comparar configuraciones del mismo programa, pero no demuestra escalabilidad distribuida entre múltiples máquinas porque las corridas se realizaron en un entorno local. Además, la temporización por lotes fija una tasa teórica N/I; cuando el sistema sostiene esa tasa, añadir recursos no puede aumentar el throughput sin cambiar el trabajo solicitado. Por ello, speedup y eficiencia derivados sólo del throughput deben interpretarse con cautela.")]

    story += [H1("9. Resultados", st), P(
        f"Las {summary['count']} corridas reportan pérdida máxima de {summary['max_loss']:.2f} %. La latencia promedio por configuración se ubicó entre {summary['min_avg_latency']:.2f} y {summary['max_avg_latency']:.2f} ms, con un máximo individual registrado de {summary['max_latency']:.2f} ms. La memoria máxima observada para el simulador fue {summary['max_sim_memory']:.2f} MB y para el broker {summary['max_broker_memory']:.2f} MB; el pico de CPU registrado del broker fue {summary['max_broker_cpu']:.2f} %."),
        H2("9.1 Agregación por escala", st), academic_table([
            ["Sensores", "Throughput prom. (msg/s)", "Latencia prom. (ms)", "Pérdida prom. (%)"],
            *[[f"{s:,}".replace(",", " "), f"{t:,.2f}", f"{l:,.2f}", f"{loss:.4f}"] for s, t, l, loss in summary["by_sensors"]]
        ], [3.0 * cm, 4.8 * cm, 4.5 * cm, 3.9 * cm]),
        Spacer(1, 6), Image(str(chart_paths[0]), width=15.8 * cm, height=7.6 * cm), Paragraph("Figura 1. Throughput promedio agregado por número de sensores.", st["caption"]),
        Image(str(chart_paths[1]), width=15.8 * cm, height=7.6 * cm), Paragraph("Figura 2. Latencia promedio agregada por número de sensores.", st["caption"]),
        H2("9.2 Efecto del intervalo", st), academic_table([
            ["Intervalo (s)", "Throughput prom. (msg/s)", "Latencia prom. (ms)"],
            *[[str(i), f"{t:,.2f}", f"{l:,.2f}"] for i, t, l in summary["by_interval"]]
        ], [4.2 * cm, 6.0 * cm, 6.0 * cm]),
        Spacer(1, 6), Image(str(chart_paths[2]), width=15.8 * cm, height=7.6 * cm), Paragraph("Figura 3. Throughput agregado según el intervalo de publicación.", st["caption"])]

    story += [H1("10. Discusión", st), P(
        "El crecimiento del throughput con el número de sensores no debe confundirse automáticamente con aceleración paralela: el programa envía un lote completo por intervalo, por lo que la demanda nominal aumenta con N. Para 100 000 sensores y 5 s, la tasa solicitada es 20 000 mensajes/s; para 15 s es aproximadamente 6 666,67 mensajes/s. Los datos muestran que la plataforma sostuvo esas tasas en gran parte de la matriz."),
        P(
            "El beneficio de MPI y OpenMP se manifiesta como capacidad para repartir la generación y las conexiones, no como crecimiento indefinido del throughput. "
            "Una vez alcanzada la tasa configurada, más procesos o hilos reducen la eficiencia aritmética porque existe capacidad ociosa y aumenta la sobrecarga. "
            f"En la matriz vigente, el caso de 100 000 sensores a 5 s parte de {summary['speedup_example']['baseline']:,.1f} mensajes/s, "
            f"alcanza {summary['speedup_example']['peak']:,.1f} mensajes/s y obtiene un speedup máximo de {summary['speedup_example']['speedup']:.4f}; "
            "después se estabiliza. En las configuraciones que ya satisfacen la tasa nominal con la base, añadir unidades paralelas no incrementa el throughput y reduce la eficiencia."
        ),
        P("La latencia aumenta con la escala y puede aproximarse a uno o dos segundos en las cargas mayores. Esto es coherente con publicaciones en ráfaga: cada hilo recorre su rango y los últimos mensajes esperan detrás de los primeros. La ausencia de pérdida es favorable, pero el uso de QoS 0 no garantiza entrega bajo fallos de red; únicamente indica que, en el entorno local observado, contador y simulador coincidieron."),
        H2("10.1 Cuellos de botella", st)]
    story += bullets([
        "Broker MQTT: serialización interna, sockets y enrutamiento compartido.",
        "Ráfagas por lote: concentración temporal de N publicaciones al inicio de cada intervalo.",
        "Número de clientes: P×T puede introducir más conexiones que núcleos útiles.",
        "Dashboard: procesar y dibujar cada mensaje puede competir con la recepción.",
        "Sistema local: procesos MPI, broker y consumidor comparten CPU, memoria y pila de red.",
    ], st)

    story += [H1("11. Limitaciones y evolución", st)]
    story += bullets([
        "Las pruebas no aíslan hardware, versiones ni carga externa; se recomienda registrar ficha completa del entorno.",
        "La métrica de CPU del simulador requiere corregir el muestreo y verificar afinidad/procesos hijos.",
        "QoS 0 prioriza baja sobrecarga y no proporciona confirmación de entrega.",
        "No existe sincronización de relojes entre nodos; sería necesaria para despliegues distribuidos.",
        "La generación pseudoaleatoria modela rangos válidos, pero no correlaciones temporales o espaciales reales.",
        "El dashboard conserva estado por sensor; a escalas superiores conviene muestreo, agregación o renderizado por niveles de detalle.",
        "Una evaluación futura debe medir tiempo de cómputo puro, tiempo de publicación, percentiles p50/p95/p99 y energía.",
        "Para estudiar speedup real se propone eliminar el sleep, ejecutar un número fijo de mensajes y comparar tiempos con afinidad controlada.",
        "Para resiliencia se recomienda TLS, autenticación, ACL, persistencia y pruebas con QoS 1.",
    ], st)

    story += [H1("12. Conclusiones", st)]
    story += bullets([
        "La arquitectura integra correctamente los paradigmas de memoria distribuida, memoria compartida y comunicación asíncrona.",
        "La doble partición asegura cobertura completa y balanceada de los sensores con diferencia máxima de una unidad por trabajador.",
        "La propiedad de clientes y generadores por hilo, junto con contadores atómicos, reduce condiciones de carrera y secciones críticas.",
        "Las 216 configuraciones registradas cubren de manera sistemática 10 000 a 100 000 sensores y no presentan pérdida en el entorno local.",
        "El throughput está gobernado principalmente por N/I; añadir paralelismo es útil hasta sostener esa tasa, después aparecen rendimientos decrecientes.",
        "La latencia y los recursos del broker son indicadores más informativos que el throughput cuando la tasa ya está limitada por configuración.",
        "El sistema constituye una plataforma reproducible para estudiar concurrencia, partición, mensajería y escalabilidad IoT, aunque requiere una instrumentación más rigurosa para afirmar eficiencia de hardware.",
    ], st)

    story += [PageBreak(), H1("Referencias", st)]
    refs = [
        "[1] MPI Forum. (2023). MPI: A Message-Passing Interface Standard, Version 4.1. https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report.pdf",
        "[2] OpenMP Architecture Review Board. (2021). OpenMP Application Programming Interface, Version 5.2. https://www.openmp.org/wp-content/uploads/OpenMP-API-Specification-5-2.pdf",
        "[3] OASIS. (2019). MQTT Version 5.0. OASIS Standard. https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html",
        "[4] Eclipse Foundation. Eclipse Mosquitto Documentation. https://mosquitto.org/documentation/",
        "[5] Amdahl, G. M. (1967). Validity of the Single Processor Approach to Achieving Large-Scale Computing Capabilities. AFIPS Conference Proceedings, 30, 483–485.",
        "[6] Gropp, W., Lusk, E., & Skjellum, A. (2014). Using MPI: Portable Parallel Programming with the Message-Passing Interface (3rd ed.). MIT Press.",
        "[7] Chapman, B., Jost, G., & van der Pas, R. (2008). Using OpenMP: Portable Shared Memory Parallel Programming. MIT Press.",
        "[8] NexaGrid IoT. Código fuente src/simulator.cpp, gui/dashboard.py y scripts/run_experiment_metrics.py; conjunto experimental docs/03_ANEXOS_RESULTADOS/experiments.csv.",
    ]
    for ref in refs:
        story.append(Paragraph(ref, st["body"]))

    story += [H1("Anexo A. Estructura del producto", st), code(
        "src/simulator.cpp                 Núcleo MPI/OpenMP/MQTT\n"
        "gui/dashboard.py                  Interfaz y consumidor MQTT\n"
        "config/mosquitto.conf             Configuración del broker\n"
        "docker-compose.yml                Despliegue local del broker\n"
        "scripts/run_experiment_metrics.py Automatización y medición\n"
        "scripts/generate_report.py        Gráficos y speedup/eficiencia\n"
        "docs/03_ANEXOS_RESULTADOS/        Datos y gráficas experimentales", st),
        H1("Anexo B. Reproducción mínima", st), code(
        "docker compose up -d\n"
        "powershell -ExecutionPolicy Bypass -File .\\scripts\\build_windows_msys2.ps1\n"
        "python -m pip install -r requirements.txt\n"
        "python gui\\dashboard.py\n"
        "powershell -ExecutionPolicy Bypass -File .\\scripts\\run_simulation.ps1 `\n"
        "  -Processes 4 -Threads 4 -Sensors 100000 -Interval 5 -Duration 60", st),
        H1("Anexo C. Correspondencia con capacidades técnicas", st), academic_table([
            ["Concepto", "Evidencia en el producto"],
            ["Descomposición de dominio", "Rangos contiguos de sensores por rank e hilo"],
            ["Memoria distribuida", "Procesos MPI con estado independiente"],
            ["Memoria compartida", "Región omp parallel y contador común"],
            ["Sincronización", "Atomic, critical, unión implícita y MPI_Reduce"],
            ["Concurrencia asíncrona", "Bucles MQTT, callbacks y señales Qt"],
            ["Balance de carga", "Reparto base/residuo con diferencia máxima de uno"],
            ["Escalabilidad", "Matriz de procesos, hilos, sensores e intervalos"],
            ["Observabilidad", "Throughput, latencia, pérdida, CPU y memoria"],
        ], [5.0 * cm, 11.2 * cm])]

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(PDF)


if __name__ == "__main__":
    build()
