import time
from machine import Pin, Timer
from hx711 import hx711

CALIBRATION_FACTOR = 435000
HX_DATA_PIN = 13
HX_CLK_PIN = 12

hx = None
zero_point = 0.0
check_timer = None

# Стан між діями
weight_dropped = True   # чи була вага ~0 між діями
last_weight = 0.0

def init_hx711():
    global hx
    try:
        hx = hx711(Pin(HX_CLK_PIN), Pin(HX_DATA_PIN))
        hx.set_power(hx711.power.pwr_up)
        hx.set_gain(hx711.gain.gain_128)
        hx711.wait_settle(hx711.rate.rate_10)
        print(" HX711 initialized")
    except Exception as e:
        print(f" HX711 init error: {e}")
        hx = None

def save_zero_point(value):
    try:
        with open("zero_point.txt", "w") as f:
            f.write(str(value))
        print(" Zero point saved to file")
    except Exception as e:
        print("️ Save zero error:", e)

def load_zero_point():
    try:
        with open("zero_point.txt", "r") as f:
            value = float(f.read().strip())
            print(" Loaded zero point from file")
            return value
    except Exception:
        return None

def get_zero_point():
    """Отримує нульову точку з файлу або створює нову, якщо файл відсутній"""
    global zero_point

    if hx is None:
        print(" HX711 not ready")
        return 0.0

    # спроба зчитати з файлу
    saved = load_zero_point()
    if saved is not None:
        zero_point = saved
        return saved

    # якщо файлу нема — робимо новий замір
    try:
        print("Calculating new zero point...")
        vals = [hx.get_value() for _ in range(10)]
        zero_point = sum(vals) / len(vals)
        save_zero_point(zero_point)
        return zero_point
    except Exception as e:
        print("Zero calc error:", e)
        return 0.0

def read_weight():
    if hx is None:
        return 0.0
    try:
        values = [hx.get_value() for _ in range(3)]  # усереднення 3 вибірок
        avg = sum(values) / len(values)
        adjusted = avg - zero_point
        return round(adjusted / CALIBRATION_FACTOR, 2)
    except Exception as e:
        print("Weight read error:", e)
        return 0.0

def start_monitor():
    """Постійно перевіряє вагу раз на 2 сек"""
    global check_timer, weight_dropped
    stop_monitor()
    weight_dropped = False
    print("Weight monitor started")

    def handler(timer):
        global weight_dropped, last_weight
        w = read_weight()
        last_weight = w
        print(f" Weight: {w} kg")

        # Якщо вага менше 0.1 кг — сир знято
        if w < 0.1:
            if not weight_dropped:
                print(" Weight dropped → cheese removed detected")
            weight_dropped = True

    check_timer = Timer(-1)
    check_timer.init(period=2000, mode=Timer.PERIODIC, callback=handler)

def stop_monitor():
    global check_timer
    if check_timer:
        try:
            check_timer.deinit()
        except:
            pass
        check_timer = None
