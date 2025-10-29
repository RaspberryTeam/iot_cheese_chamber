import ntptime, time
from source import wifi, modes, tasks, mqtt_client, device
from source.tasks import stop_tasks


stop_tasks()

DEVICE_KEY = device.get_device_key()  # 👉 автоматично завантажить або створить ключ


def sync_time():
    print("⏳ Syncing NTP...")
    try:
        ntptime.host = "pool.ntp.org"
        ntptime.settime()
        print(" Time synced")
    except Exception as e:
        print(" NTP failed:", e)
    tm = time.localtime()
    print("Current UTC:", "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(*tm[0:6]))


def main():
    print(f"Device key: {DEVICE_KEY}")  # Для логів

    if wifi.connect_wifi():
        sync_time()

        #  Підключення до MQTT
        if not mqtt_client.connect():
            print(" Continue without MQTT")
        else:
            #  Надсилаємо подію що Pico чекає режиму
            mqtt_client.publish_event("waiting_for_mode", {"device_key": DEVICE_KEY})
            print(" Очікую режим з MQTT...")

            # Основний цикл — слухаємо MQTT
            while True:
                mqtt_client.check_messages()
                time.sleep(1)

    else:
        print(" No WiFi, starting config server")
        wifi.start_config_server()


if __name__ == "__main__":
    main()
#

