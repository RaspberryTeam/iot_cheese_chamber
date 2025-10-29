import ujson

MODES_FILE = "modes.json"

def load_modes():
    try:
        with open(MODES_FILE, "r") as f:
            return ujson.load(f)
    except:
        print("⚠️ No modes found")
        return []

def choose_mode():
    """Повертає перший режим з файлу (якщо є)"""
    modes = load_modes()
    if not modes:
        return None
    return modes[0]

