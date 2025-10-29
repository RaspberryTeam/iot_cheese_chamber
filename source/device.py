import ujson, urandom

DEVICE_FILE = "device.json"

def load_device_key():
    try:
        with open(DEVICE_FILE, "r") as f:
            return ujson.load(f)["key"]
    except:
        return None

def save_device_key(key):
    with open(DEVICE_FILE, "w") as f:
        ujson.dump({"key": key}, f)

def generate_device_key():
    chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    key = "".join(chars[urandom.getrandbits(8) % len(chars)] for _ in range(4))
    save_device_key(key)
    return key

def get_device_key():
    return load_device_key() or generate_device_key()
