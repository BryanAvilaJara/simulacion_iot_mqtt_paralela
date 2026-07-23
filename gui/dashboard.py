import json
import queue
import sys
import time
from collections import deque

import paho.mqtt.client as mqtt
import psutil
import pyqtgraph as pg
from PySide6 import QtCore, QtGui, QtWidgets


BROKER = "127.0.0.1"
PORT = 1883
TOPIC = "smartcity/sensors/#"
ACTIVE_TTL_SECONDS = 3.0


class Metrics:
    def __init__(self):
        self.total_messages = 0
        self.last_second_messages = deque()
        self.latencies = deque(maxlen=2000)
        self.sensor_positions = {}
        self.active_until = {}

    def add_message(self, payload):
        now = time.time()
        sensor_id = payload.get("sensor_id")
        if not sensor_id:
            return

        x = float(payload.get("x", 0))
        y = float(payload.get("y", 0))
        self.sensor_positions[sensor_id] = (x, y)
        self.active_until[sensor_id] = now + ACTIVE_TTL_SECONDS
        self.total_messages += 1
        self.last_second_messages.append(now)

        published_ms = payload.get("published_ms")
        if published_ms:
            self.latencies.append(max(0.0, time.time() * 1000.0 - float(published_ms)))

    def messages_per_second(self):
        now = time.time()
        while self.last_second_messages and now - self.last_second_messages[0] > 1.0:
            self.last_second_messages.popleft()
        return len(self.last_second_messages)

    def average_latency(self):
        if not self.latencies:
            return 0.0
        return sum(self.latencies) / len(self.latencies)

    def active_count(self):
        now = time.time()
        return sum(1 for deadline in self.active_until.values() if deadline >= now)


class MqttWorker(QtCore.QObject):
    message_received = QtCore.Signal(dict)
    status_changed = QtCore.Signal(str)

    def __init__(self):
        super().__init__()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="smartcity_dashboard")
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message

    def start(self):
        self.client.connect(BROKER, PORT, keepalive=30)
        self.client.loop_start()

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()

    def on_connect(self, client, userdata, flags, reason_code, properties):
        self.status_changed.emit(f"Conectado a MQTT {BROKER}:{PORT}")
        client.subscribe(TOPIC, qos=0)

    def on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        self.status_changed.emit("Desconectado del broker MQTT")

    def on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            self.message_received.emit(payload)
        except Exception:
            return


class Dashboard(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NexaGrid IoT - Centro de Monitoreo")
        available = QtGui.QGuiApplication.primaryScreen().availableGeometry()
        self.resize(min(1280, int(available.width() * 0.92)), min(820, int(available.height() * 0.92)))
        self.setStyleSheet(
            """
            QMainWindow, QWidget {
                background: #071018;
                color: #d7e7ef;
                font-family: Segoe UI;
                font-size: 12px;
            }
            QLabel#Title {
                color: #f3fbff;
                font-size: 20px;
                font-weight: 700;
            }
            QLabel#Subtitle {
                color: #8fb4c7;
                font-size: 12px;
            }
            QFrame#Panel {
                background: #0d1b24;
                border: 1px solid #1f3a4a;
                border-radius: 6px;
            }
            QLabel.metricLabel {
                color: #8fb4c7;
                font-size: 12px;
            }
            QLabel.metricValue {
                color: #ffffff;
                font-size: 18px;
                font-weight: 700;
            }
            QLabel.legendText {
                color: #bdd3de;
                font-size: 12px;
            }
            """
        )

        self.metrics = Metrics()
        self.incoming = queue.Queue()

        root = QtWidgets.QWidget()
        layout = QtWidgets.QGridLayout(root)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setHorizontalSpacing(10)
        layout.setVerticalSpacing(6)
        self.setCentralWidget(root)

        title = QtWidgets.QLabel("NexaGrid IoT - Monitoreo de Sensores")
        title.setObjectName("Title")
        subtitle = QtWidgets.QLabel("Sensores ambientales simulados con actualizacion en tiempo real")
        subtitle.setObjectName("Subtitle")
        heading = QtWidgets.QVBoxLayout()
        heading.addWidget(title)
        heading.addWidget(subtitle)
        layout.addLayout(heading, 0, 0, 1, 2)

        self.plot = pg.PlotWidget()
        self.plot.setBackground("#071018")
        self.plot.showGrid(x=True, y=True, alpha=0.2)
        self.plot.setLabel("left", "Y ciudad")
        self.plot.setLabel("bottom", "X ciudad")
        self.plot.setXRange(-20, 1020)
        self.plot.setYRange(-20, 1020)
        self.plot.getPlotItem().getAxis("left").setPen("#78909c")
        self.plot.getPlotItem().getAxis("bottom").setPen("#78909c")
        self.plot.getPlotItem().getAxis("left").setTextPen("#b0bec5")
        self.plot.getPlotItem().getAxis("bottom").setTextPen("#b0bec5")
        self.add_city_background()
        self.inactive_scatter = pg.ScatterPlotItem(size=2, brush=pg.mkBrush(92, 111, 121, 80), pen=None)
        self.active_scatter = pg.ScatterPlotItem(size=4, brush=pg.mkBrush(65, 241, 132, 220), pen=pg.mkPen(204, 255, 222, 170, width=0.45))
        self.inactive_scatter.setZValue(20)
        self.active_scatter.setZValue(30)
        self.plot.addItem(self.inactive_scatter)
        self.plot.addItem(self.active_scatter)

        side_panel = QtWidgets.QFrame()
        side_panel.setObjectName("Panel")
        side_layout = QtWidgets.QVBoxLayout(side_panel)
        side_layout.setContentsMargins(10, 10, 10, 10)
        side_layout.setSpacing(5)

        panel_title = QtWidgets.QLabel("Metricas")
        panel_title.setObjectName("Title")
        panel_title.setStyleSheet("font-size: 18px;")
        side_layout.addWidget(panel_title)

        self.metric_values = {}
        metric_names = [
            ("known", "Sensores totales"),
            ("connected", "Sensores conectados"),
            ("active", "Sensores activos"),
            ("disconnected", "Sensores desconectados"),
            ("mps", "Mensajes / seg"),
            ("latency", "Latencia prom."),
            ("cpu", "CPU"),
            ("memory", "Memoria proceso"),
            ("messages", "Mensajes totales"),
            ("status", "Estado MQTT"),
        ]
        for key, label in metric_names:
            block = QtWidgets.QFrame()
            block.setStyleSheet("background: #102431; border-radius: 6px;")
            block_layout = QtWidgets.QVBoxLayout(block)
            block_layout.setContentsMargins(8, 3, 8, 3)
            label_widget = QtWidgets.QLabel(label)
            label_widget.setProperty("class", "metricLabel")
            value_widget = QtWidgets.QLabel("-")
            value_widget.setProperty("class", "metricValue")
            if key == "status":
                value_widget.setStyleSheet("font-size: 13px; font-weight: 600;")
            block_layout.addWidget(label_widget)
            block_layout.addWidget(value_widget)
            side_layout.addWidget(block)
            self.metric_values[key] = value_widget

        side_layout.addSpacing(3)
        legend_title = QtWidgets.QLabel("Leyenda")
        legend_title.setStyleSheet("font-weight: 700; color: #ffffff;")
        side_layout.addWidget(legend_title)
        side_layout.addWidget(self.legend_row("#33e676", "Activo: transmitio hace pocos segundos"))
        side_layout.addWidget(self.legend_row("#6f7f89", "Inactivo: sensor conocido"))
        side_layout.addStretch(1)

        layout.addWidget(self.plot, 1, 0)
        layout.addWidget(side_panel, 1, 1)
        layout.setColumnStretch(0, 4)
        layout.setColumnStretch(1, 1)

        self.worker = MqttWorker()
        self.worker.message_received.connect(self.on_message)
        self.worker.status_changed.connect(self.set_status)
        self.worker.start()

        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(500)

    @QtCore.Slot(dict)
    def on_message(self, payload):
        self.incoming.put(payload)

    @QtCore.Slot(str)
    def set_status(self, status):
        self.metric_values["status"].setText(status)

    def add_city_background(self):
        plot_item = self.plot.getPlotItem()
        plot_item.hideButtons()

        def rect(x, y, w, h, fill, border="#263845", z=-40):
            item = QtWidgets.QGraphicsRectItem(x, y, w, h)
            item.setBrush(QtGui.QBrush(QtGui.QColor(fill)))
            item.setPen(QtGui.QPen(QtGui.QColor(border), 0.7))
            item.setZValue(z)
            self.plot.addItem(item)
            return item

        def road(points, width=8, color="#2f4350", z=-20):
            curve = pg.PlotCurveItem(
                x=[point[0] for point in points],
                y=[point[1] for point in points],
                pen=pg.mkPen(color, width=width),
            )
            curve.setZValue(z)
            self.plot.addItem(curve)

        rect(0, 0, 1000, 1000, "#071018", "#071018", -80)
        rect(12, 12, 976, 976, "#091820", "#294657", -79)

        # Bloques urbanos estilizados.
        for row in range(4):
            for col in range(5):
                x = col * 200 + 18
                y = row * 250 + 20
                w = 152
                h = 198
                fill = "#102821" if (row, col) in {(1, 1), (2, 3), (3, 0), (0, 4)} else "#0e1d25"
                border = "#1f6a47" if fill == "#102821" else "#263d4a"
                rect(x, y, w, h, fill, border, -50)

                # Pequenios edificios dentro de cada distrito.
                for by in range(3):
                    for bx in range(3):
                        if (bx + by + row + col) % 4 == 0:
                            continue
                        bx0 = x + 14 + bx * 43
                        by0 = y + 16 + by * 54
                        tone = "#17313b" if (bx + row) % 2 else "#132a34"
                        building = rect(bx0, by0, 25 + ((bx + col) % 2) * 10, 28 + ((by + row) % 2) * 12, tone, "#34515f", -45)
                        building.setOpacity(0.72)

        # Vias principales.
        for x in [185, 385, 585, 785]:
            road([(x, 0), (x + 18, 240), (x - 10, 500), (x + 20, 760), (x, 1000)], width=17, color="#162a35", z=-24)
            road([(x, 0), (x + 18, 240), (x - 10, 500), (x + 20, 760), (x, 1000)], width=9, color="#3a5663")
        for y in [245, 500, 755]:
            road([(0, y), (240, y + 20), (500, y - 12), (760, y + 18), (1000, y)], width=17, color="#162a35", z=-24)
            road([(0, y), (240, y + 20), (500, y - 12), (760, y + 18), (1000, y)], width=9, color="#3a5663")

        # Calles secundarias.
        for x in range(80, 1000, 100):
            road([(x, 0), (x + 10, 1000)], width=2, color="#1f3440", z=-25)
        for y in range(80, 1000, 85):
            road([(0, y), (1000, y + 8)], width=2, color="#1f3440", z=-25)

        # Corredor tecnologico y zonas verdes.
        road([(30, 120), (180, 175), (330, 205), (500, 270), (670, 310), (820, 390), (980, 430)], width=18, color="#102b38", z=-35)
        road([(30, 120), (180, 175), (330, 205), (500, 270), (670, 310), (820, 390), (980, 430)], width=5, color="#2b7d93", z=-34)
        rect(46, 790, 104, 85, "#102f24", "#23704a", -42)
        rect(230, 300, 112, 135, "#0f2b22", "#1e6242", -42)
        rect(635, 555, 132, 158, "#0f2b22", "#1e6242", -42)
        rect(835, 85, 112, 82, "#102f24", "#23704a", -42)

    def refresh(self):
        processed = 0
        while processed < 5000:
            try:
                payload = self.incoming.get_nowait()
            except queue.Empty:
                break
            self.metrics.add_message(payload)
            processed += 1

        now = time.time()
        inactive = []
        active = []
        for sensor_id, pos in self.metrics.sensor_positions.items():
            if self.metrics.active_until.get(sensor_id, 0) >= now:
                active.append(pos)
            else:
                inactive.append(pos)

        self.inactive_scatter.setData(pos=inactive)
        self.active_scatter.setData(pos=active)
        all_points = inactive + active
        if all_points:
            max_x = max(point[0] for point in all_points)
            max_y = max(point[1] for point in all_points)
            self.plot.setXRange(-20, max(1000, max_x + 20), padding=0)
            self.plot.setYRange(-20, max(1000, max_y + 20), padding=0)

        process = psutil.Process()
        values = {
            "known": str(len(self.metrics.sensor_positions)),
            "connected": str(len(self.metrics.sensor_positions)),
            "active": str(self.metrics.active_count()),
            "disconnected": str(max(0, len(self.metrics.sensor_positions) - self.metrics.active_count())),
            "mps": str(self.metrics.messages_per_second()),
            "latency": f"{self.metrics.average_latency():.2f} ms",
            "cpu": f"{psutil.cpu_percent(interval=None):.1f} %",
            "memory": f"{process.memory_info().rss / (1024 * 1024):.1f} MB",
            "messages": str(self.metrics.total_messages),
        }
        for key, value in values.items():
            self.metric_values[key].setText(value)

    def legend_row(self, color, text):
        row = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        dot = QtWidgets.QLabel()
        dot.setFixedSize(10, 10)
        dot.setStyleSheet(f"background: {color}; border-radius: 5px;")
        label = QtWidgets.QLabel(text)
        label.setProperty("class", "legendText")
        layout.addWidget(dot)
        layout.addWidget(label, 1)
        return row

    def closeEvent(self, event):
        self.worker.stop()
        super().closeEvent(event)


def main():
    app = QtWidgets.QApplication(sys.argv)
    pg.setConfigOptions(antialias=False)
    window = Dashboard()
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
