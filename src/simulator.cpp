#include <mpi.h>
#include <mosquitto.h>
#include <omp.h>

#include <atomic>
#include <chrono>
#include <cmath>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

using Clock = std::chrono::system_clock;

struct Config {
    int sensors = 10000;
    int threads = 4;
    int interval_seconds = 5;
    int duration_seconds = 60;
    std::string broker = "127.0.0.1";
    int port = 1883;
    std::string topic_prefix = "smartcity/sensors";
    int qos = 0;
};

static long long now_ms() {
    return std::chrono::duration_cast<std::chrono::milliseconds>(
               Clock::now().time_since_epoch())
        .count();
}

static void parse_args(int argc, char** argv, Config& cfg) {
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        auto next = [&]() -> const char* {
            if (i + 1 >= argc) {
                std::cerr << "Falta valor para " << arg << "\n";
                MPI_Abort(MPI_COMM_WORLD, 2);
            }
            return argv[++i];
        };

        if (arg == "--sensors") cfg.sensors = std::stoi(next());
        else if (arg == "--threads") cfg.threads = std::stoi(next());
        else if (arg == "--interval") cfg.interval_seconds = std::stoi(next());
        else if (arg == "--duration") cfg.duration_seconds = std::stoi(next());
        else if (arg == "--broker") cfg.broker = next();
        else if (arg == "--port") cfg.port = std::stoi(next());
        else if (arg == "--topic-prefix") cfg.topic_prefix = next();
        else if (arg == "--qos") cfg.qos = std::stoi(next());
        else if (arg == "--help") {
            if (std::string(argv[0]).size()) {
                std::cout << "Uso: " << argv[0]
                          << " --sensors 10000 --threads 4 --interval 5 --duration 60"
                          << " --broker 127.0.0.1 --port 1883\n";
            }
            MPI_Finalize();
            std::exit(0);
        }
    }
}

static std::string make_payload(int sensor_id, int total_sensors, int rank, int thread_id, int zone,
                                std::mt19937& rng) {
    std::uniform_real_distribution<double> temp_dist(18.0, 34.0);
    std::uniform_real_distribution<double> hum_dist(35.0, 85.0);

    (void)total_sensors;
    auto hash_coord = [](unsigned value) {
        value ^= value >> 16;
        value *= 0x7feb352dU;
        value ^= value >> 15;
        value *= 0x846ca68bU;
        value ^= value >> 16;
        return value;
    };

    int x = 20 + static_cast<int>(hash_coord(static_cast<unsigned>(sensor_id * 17 + 11)) % 960);
    int y = 20 + static_cast<int>(hash_coord(static_cast<unsigned>(sensor_id * 31 + 23)) % 960);

    // Evita que los sensores tapen totalmente las avenidas principales del mapa.
    const int vertical_roads[] = {180, 380, 580, 780};
    const int horizontal_roads[] = {245, 500, 755};
    for (int road_x : vertical_roads) {
        if (std::abs(x - road_x) < 12) x += (x < road_x ? -16 : 16);
    }
    for (int road_y : horizontal_roads) {
        if (std::abs(y - road_y) < 12) y += (y < road_y ? -16 : 16);
    }
    x = std::max(10, std::min(990, x));
    y = std::max(10, std::min(990, y));
    double temperature = temp_dist(rng);
    double humidity = hum_dist(rng);

    std::ostringstream json;
    json << std::fixed << std::setprecision(2)
         << "{"
         << "\"sensor_id\":\"sensor_" << std::setw(6) << std::setfill('0') << sensor_id << "\","
         << "\"x\":" << x << ","
         << "\"y\":" << y << ","
         << "\"temperature\":" << temperature << ","
         << "\"humidity\":" << humidity << ","
         << "\"timestamp\":" << (now_ms() / 1000) << ","
         << "\"published_ms\":" << now_ms() << ","
         << "\"rank\":" << rank << ","
         << "\"thread\":" << thread_id << ","
         << "\"zone\":" << zone
         << "}";
    return json.str();
}

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);

    int rank = 0;
    int world_size = 1;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &world_size);

    Config cfg;
    parse_args(argc, argv, cfg);
    cfg.threads = std::max(1, cfg.threads);
    omp_set_num_threads(cfg.threads);

    const int base = cfg.sensors / world_size;
    const int extra = cfg.sensors % world_size;
    const int local_count = base + (rank < extra ? 1 : 0);
    const int local_start = rank * base + std::min(rank, extra);
    const int local_end = local_start + local_count;
    const int zone = rank;

    if (rank == 0) {
        std::cout << "Simulacion iniciada: sensores=" << cfg.sensors
                  << ", procesos_mpi=" << world_size
                  << ", hilos=" << cfg.threads
                  << ", intervalo=" << cfg.interval_seconds << "s"
                  << ", duracion=" << cfg.duration_seconds << "s\n";
    }

    mosquitto_lib_init();
    std::atomic<long long> local_sent{0};
    auto start = std::chrono::steady_clock::now();
    auto stop = start + std::chrono::seconds(cfg.duration_seconds);

#pragma omp parallel
    {
        int tid = omp_get_thread_num();
        int total_threads = omp_get_num_threads();
        int thread_count = local_count / total_threads + (tid < (local_count % total_threads) ? 1 : 0);
        int thread_start = local_start + tid * (local_count / total_threads) + std::min(tid, local_count % total_threads);
        int thread_end = thread_start + thread_count;

        std::ostringstream client_id;
        client_id << "mpi_" << rank << "_thread_" << tid;
        mosquitto* client = mosquitto_new(client_id.str().c_str(), true, nullptr);
        if (!client) {
#pragma omp critical
            std::cerr << "No se pudo crear cliente MQTT en rank " << rank << " thread " << tid << "\n";
        } else {
            int rc = mosquitto_connect(client, cfg.broker.c_str(), cfg.port, 30);
            if (rc != MOSQ_ERR_SUCCESS) {
#pragma omp critical
                std::cerr << "Error MQTT rank " << rank << " thread " << tid
                          << ": " << mosquitto_strerror(rc) << "\n";
            } else {
                mosquitto_loop_start(client);
                std::mt19937 rng(static_cast<unsigned>(rank * 100000 + tid * 997 + 13));

                while (std::chrono::steady_clock::now() < stop) {
                    for (int sensor_id = thread_start; sensor_id < thread_end; ++sensor_id) {
                        std::string payload = make_payload(sensor_id, cfg.sensors, rank, tid, zone, rng);
                        std::string topic = cfg.topic_prefix + "/zone_" + std::to_string(zone);
                        int prc = mosquitto_publish(client, nullptr, topic.c_str(),
                                                    static_cast<int>(payload.size()),
                                                    payload.data(), cfg.qos, false);
                        if (prc == MOSQ_ERR_SUCCESS) {
                            ++local_sent;
                        }
                    }
                    std::this_thread::sleep_for(std::chrono::seconds(cfg.interval_seconds));
                }

                mosquitto_loop_stop(client, true);
                mosquitto_disconnect(client);
            }
            mosquitto_destroy(client);
        }
    }

    long long global_sent = 0;
    MPI_Reduce(&local_sent, &global_sent, 1, MPI_LONG_LONG, MPI_SUM, 0, MPI_COMM_WORLD);

    if (rank == 0) {
        double elapsed = static_cast<double>(cfg.duration_seconds);
        std::cout << "Mensajes enviados=" << global_sent
                  << ", throughput=" << (global_sent / elapsed) << " msgs/s\n";
    }

    mosquitto_lib_cleanup();
    MPI_Finalize();
    return 0;
}
