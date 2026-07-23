import argparse
import csv
import json
import os
import platform
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt
import psutil


DEFAULT_MPIEXEC = r"C:\Program Files\Microsoft MPI\Bin\mpiexec.exe"
HEADER = [
    "timestamp",
    "processes",
    "threads",
    "sensors",
    "interval_seconds",
    "duration_seconds",
    "sent_messages",
    "received_messages",
    "lost_messages",
    "loss_percent",
    "simulator_throughput_msgs_s",
    "receiver_throughput_msgs_s",
    "avg_latency_ms",
    "max_latency_ms",
    "simulator_cpu_avg_percent",
    "simulator_cpu_max_percent",
    "simulator_memory_max_mb",
    "broker_cpu_avg_percent",
    "broker_cpu_max_percent",
    "broker_memory_max_mb",
    "mqtt_clients_estimated",
    "topic_prefix",
    "notes",
]


def parse_int_list(value):
    return [int(part.strip()) for part in value.split(",") if part.strip()]


def choose_executable(project_root, explicit):
    if explicit:
        return Path(explicit)
    candidates = [
        project_root / "build" / "iot_mpi_simulator_city.exe",
        project_root / "build" / "iot_mpi_simulator_grid.exe",
        project_root / "build" / "iot_mpi_simulator.exe",
        project_root / "build" / "iot_mpi_simulator",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("No se encontro el simulador compilado en build/.")


class MqttCounter:
    def __init__(self, broker, port, topic_filter):
        self.broker = broker
        self.port = port
        self.topic_filter = topic_filter
        self.received = 0
        self.latencies = []
        self.connected = threading.Event()
        self.lock = threading.Lock()
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"experiment_counter_{os.getpid()}_{int(time.time())}",
        )
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        client.subscribe(self.topic_filter, qos=0)
        self.connected.set()

    def _on_message(self, client, userdata, msg):
        now_ms = time.time() * 1000.0
        latency = None
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            published = payload.get("published_ms")
            if published is not None:
                latency = max(0.0, now_ms - float(published))
        except Exception:
            latency = None

        with self.lock:
            self.received += 1
            if latency is not None:
                self.latencies.append(latency)

    def start(self):
        self.client.connect(self.broker, self.port, keepalive=30)
        self.client.loop_start()
        if not self.connected.wait(timeout=8):
            raise TimeoutError(f"No se pudo conectar al broker MQTT {self.broker}:{self.port}")

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()

    def snapshot(self):
        with self.lock:
            received = self.received
            latencies = list(self.latencies)
        avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
        max_latency = max(latencies) if latencies else 0.0
        return received, avg_latency, max_latency


class ResourceMonitor:
    def __init__(self, process, docker_container="", sample_seconds=0.5):
        self.process = process
        self.docker_container = docker_container
        self.sample_seconds = sample_seconds
        self.sim_cpu = []
        self.sim_mem = []
        self.broker_cpu = []
        self.broker_mem = []
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self._stop.set()
        self.thread.join(timeout=3)

    def _safe_processes(self):
        processes = []
        try:
            root = psutil.Process(self.process.pid)
            processes.append(root)
            processes.extend(root.children(recursive=True))
        except psutil.Error:
            pass
        return processes

    def _broker_processes(self):
        brokers = []
        for proc in psutil.process_iter(["name"]):
            try:
                name = (proc.info.get("name") or "").lower()
                if "mosquitto" in name:
                    brokers.append(proc)
            except psutil.Error:
                continue
        return brokers

    def _prime_cpu(self, procs):
        for proc in procs:
            try:
                proc.cpu_percent(interval=None)
            except psutil.Error:
                pass

    def _collect_group(self, procs):
        cpu = 0.0
        mem = 0
        for proc in procs:
            try:
                cpu += proc.cpu_percent(interval=None)
                mem += proc.memory_info().rss
            except psutil.Error:
                continue
        return cpu, mem / (1024 * 1024)

    @staticmethod
    def _memory_to_mb(value):
        value = value.strip()
        match = re.match(r"([0-9.]+)\s*([A-Za-z]+)", value)
        if not match:
            return 0.0
        amount = float(match.group(1))
        unit = match.group(2).lower()
        if unit in {"b"}:
            return amount / (1024 * 1024)
        if unit in {"kb", "kib"}:
            return amount / 1024
        if unit in {"mb", "mib"}:
            return amount
        if unit in {"gb", "gib"}:
            return amount * 1024
        return 0.0

    def _collect_docker_broker(self):
        if not self.docker_container:
            return 0.0, 0.0
        try:
            output = subprocess.check_output(
                [
                    "docker",
                    "stats",
                    self.docker_container,
                    "--no-stream",
                    "--format",
                    "{{.CPUPerc}},{{.MemUsage}}",
                ],
                text=True,
                encoding="utf-8",
                errors="replace",
                stderr=subprocess.DEVNULL,
                timeout=5,
            ).strip()
        except Exception:
            return 0.0, 0.0
        if not output:
            return 0.0, 0.0
        first_line = output.splitlines()[0]
        parts = [part.strip() for part in first_line.split(",", 1)]
        if len(parts) != 2:
            return 0.0, 0.0
        cpu = float(parts[0].replace("%", "").strip() or 0.0)
        mem_current = parts[1].split("/", 1)[0].strip()
        return cpu, self._memory_to_mb(mem_current)

    def _run(self):
        self._prime_cpu(self._safe_processes())
        self._prime_cpu(self._broker_processes())
        sample_index = 0
        while not self._stop.is_set():
            time.sleep(self.sample_seconds)
            sample_index += 1
            sim_cpu, sim_mem = self._collect_group(self._safe_processes())
            broker_cpu, broker_mem = self._collect_group(self._broker_processes())
            if self.docker_container and sample_index % 4 == 0:
                docker_cpu, docker_mem = self._collect_docker_broker()
                broker_cpu = max(broker_cpu, docker_cpu)
                broker_mem = max(broker_mem, docker_mem)
            if sim_cpu or sim_mem:
                self.sim_cpu.append(sim_cpu)
                self.sim_mem.append(sim_mem)
            if broker_cpu or broker_mem:
                self.broker_cpu.append(broker_cpu)
                self.broker_mem.append(broker_mem)

    @staticmethod
    def _avg(values):
        return sum(values) / len(values) if values else 0.0

    @staticmethod
    def _max(values):
        return max(values) if values else 0.0

    def summary(self):
        return {
            "simulator_cpu_avg_percent": self._avg(self.sim_cpu),
            "simulator_cpu_max_percent": self._max(self.sim_cpu),
            "simulator_memory_max_mb": self._max(self.sim_mem),
            "broker_cpu_avg_percent": self._avg(self.broker_cpu),
            "broker_cpu_max_percent": self._max(self.broker_cpu),
            "broker_memory_max_mb": self._max(self.broker_mem),
        }


def build_command(args, executable, processes, threads, sensors, interval, topic_prefix):
    command = [
        str(executable),
        "--sensors",
        str(sensors),
        "--threads",
        str(threads),
        "--interval",
        str(interval),
        "--duration",
        str(args.duration),
        "--broker",
        args.broker,
        "--port",
        str(args.mqtt_port),
        "--topic-prefix",
        topic_prefix,
    ]
    if processes > 1:
        mpiexec = Path(args.mpiexec)
        if not mpiexec.exists():
            raise FileNotFoundError(f"No se encontro mpiexec en {mpiexec}")
        command = [str(mpiexec), "-n", str(processes)] + command
    return command


def parse_simulator_output(text):
    sent = 0
    throughput = 0.0
    match = re.search(r"Mensajes enviados=([0-9]+), throughput=([0-9.]+)", text)
    if match:
        sent = int(match.group(1))
        throughput = float(match.group(2))
    return sent, throughput


def run_one(args, executable, writer, processes, threads, sensors, interval):
    run_id = f"exp_{int(time.time())}_{processes}p_{threads}t_{sensors}s_{interval}i"
    topic_prefix = f"{args.topic_base}/{run_id}"
    counter = MqttCounter(args.broker, args.mqtt_port, f"{topic_prefix}/#")
    counter.start()

    command = build_command(args, executable, processes, threads, sensors, interval, topic_prefix)
    print(
        f"Ejecutando sensores={sensors} procesos={processes} hilos={threads} "
        f"intervalo={interval}s duracion={args.duration}s",
        flush=True,
    )

    env = os.environ.copy()
    if platform.system().lower() == "windows":
        env["PATH"] = r"C:\msys64\mingw64\bin;" + env.get("PATH", "")

    started = time.time()
    proc = subprocess.Popen(
        command,
        cwd=args.project_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    monitor = ResourceMonitor(proc, docker_container=args.docker_broker_container)
    monitor.start()
    output, _ = proc.communicate()
    time.sleep(args.drain_seconds)
    monitor.stop()
    counter.stop()
    elapsed = max(time.time() - started, 0.001)

    sent, sim_throughput = parse_simulator_output(output)
    received, avg_latency, max_latency = counter.snapshot()
    lost = max(sent - received, 0)
    loss_percent = (lost / sent * 100.0) if sent else 0.0
    receiver_throughput = received / args.duration if args.duration else received / elapsed
    resources = monitor.summary()
    notes = "ok" if proc.returncode == 0 and sent > 0 else f"revisar_returncode_{proc.returncode}"

    row = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "processes": processes,
        "threads": threads,
        "sensors": sensors,
        "interval_seconds": interval,
        "duration_seconds": args.duration,
        "sent_messages": sent,
        "received_messages": received,
        "lost_messages": lost,
        "loss_percent": f"{loss_percent:.4f}",
        "simulator_throughput_msgs_s": f"{sim_throughput:.4f}",
        "receiver_throughput_msgs_s": f"{receiver_throughput:.4f}",
        "avg_latency_ms": f"{avg_latency:.4f}",
        "max_latency_ms": f"{max_latency:.4f}",
        "simulator_cpu_avg_percent": f"{resources['simulator_cpu_avg_percent']:.2f}",
        "simulator_cpu_max_percent": f"{resources['simulator_cpu_max_percent']:.2f}",
        "simulator_memory_max_mb": f"{resources['simulator_memory_max_mb']:.2f}",
        "broker_cpu_avg_percent": f"{resources['broker_cpu_avg_percent']:.2f}",
        "broker_cpu_max_percent": f"{resources['broker_cpu_max_percent']:.2f}",
        "broker_memory_max_mb": f"{resources['broker_memory_max_mb']:.2f}",
        "mqtt_clients_estimated": processes * threads,
        "topic_prefix": topic_prefix,
        "notes": notes,
    }
    writer.writerow(row)
    print(
        f"  enviados={sent} recibidos={received} perdida={loss_percent:.2f}% "
        f"lat_prom={avg_latency:.2f}ms throughput={sim_throughput:.2f} msgs/s",
        flush=True,
    )
    if output and args.keep_logs:
        log_dir = Path(args.project_root) / "docs" / "03_ANEXOS_RESULTADOS" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / f"{run_id}.log").write_text(output, encoding="utf-8")


def load_existing_combinations(output):
    if not output.exists():
        return set()
    combinations = set()
    with output.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row.get("notes") != "ok":
                continue
            try:
                combinations.add((
                    int(float(row["sensors"])),
                    int(float(row["interval_seconds"])),
                    int(float(row["processes"])),
                    int(float(row["threads"])),
                ))
            except (KeyError, ValueError):
                continue
    return combinations


def main():
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Ejecuta experimentos MQTT con metricas reales.")
    parser.add_argument("--project-root", default=str(project_root))
    parser.add_argument("--processes", default="1,2,4,8")
    parser.add_argument("--threads", default="1,2,4,8,16,32")
    parser.add_argument("--sensors", default="10000,50000,100000")
    parser.add_argument("--intervals", default="5,10,15")
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument("--broker", default="127.0.0.1")
    parser.add_argument("--mqtt-port", type=int, default=1883)
    parser.add_argument("--topic-base", default="smartcity/experiments")
    parser.add_argument("--docker-broker-container", default="paralela_final_mosquitto")
    parser.add_argument("--mpiexec", default=DEFAULT_MPIEXEC)
    parser.add_argument("--executable", default="")
    parser.add_argument("--output", default="docs/03_ANEXOS_RESULTADOS/experiments.csv")
    parser.add_argument("--drain-seconds", type=float, default=2.0)
    parser.add_argument("--append", action="store_true")
    parser.add_argument("--skip-existing", action="store_true")
    parser.add_argument("--keep-logs", action="store_true")
    args = parser.parse_args()
    args.project_root = str(Path(args.project_root).resolve())

    root = Path(args.project_root)
    executable = choose_executable(root, args.executable)
    output = root / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    existing = load_existing_combinations(output) if args.skip_existing else set()

    mode = "a" if args.append and output.exists() else "w"
    with output.open(mode, newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=HEADER)
        if mode == "w":
            writer.writeheader()
        for sensors in parse_int_list(args.sensors):
            for interval in parse_int_list(args.intervals):
                for processes in parse_int_list(args.processes):
                    for threads in parse_int_list(args.threads):
                        combo = (sensors, interval, processes, threads)
                        if combo in existing:
                            print(
                                f"Omitiendo existente sensores={sensors} procesos={processes} "
                                f"hilos={threads} intervalo={interval}s",
                                flush=True,
                            )
                            continue
                        run_one(args, executable, writer, processes, threads, sensors, interval)
                        fh.flush()

    print(f"Resultados guardados en {output}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Ejecucion interrumpida.")
