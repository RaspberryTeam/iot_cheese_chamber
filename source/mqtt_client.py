import ssl
import json
import ujson
from umqtt.simple import MQTTClient
from . import modes, tasks
from . device import get_device_key
from . import weight
from . import weight_monitor



# 🔑 MQTT параметри
MQTT_BROKER = "your url"
MQTT_PORT = 8883
MQTT_CLIENT_ID = "PICO"
MQTT_USER = "Cheez"
MQTT_PASSWORD = "RaspberryTeam2025!"

DEVICE_FILE = "device.json"

# SSL контекст
context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
context.verify_mode = ssl.CERT_NONE

mqtt_client = None
device_key = None  # кешуємо, щоб не читати з файла кожен раз

def on_message(topic, msg):
    """Обробка вхідних повідомлень"""
    print(f" MQTT message on {topic}: {msg}")
    try:
        mode_data = ujson.loads(msg)

        if "name" not in mode_data or "tasks" not in mode_data:
            print("Invalid mode format!")
            return

        # Зберігаємо у modes.json
        with open(modes.MODES_FILE, "w") as f:
            ujson.dump([mode_data], f)

        print("New mode saved:", mode_data["name"])

        # Зупиняємо старі задачі
        tasks.stop_tasks()

        # Запускаємо новий режим
        new_mode = modes.choose_mode()
        if new_mode:
            tasks.start_tasks(new_mode["tasks"], publish_action)
            print("New mode started:", new_mode["name"])

            # Надсилаємо підтвердження у MQTT
            publish_event("mode_started", {"name": new_mode["name"]})

    except Exception as e:
        print("❌ Error handling message:", e)


def connect():
    global mqtt_client, device_key
    try:
#         device_key = load_device_key()
        device_key = get_device_key()
        if not device_key:
            print("No device key, cannot connect MQTT")
            return False

        mqtt_client = MQTTClient(
            client_id=MQTT_CLIENT_ID,
            server=MQTT_BROKER,
            port=MQTT_PORT,
            user=MQTT_USER,
            password=MQTT_PASSWORD,
            ssl=context,
        )
        mqtt_client.set_callback(on_message)

        mqtt_client.connect()

        # 📥 Персональний топік для режимів
        sub_topic = f"devices/{device_key}/modes"
        mqtt_client.subscribe(sub_topic.encode())
        print(f"Connected & subscribed to {sub_topic}")
        weight.init_hx()
        
        return True
    except Exception as e:
        print("MQTT connection error:", e)
        return False


def disconnect():
    global mqtt_client
    try:
        if mqtt_client:
            mqtt_client.disconnect()
            print("MQTT disconnected")
    except Exception as e:
        print("Error on disconnect:", e)



def publish_action(action):
    global mqtt_client, device_key
    if not mqtt_client or not device_key:
        return
    try:
        topic = f"devices/{device_key}/actions"
        msg = json.dumps({"action": action, "device_key": device_key})
        mqtt_client.publish(topic.encode(), msg)
        print(f"📤 Sent to MQTT [{topic}]: {msg}")

        # Ініціалізуємо вагу, якщо ще не ініціалізовано
        if weight_monitor.hx is None:
            weight_monitor.init_hx711()
            weight_monitor.get_zero_point()

        # Якщо попередня вага не падала — сир не знімали
        if not weight_monitor.weight_dropped:
#             mqtt_client.publish_event("warning", {"message": "Cheese was not flipped last time!"})
            mqtt_publish_event("warning", {"message": "Cheese was not flipped last time!"})

        # Після відправки дії — скидаємо стан і запускаємо новий моніторинг
        weight_monitor.start_monitor()

    except Exception as e:
        print("Publish error:", e)


def mqtt_publish_event(event_name, data):
    """Відправка подій у MQTT, як обгортка для publish_event"""
    global mqtt_client, device_key
    if not mqtt_client or not device_key:
        return
    try:
        topic = f"devices/{device_key}/events"
        payload = {"device_key": device_key, "event": event_name}
        if data:
            payload.update(data)
        msg = json.dumps(payload)
        mqtt_client.publish(topic.encode(), msg)
        print(f"Event sent [{topic}]: {msg}")
    except Exception as e:
        print(f" Event publish error: {e}")




def publish_event(event, data=None):
    global mqtt_client, device_key
    if not mqtt_client or not device_key:
        return
    payload = {"event": event, "device_key": device_key}
    if data:
        payload.update(data)

    try:
        topic = f"devices/{device_key}/events"
        mqtt_client.publish(topic.encode(), json.dumps(payload))
        print(f" Event sent [{topic}]: {payload}")
    except Exception as e:
        print(" Event publish error:", e)


def check_messages():
    global mqtt_client
    try:
        if mqtt_client:
            mqtt_client.check_msg()
    except Exception as e:
        print(" Error checking messages:", e)
#



