from pathlib import Path
import csv

from pptx import Presentation
from pptx.chart.data import ChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "presentation" / "demostracion_plataforma_iot_mqtt.pptx"
CSV = ROOT / "results" / "experiments.csv"

BG = RGBColor(5, 13, 25)
PANEL = RGBColor(14, 29, 47)
PANEL2 = RGBColor(20, 41, 62)
CYAN = RGBColor(27, 211, 225)
BLUE = RGBColor(44, 122, 255)
GREEN = RGBColor(47, 220, 151)
WHITE = RGBColor(244, 249, 255)
MUTED = RGBColor(158, 177, 196)
GRID = RGBColor(40, 64, 84)
ORANGE = RGBColor(255, 178, 76)


def rect(slide, x, y, w, h, color, radius=False, line=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                                 Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = color
    shp.line.color.rgb = line or color
    if radius:
        try: shp.adjustments[0] = 0.12
        except Exception: pass
    return shp


def text(slide, value, x, y, w, h, size=20, color=WHITE, bold=False,
         align=PP_ALIGN.LEFT, font="Aptos", valign=MSO_ANCHOR.MIDDLE):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.clear(); tf.word_wrap = True; tf.vertical_anchor = valign
    p = tf.paragraphs[0]; p.text = value; p.alignment = align
    p.font.name = font; p.font.size = Pt(size); p.font.bold = bold; p.font.color.rgb = color
    return box


def base(prs, title, kicker, number):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
    rect(s, 0, 0, 0.10, 7.5, CYAN)
    text(s, kicker.upper(), .55, .28, 7.0, .3, 10, CYAN, True)
    text(s, title, .55, .63, 12.0, .62, 27, WHITE, True)
    text(s, f"NEXAGRID IOT   •   {number:02d}", 10.10, 7.12, 2.60, .22, 9, MUTED, True, PP_ALIGN.RIGHT)
    return s


def add_note(slide, note):
    tf = slide.notes_slide.notes_text_frame
    tf.text = note


def pill(slide, label, x, y, w, color=CYAN):
    shp = rect(slide, x, y, w, .38, PANEL2, True, color)
    text(slide, label, x, y+.01, w, .32, 10, color, True, PP_ALIGN.CENTER)
    return shp


def metric(slide, value, label, x, y, w=2.55, color=CYAN):
    rect(slide, x, y, w, 1.16, PANEL, True, GRID)
    text(slide, value, x+.15, y+.12, w-.3, .45, 24, color, True)
    text(slide, label, x+.15, y+.61, w-.3, .30, 10, MUTED, True)


def main():
    with CSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
    prs.core_properties.title = "NexaGrid IoT — Demostración funcional"
    prs.core_properties.subject = "Demostración funcional y evidencia de rendimiento"

    # 1 — Portada
    s = prs.slides.add_slide(prs.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
    rect(s, 0, 0, 13.333, .12, CYAN)
    # city/sensor motif
    for i, (x, h) in enumerate([(8.3,2.0),(9.05,3.0),(9.85,2.35),(10.65,3.65),(11.55,2.75),(12.25,4.15)]):
        rect(s, x, 6.65-h, .5, h, PANEL2, False, GRID)
        for wy in range(int(h*2)):
            rect(s, x+.12, 6.42-h+wy*.42, .08, .08, CYAN if (i+wy)%3==0 else BLUE)
    for x,y in [(8.1,1.2),(9.4,2.0),(10.6,1.35),(11.8,2.4),(12.45,1.0)]:
        shp=s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(.12), Inches(.12))
        shp.fill.solid(); shp.fill.fore_color.rgb=GREEN; shp.line.color.rgb=GREEN
    text(s, "NEXAGRID IOT  ·  PROCESAMIENTO PARALELO", .7, .62, 7.0, .35, 11, CYAN, True)
    text(s, "NexaGrid IoT\nSimulación a gran escala", .7, 1.35, 7.8, 1.55, 35, WHITE, True)
    text(s, "MQTT para una ciudad inteligente", .72, 3.08, 6.8, .5, 20, MUTED)
    pill(s, "MPI", .72, 4.15, 1.15, BLUE); pill(s, "OpenMP", 2.02, 4.15, 1.45, CYAN)
    pill(s, "MQTT", 3.62, 4.15, 1.25, GREEN); pill(s, "Python", 5.02, 4.15, 1.35, ORANGE)
    text(s, "DEMOSTRACIÓN FUNCIONAL  ·  EVIDENCIA MEDIBLE", .72, 6.72, 5.8, .28, 10, MUTED, True)
    add_note(s, "0:00–0:45. NexaGrid IoT es una plataforma para simular una red con miles de sensores ambientales, publicar sus datos mediante MQTT y medir el rendimiento bajo distintas configuraciones paralelas. La visualización representa actividad real de la simulación, no una animación aislada.")

    # 2 — Problema
    s = base(prs, "El desafío es la escala", "Problema", 2)
    text(s, "Una ciudad inteligente no tiene diez sensores. Tiene miles publicando al mismo tiempo.", .65, 1.45, 6.2, 1.1, 23, WHITE, True)
    metric(s, "10 000", "sensores · carga inicial", .65, 3.05, 2.5, CYAN)
    metric(s, "50 000", "sensores · carga media", 3.35, 3.05, 2.5, BLUE)
    metric(s, "100 000", "sensores · alcance validado", 6.05, 3.05, 2.75, GREEN)
    rect(s, 9.35, 1.55, 3.25, 4.75, PANEL, True, GRID)
    text(s, "¿Cómo crecer sin crear\nun hilo por sensor?", 9.7, 2.05, 2.55, 1.25, 23, WHITE, True, PP_ALIGN.CENTER)
    text(s, "MPI distribuye", 9.7, 3.72, 2.55, .35, 15, BLUE, True, PP_ALIGN.CENTER)
    text(s, "+", 10.7, 4.13, .55, .35, 21, MUTED, True, PP_ALIGN.CENTER)
    text(s, "OpenMP paraleliza", 9.7, 4.55, 2.55, .35, 15, CYAN, True, PP_ALIGN.CENTER)
    text(s, "Arquitectura híbrida", 9.7, 5.35, 2.55, .35, 12, GREEN, True, PP_ALIGN.CENTER)
    add_note(s, "0:45–2:15. El problema principal es la escala. Una ciudad inteligente puede tener miles de sensores enviando información periódicamente. En un solo proceso y un solo hilo, la carga crece rápidamente. Por eso usamos una arquitectura híbrida: MPI distribuye sensores entre procesos y OpenMP reparte el trabajo dentro de cada proceso.")

    # 3 — Arquitectura
    s = base(prs, "Un flujo completo, de extremo a extremo", "Arquitectura", 3)
    nodes = [("01", "C++", "Genera sensores", BLUE), ("02", "MPI", "Divide por procesos", BLUE),
             ("03", "OpenMP", "Reparte en hilos", CYAN), ("04", "Mosquitto", "Broker MQTT", GREEN),
             ("05", "Dashboard", "Visualiza en Python", ORANGE)]
    xs=[.55,3.05,5.55,8.05,10.55]
    for (n,name,sub,c),x in zip(nodes,xs):
        rect(s,x,2.1,2.15,2.55,PANEL,True,GRID)
        text(s,n,x+.18,2.28,.45,.28,10,c,True)
        text(s,name,x+.18,2.86,1.8,.42,19,WHITE,True)
        text(s,sub,x+.18,3.47,1.78,.58,11,MUTED)
    for x in [2.72,5.22,7.72,10.22]:
        text(s,"›",x,2.95,.3,.45,26,CYAN,True,PP_ALIGN.CENTER)
    text(s, "SIMULACIÓN PARALELA", .65, 5.25, 7.0, .32, 11, CYAN, True)
    text(s, "PUBLICACIÓN MQTT", 8.15, 5.25, 2.1, .32, 11, GREEN, True)
    text(s, "TIEMPO REAL", 10.65, 5.25, 1.9, .32, 11, ORANGE, True)
    add_note(s, "2:15–3:45. El flujo completo es este: el simulador en C++ genera los sensores; MPI divide la carga entre procesos; OpenMP crea hilos que publican mensajes MQTT; Mosquitto recibe los mensajes como broker; y el dashboard en Python se suscribe para visualizarlos en tiempo real.")

    # 4 — Dashboard mockup
    s = base(prs, "El dashboard convierte mensajes en evidencia visible", "Interfaz", 4)
    rect(s,.55,1.45,8.15,4.95,PANEL,True,GRID)
    text(s,"NEXAGRID  /  LIVE MAP",.82,1.68,3.2,.3,11,CYAN,True)
    # scatter field
    pts=[]
    for i in range(70):
        x=.88+((i*37)%690)/100; y=2.22+((i*53)%340)/100
        pts.append((x,y))
    for i,(x,y) in enumerate(pts):
        dot=s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(.07), Inches(.07))
        c=GREEN if i%5 in (0,1) else RGBColor(86,105,122)
        dot.fill.solid(); dot.fill.fore_color.rgb=c; dot.line.color.rgb=c
    metric(s,"2 000", "mensajes / segundo", 9.05,1.55,3.1,CYAN)
    metric(s,"91 ms", "latencia promedio", 9.05,2.95,3.1,BLUE)
    metric(s,"10 000", "sensores conocidos", 9.05,4.35,3.1,GREEN)
    pill(s,"● VERDE = transmitió recientemente",.75,6.65,3.4,GREEN)
    pill(s,"● GRIS = sensor inactivo",4.35,6.65,2.7,MUTED)
    add_note(s, "3:45–5:15. Cada punto representa un sensor virtual. Verde significa que acaba de transmitir un mensaje MQTT; gris significa que existe, pero no ha enviado recientemente. La GUI también muestra mensajes por segundo, latencia, CPU, memoria y sensores activos.")

    # 5 — demo
    s = base(prs, "Una demo visible, controlada y reproducible", "Demostración", 5)
    text(s,"CONFIGURACIÓN EN VIVO",.65,1.55,3.3,.3,11,CYAN,True)
    metric(s,"10 000","sensores",.65,2.08,2.35,CYAN); metric(s,"4","procesos MPI",3.25,2.08,2.35,BLUE)
    metric(s,"4","hilos por proceso",5.85,2.08,2.35,GREEN); metric(s,"60 s","duración",8.45,2.08,2.35,ORANGE)
    rect(s,.65,3.75,12.0,1.45,RGBColor(2,8,15),True,GRID)
    text(s,"PS > .\\scripts\\run_final_simulation.ps1",.95,3.94,7.5,.32,14,CYAN,True,font="Cascadia Mono")
    text(s,"-Processes 4  -Threads 4  -Sensors 10000  -Interval 2  -Duration 60",.95,4.37,11.1,.34,13,WHITE,False,font="Cascadia Mono")
    text(s,"Configuración equilibrada para demostrar paralelismo sin saturar el equipo.",.72,5.72,11.7,.45,15,MUTED)
    add_note(s, "5:15–6:45. Para la demo usamos una carga visible y controlada: 10 000 sensores, 4 procesos y 4 hilos por proceso. No es la prueba máxima; es una demo para ver actividad sin saturar la laptop. Ejecutar el comando mostrado.")

    # 6 — live reading
    s = base(prs, "Qué debemos observar durante la ejecución", "Lectura de la demo", 6)
    items=[("01","Puntos verdes","Publicaciones MQTT reales",GREEN),
           ("02","Mensajes/s","Throughput del consumidor",CYAN),
           ("03","Latencia","Tiempo publicación → recepción",BLUE),
           ("04","Recursos","CPU y memoria del sistema",ORANGE)]
    for i,(n,tit,sub,c) in enumerate(items):
        x=.65+(i%2)*6.05; y=1.55+(i//2)*2.35
        rect(s,x,y,5.65,1.85,PANEL,True,GRID)
        text(s,n,x+.22,y+.23,.55,.35,11,c,True)
        text(s,tit,x+.95,y+.20,4.25,.4,19,WHITE,True)
        text(s,sub,x+.95,y+.78,4.25,.44,12,MUTED)
    rect(s,.65,6.33,11.7,.55,PANEL2,True,CYAN)
    text(s,"Los puntos no son una animación: visualizan mensajes generados por la simulación paralela.",.85,6.41,11.25,.34,14,CYAN,True,PP_ALIGN.CENTER)
    add_note(s, "6:45–8:15. Ahora se ve la actividad. Los puntos verdes aparecen porque la GUI recibe publicaciones MQTT. Mensajes por segundo es el throughput instantáneo desde el consumidor. La latencia promedio mide cuánto tarda un mensaje desde que se publica hasta que la GUI lo recibe.")

    # 7 — experiment matrix
    s = base(prs, "216 corridas reales respaldan la demostración", "Validación experimental", 7)
    metric(s,"216","combinaciones",.65,1.55,2.55,CYAN)
    metric(s,"3","niveles de sensores",3.45,1.55,2.55,BLUE)
    metric(s,"4 × 6","procesos × hilos",6.25,1.55,2.55,GREEN)
    metric(s,"3","intervalos",9.05,1.55,2.55,ORANGE)
    labels=[("SENSORES","10k  ·  50k  ·  100k",CYAN),
            ("MPI","1  ·  2  ·  4  ·  8",BLUE),
            ("OPENMP","1  ·  2  ·  4  ·  8  ·  16  ·  32",GREEN),
            ("INTERVALO","5 s  ·  10 s  ·  15 s",ORANGE)]
    for i,(a,b,c) in enumerate(labels):
        y=3.3+i*.72; text(s,a,.75,y,1.55,.3,11,c,True); text(s,b,2.25,y,8.5,.3,15,WHITE,True)
    text(s,"results/experiments.csv",9.35,4.0,2.75,.42,15,CYAN,True,PP_ALIGN.CENTER,font="Cascadia Mono")
    text(s,"Evidencia reproducible",9.35,4.5,2.75,.3,11,MUTED,False,PP_ALIGN.CENTER)
    add_note(s, "8:15–9:30. La demo demuestra funcionamiento, pero el cumplimiento formal está en los resultados. Ejecutamos 216 corridas reales: 10 000, 50 000 y 100 000 sensores; intervalos de 5, 10 y 15 segundos; procesos MPI 1, 2, 4 y 8; e hilos 1, 2, 4, 8, 16 y 32.")

    # 8 — results chart
    s = base(prs, "La carga máxima alcanzó 20 000 mensajes por segundo", "Resultados", 8)
    vals=[]
    for sensors in (10000,50000,100000):
        vals.append(max(float(r["simulator_throughput_msgs_s"]) for r in rows if int(r["sensors"])==sensors))
    data=ChartData(); data.categories=["10 mil","50 mil","100 mil"]; data.add_series("Throughput máximo",vals)
    chart=s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,Inches(.65),Inches(1.55),Inches(7.25),Inches(4.85),data).chart
    chart.has_legend=False; chart.has_title=False; chart.value_axis.maximum_scale=22000
    chart.value_axis.has_major_gridlines=True; chart.value_axis.major_gridlines.format.line.color.rgb=GRID
    chart.value_axis.tick_labels.font.color.rgb=MUTED; chart.category_axis.tick_labels.font.color.rgb=WHITE
    chart.series[0].format.fill.solid(); chart.series[0].format.fill.fore_color.rgb=CYAN
    metric(s,"20 000","mensajes / segundo",8.45,1.75,3.55,CYAN)
    metric(s,"0.00%","pérdida observada",8.45,3.20,3.55,GREEN)
    metric(s,"100 000","sensores validados",8.45,4.65,3.55,BLUE)
    text(s,"Máximos registrados por escala de sensores",.8,6.55,6.7,.3,10,MUTED)
    add_note(s, "Mostrar la carpeta results y las gráficas. Destacar que las 216 combinaciones están registradas, con alcance validado de 100 000 sensores, un máximo de 20 000 mensajes por segundo y 0% de pérdida en las corridas registradas. No prometer que más hilos siempre mejoran: existe overhead.")

    # 9 — handoff + conclusion
    s = base(prs, "Funciona, escala y deja evidencia medible", "Cierre funcional", 9)
    statements=[("FUNCIONA","Actividad MQTT visible en tiempo real",GREEN),
                ("ESCALA","De 10 000 a 100 000 sensores",CYAN),
                ("MIDE","Throughput, latencia, pérdida y recursos",BLUE)]
    for i,(a,b,c) in enumerate(statements):
        y=1.55+i*1.35; rect(s,.65,y,7.15,1.0,PANEL,True,GRID)
        text(s,a,.9,y+.17,1.35,.35,12,c,True); text(s,b,2.25,y+.13,5.1,.45,17,WHITE,True)
    rect(s,8.45,1.55,3.95,4.35,PANEL2,True,CYAN)
    text(s,"SIGUIENTE",8.8,1.95,3.25,.3,11,CYAN,True,PP_ALIGN.CENTER)
    text(s,"¿Dónde están MPI,\nOpenMP y MQTT\nen el código?",8.85,2.55,3.15,1.55,23,WHITE,True,PP_ALIGN.CENTER)
    text(s,"Detalle técnico → código y métricas",8.8,4.82,3.25,.35,12,MUTED,True,PP_ALIGN.CENTER)
    text(s,"El aporte no es solo ver puntos verdes.",.7,6.35,7.2,.42,18,CYAN,True)
    add_note(s, "9:30–10:00. La plataforma funciona y cuenta con resultados medidos. El siguiente bloque entra al código para mostrar dónde están MPI y OpenMP, cómo se publica por MQTT y cómo se calculan las métricas. Como conclusión funcional, el sistema simula una red IoT masiva y visualiza actividad, mensajes por segundo, latencia y recursos en tiempo real.")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
