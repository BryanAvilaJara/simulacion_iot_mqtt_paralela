import csv
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs" / "03_ANEXOS_RESULTADOS" / "experiments.csv"
OUTPUT = ROOT / "docs" / "02_PRESENTACION" / "PRESENTACION_NEXAGRID_IOT.pptx"

NAVY = RGBColor(9, 22, 34)
TEAL = RGBColor(0, 128, 128)
GREEN = RGBColor(0, 166, 118)
GRAY = RGBColor(90, 100, 110)
LIGHT = RGBColor(245, 248, 250)
WHITE = RGBColor(255, 255, 255)


def read_results():
    with RESULTS.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def add_title(slide, text, top=0.35):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(top), Inches(12.2), Inches(0.55))
    frame = box.text_frame
    frame.clear()
    p = frame.paragraphs[0]
    p.text = text
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = NAVY
    return box


def add_body(slide, lines, left=0.7, top=1.25, width=12.0, height=4.8, size=18):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.clear()
    for index, line in enumerate(lines):
        p = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        p.text = line
        p.font.size = Pt(size)
        p.font.color.rgb = NAVY
        p.space_after = Pt(7)
    return box


def add_metric(slide, label, value, left, top, color=TEAL):
    shape = slide.shapes.add_shape(
        1,
        Inches(left),
        Inches(top),
        Inches(2.75),
        Inches(1.15),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = LIGHT
    shape.line.color.rgb = RGBColor(210, 218, 224)
    tf = shape.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.text = value
    p.font.size = Pt(23)
    p.font.bold = True
    p.font.color.rgb = color
    p.alignment = PP_ALIGN.CENTER
    q = tf.add_paragraph()
    q.text = label
    q.font.size = Pt(11)
    q.font.color.rgb = GRAY
    q.alignment = PP_ALIGN.CENTER


def add_footer(slide, index):
    box = slide.shapes.add_textbox(Inches(11.8), Inches(7.05), Inches(1.0), Inches(0.25))
    p = box.text_frame.paragraphs[0]
    p.text = str(index)
    p.font.size = Pt(10)
    p.font.color.rgb = GRAY
    p.alignment = PP_ALIGN.RIGHT


def blank(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = WHITE
    return slide


def add_table(slide, headers, rows, left, top, width, height):
    table_shape = slide.shapes.add_table(
        len(rows) + 1,
        len(headers),
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    table = table_shape.table
    for col, header in enumerate(headers):
        cell = table.cell(0, col)
        cell.text = header
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.text_frame.paragraphs[0].font.color.rgb = WHITE
        cell.text_frame.paragraphs[0].font.bold = True
        cell.text_frame.paragraphs[0].font.size = Pt(10)
    for row_index, row in enumerate(rows, start=1):
        for col, value in enumerate(row):
            cell = table.cell(row_index, col)
            cell.text = value
            cell.text_frame.paragraphs[0].font.size = Pt(9)
            cell.text_frame.paragraphs[0].font.color.rgb = NAVY
    return table_shape


def add_throughput_chart(slide, results):
    by_sensors = {}
    for row in results:
        sensors = int(float(row["sensors"]))
        throughput = float(row["simulator_throughput_msgs_s"])
        by_sensors.setdefault(sensors, []).append(throughput)
    categories = sorted(by_sensors)
    values = [sum(by_sensors[item]) / len(by_sensors[item]) for item in categories]
    chart_data = CategoryChartData()
    chart_data.categories = [str(item) for item in categories]
    chart_data.add_series("msgs/s", values)
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED,
        Inches(6.55),
        Inches(1.3),
        Inches(5.9),
        Inches(4.3),
        chart_data,
    ).chart
    chart.has_legend = False
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.tick_labels.font.size = Pt(10)
    chart.category_axis.tick_labels.font.size = Pt(10)


def coverage_summary(results):
    return {
        "processes": sorted({int(float(row["processes"])) for row in results}),
        "threads": sorted({int(float(row["threads"])) for row in results}),
        "sensors": sorted({int(float(row["sensors"])) for row in results}),
        "intervals": sorted({int(float(row["interval_seconds"])) for row in results}),
        "runs": len(results),
        "loss_max": max(float(row["loss_percent"]) for row in results) if results else 0.0,
    }


def representative_rows(results):
    wanted = []
    seen = set()
    for row in results:
        key = (row["sensors"], row["processes"], row["threads"], row["interval_seconds"])
        if key in seen:
            continue
        sensors = int(float(row["sensors"]))
        processes = int(float(row["processes"]))
        threads = int(float(row["threads"]))
        interval = int(float(row["interval_seconds"]))
        if (
            sensors in {10000, 50000, 100000}
            and processes in {1, 4, 8}
            and threads in {1, 8, 32}
            and interval in {5, 15}
        ):
            wanted.append(row)
            seen.add(key)
        if len(wanted) >= 8:
            break
    return wanted or results[-8:]


def main():
    results = read_results()
    coverage = coverage_summary(results)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide = blank(prs)
    title = slide.shapes.add_textbox(Inches(0.8), Inches(1.7), Inches(11.8), Inches(1.1))
    p = title.text_frame.paragraphs[0]
    p.text = "NexaGrid IoT"
    p.font.size = Pt(36)
    p.font.bold = True
    p.font.color.rgb = NAVY
    sub = slide.shapes.add_textbox(Inches(0.85), Inches(3.05), Inches(10.8), Inches(0.7))
    q = sub.text_frame.paragraphs[0]
    q.text = "Ciudad inteligente con MPI, OpenMP, Mosquitto y visualizacion en tiempo real"
    q.font.size = Pt(20)
    q.font.color.rgb = GRAY
    add_metric(slide, "sensores validados", "100 000", 0.85, 4.35, GREEN)
    add_metric(slide, "perdida medida", "0.00%", 3.9, 4.35, GREEN)
    add_metric(slide, "throughput max.", "20 000 msgs/s", 6.95, 4.35, TEAL)
    add_footer(slide, 1)

    slide = blank(prs)
    add_title(slide, "El reto es simular muchos sensores sin crear un hilo por sensor")
    add_body(slide, [
        "NexaGrid IoT representa una red masiva de sensores de temperatura y humedad.",
        "El sistema debe escalar desde 10 000 hasta 100 000 sensores.",
        "Cada sensor virtual publica mediciones por MQTT hacia un broker.",
        "La actividad debe verse en tiempo real en una interfaz grafica.",
    ])
    add_footer(slide, 2)

    slide = blank(prs)
    add_title(slide, "La arquitectura separa generacion, comunicacion y visualizacion")
    add_body(slide, [
        "C++ genera los sensores virtuales y sus mediciones.",
        "MPI divide la ciudad entre procesos o zonas.",
        "OpenMP divide los sensores de cada proceso entre hilos.",
        "Mosquitto recibe y distribuye los mensajes MQTT.",
        "Python con PySide6 muestra los sensores y las metricas en tiempo real.",
    ])
    add_footer(slide, 3)

    slide = blank(prs)
    add_title(slide, "MPI y OpenMP distribuyen la carga de forma jerarquica")
    add_body(slide, [
        "Cada rank MPI recibe un rango de sensores.",
        "Cada hilo OpenMP administra un subconjunto local.",
        "Cada hilo mantiene un cliente MQTT.",
        "Clientes MQTT estimados = procesos MPI x hilos.",
        "Esto evita crear una conexion o hilo real por cada sensor virtual.",
    ])
    add_footer(slide, 4)

    slide = blank(prs)
    add_title(slide, "El dashboard muestra actividad y rendimiento en vivo")
    add_body(slide, [
        "Cada punto representa un sensor ubicado por coordenadas x,y.",
        "El punto cambia a verde cuando el sensor transmite.",
        "Luego vuelve a gris si no recibe mensajes recientes.",
        "La interfaz muestra mensajes por segundo, latencia, CPU, memoria y estado MQTT.",
    ])
    add_footer(slide, 5)

    slide = blank(prs)
    add_title(slide, "Las pruebas reales cubren carga, paralelismo e intervalos")
    add_body(slide, [
        f"Corridas registradas: {coverage['runs']}",
        "Procesos MPI: " + ", ".join(str(item) for item in coverage["processes"]),
        "Hilos OpenMP: " + ", ".join(str(item) for item in coverage["threads"]),
        "Sensores: " + ", ".join(str(item) for item in coverage["sensors"]),
        "Intervalos: " + ", ".join(str(item) for item in coverage["intervals"]),
        f"Perdida maxima observada: {coverage['loss_max']:.2f}%",
    ], left=0.7, top=1.15, width=5.0, height=4.7, size=16)
    table_rows = []
    for row in representative_rows(results):
        table_rows.append([
            row["sensors"],
            row["processes"],
            row["threads"],
            row["interval_seconds"],
            row["sent_messages"],
            row["received_messages"],
            row["loss_percent"],
        ])
    add_table(
        slide,
        ["Sensores", "MPI", "Hilos", "Int.", "Env.", "Rec.", "Perdida"],
        table_rows,
        6.0,
        1.25,
        6.85,
        4.35,
    )
    add_footer(slide, 6)

    slide = blank(prs)
    add_title(slide, "El throughput crece con la cantidad de sensores publicados")
    add_body(slide, [
        "Las mediciones reales muestran 0% de perdida en las corridas registradas.",
        "Con intervalo de 5 segundos, 100 000 sensores alcanzaron 20 000 mensajes por segundo.",
        "La latencia promedio aumento con la carga, lo que muestra el costo de procesar mas mensajes.",
    ], left=0.7, top=1.35, width=5.35, height=3.8, size=17)
    add_throughput_chart(slide, results)
    add_footer(slide, 7)

    slide = blank(prs)
    add_title(slide, "Las métricas operativas quedan registradas en archivos reproducibles")
    add_body(slide, [
        "docs/03_ANEXOS_RESULTADOS/experiments.csv registra enviados, recibidos, perdida, latencia y recursos.",
        "docs/03_ANEXOS_RESULTADOS/speedup_efficiency.csv calcula speedup y eficiencia.",
        "docs/03_ANEXOS_RESULTADOS contiene las graficas de throughput, latencia y perdida.",
        "scripts/run_experiment_metrics.py permite repetir la matriz completa de validación.",
    ])
    add_footer(slide, 8)

    slide = blank(prs)
    add_title(slide, "La operación valida el flujo completo de extremo a extremo")
    add_body(slide, [
        "1. Levantar Mosquitto con Docker Compose.",
        "2. Abrir el dashboard Python.",
        "3. Ejecutar el simulador con MPI y OpenMP.",
        "4. Observar puntos verdes y metricas cambiando.",
        "5. Mostrar resultados experimentales y graficas generadas.",
    ])
    add_footer(slide, 9)

    slide = blank(prs)
    add_title(slide, "Resultado consolidado")
    add_body(slide, [
        "NexaGrid IoT integra MPI, OpenMP, MQTT y visualización gráfica en una arquitectura operativa.",
        "La simulacion escala hasta 100 000 sensores en las pruebas reales registradas.",
        "La evidencia experimental ya incluye throughput, latencia, perdida, recursos y clientes MQTT.",
        "La matriz completa puede repetirse con el runner incluido en el producto.",
    ])
    add_footer(slide, 10)

    prs.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
