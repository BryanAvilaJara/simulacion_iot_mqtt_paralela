import json
import random
import time

import paho.mqtt.client as mqtt


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="publisher_test")
    client.connect("127.0.0.1", 1883, 30)
    client.loop_start()

    for i in range(1000):
        payload = {
            "sensor_id": f"sensor_{i:06d}",
            "x": random.randint(0, 1000),
            "y": random.randint(0, 1000),
            "temperature": round(25 + random.random() * 5, 2),
            "humidity": round(60 + random.random() * 10, 2),
            "timestamp": int(time.time()),
            "published_ms": int(time.time() * 1000),
            "rank": 0,
            "thread": 0,
            "zone": 0,
        }
        client.publish("smartcity/sensors/zone_0", json.dumps(payload), qos=0)

    time.sleep(1)
    client.loop_stop()
    client.disconnect()
    print("Prueba enviada: 1000 mensajes MQTT.")


if __name__ == "__main__":
    main()
