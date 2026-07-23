import csv
from collections import defaultdict
from pathlib import Path


RESULTS = Path("docs/03_ANEXOS_RESULTADOS/experiments.csv")
OUT_DIR = Path("docs/03_ANEXOS_RESULTADOS")
SUMMARY = OUT_DIR / "speedup_efficiency.csv"


def read_rows():
    with RESULTS.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def number(row, *names):
    for name in names:
        value = row.get(name)
        if value not in (None, ""):
            return float(value)
    return 0.0


def write_svg(path, title, points, xlabel, ylabel):
    width, height = 900, 520
    left, right, top, bottom = 80, 30, 60, 70
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = 0, max(ys) * 1.10 if ys else 1

    def sx(x):
        if max_x == min_x:
            return left + (width - left - right) / 2
        return left + (x - min_x) * (width - left - right) / (max_x - min_x)

    def sy(y):
        if max_y == min_y:
            return height - bottom
        return height - bottom - (y - min_y) * (height - top - bottom) / (max_y - min_y)

    polyline = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in points)
    circles = "\n".join(
        f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="5" fill="#00a676" />'
        for x, y in points
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<rect width="100%" height="100%" fill="white"/>
<text x="{width/2}" y="32" text-anchor="middle" font-family="Arial" font-size="22" font-weight="700">{title}</text>
<line x1="{left}" y1="{height-bottom}" x2="{width-right}" y2="{height-bottom}" stroke="#222"/>
<line x1="{left}" y1="{top}" x2="{left}" y2="{height-bottom}" stroke="#222"/>
<text x="{width/2}" y="{height-20}" text-anchor="middle" font-family="Arial" font-size="15">{xlabel}</text>
<text x="22" y="{height/2}" text-anchor="middle" font-family="Arial" font-size="15" transform="rotate(-90 22 {height/2})">{ylabel}</text>
<polyline points="{polyline}" fill="none" stroke="#006d77" stroke-width="3"/>
{circles}
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def grouped_average(rows, x_name, y_names, include_zero=False):
    grouped = defaultdict(list)
    for row in rows:
        y = number(row, *y_names)
        if y < 0 or (y == 0 and not include_zero):
            continue
        grouped[int(float(row[x_name]))].append(y)
    return sorted((x, sum(values) / len(values)) for x, values in grouped.items())


def write_speedup_efficiency(rows):
    valid = [
        row for row in rows
        if number(row, "simulator_throughput_msgs_s", "throughput_msgs_s") > 0
    ]
    if not valid:
        return

    groups = defaultdict(list)
    for row in valid:
        key = (int(float(row["sensors"])), int(float(row.get("interval_seconds", 0))))
        groups[key].append(row)

    with SUMMARY.open("w", newline="", encoding="utf-8") as fh:
        fieldnames = [
            "sensors",
            "interval_seconds",
            "processes",
            "threads",
            "parallel_units",
            "throughput_msgs_s",
            "speedup",
            "efficiency",
        ]
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for (sensors, interval), group_rows in sorted(groups.items()):
            base_candidates = [
                row for row in group_rows
                if int(float(row["processes"])) == 1 and int(float(row["threads"])) == 1
            ]
            if not base_candidates:
                base_candidates = sorted(
                    group_rows,
                    key=lambda row: int(float(row["processes"])) * int(float(row["threads"])),
                )[:1]
            base = number(base_candidates[0], "simulator_throughput_msgs_s", "throughput_msgs_s")
            if base <= 0:
                continue
            for row in sorted(group_rows, key=lambda item: (int(float(item["processes"])), int(float(item["threads"])))):
                processes = int(float(row["processes"]))
                threads = int(float(row["threads"]))
                units = processes * threads
                throughput = number(row, "simulator_throughput_msgs_s", "throughput_msgs_s")
                speedup = throughput / base
                efficiency = speedup / units if units else 0.0
                writer.writerow({
                    "sensors": sensors,
                    "interval_seconds": interval,
                    "processes": processes,
                    "threads": threads,
                    "parallel_units": units,
                    "throughput_msgs_s": f"{throughput:.4f}",
                    "speedup": f"{speedup:.4f}",
                    "efficiency": f"{efficiency:.4f}",
                })


def main():
    OUT_DIR.mkdir(exist_ok=True)
    rows = read_rows()
    valid = [r for r in rows if number(r, "simulator_throughput_msgs_s", "throughput_msgs_s") > 0]
    if not valid:
        print("No hay resultados validos con throughput mayor a cero.")
        return

    throughput_by_load = grouped_average(valid, "sensors", ("simulator_throughput_msgs_s", "throughput_msgs_s"))
    write_svg(
        OUT_DIR / "throughput_by_sensors.svg",
        "Throughput promedio por cantidad de sensores",
        throughput_by_load,
        "Sensores",
        "Mensajes por segundo",
    )

    by_parallelism = defaultdict(list)
    for row in valid:
        key = int(row["processes"]) * int(row["threads"])
        by_parallelism[key].append(number(row, "simulator_throughput_msgs_s", "throughput_msgs_s"))

    throughput_by_parallelism = sorted((p, sum(v) / len(v)) for p, v in by_parallelism.items())
    write_svg(
        OUT_DIR / "throughput_by_parallelism.svg",
        "Throughput promedio por procesos x hilos",
        throughput_by_parallelism,
        "Unidades paralelas",
        "Mensajes por segundo",
    )

    latency_points = grouped_average(valid, "sensors", ("avg_latency_ms",))
    if latency_points:
        write_svg(
            OUT_DIR / "latency_by_sensors.svg",
            "Latencia promedio por cantidad de sensores",
            latency_points,
            "Sensores",
            "Latencia promedio ms",
        )

    loss_points = grouped_average(valid, "sensors", ("loss_percent",), include_zero=True)
    if loss_points:
        write_svg(
            OUT_DIR / "loss_by_sensors.svg",
            "Perdida promedio por cantidad de sensores",
            loss_points,
            "Sensores",
            "Perdida %",
        )

    write_speedup_efficiency(valid)

    print("Gráficas generadas en docs/03_ANEXOS_RESULTADOS/*.svg")
    print(f"Resumen generado en {SUMMARY}")


if __name__ == "__main__":
    main()
