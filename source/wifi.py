import network, socket, time, machine, ujson
from .device import get_device_key

WIFI_FILE = "wifi.json"

def load_wifi():
    try:
        with open(WIFI_FILE, "r") as f:
            return ujson.load(f)
    except:
        return None

def save_wifi(ssid, password):
    with open(WIFI_FILE, "w") as f:
        ujson.dump({"ssid": ssid, "password": password}, f)

def url_decode(s):
    return s.replace("%21", "!").replace("+", " ")

def connect_wifi():
    creds = load_wifi()
    sta = network.WLAN(network.STA_IF)
    ap = network.WLAN(network.AP_IF)

    if creds:
        print(" Trying saved WiFi:", creds["ssid"])
        sta.active(True)
        sta.connect(creds["ssid"], creds["password"])
        for _ in range(20):
            if sta.isconnected():
                print("Connected:", sta.ifconfig())
                ap.active(False)
                return True
            time.sleep(0.5)
        print("❌ Failed to connect")

    ap.active(True)
    ap.config(essid="PicoSetup", password="12345678")
    print(" AP started:", ap.ifconfig())
    return False

def start_config_server():
    ap = network.WLAN(network.AP_IF)
    addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]
    s = socket.socket()
    s.bind(addr)
    s.listen(1)
    device_key = get_device_key()
    print(" Connect to WiFi AP 'PicoSetup' and go to http://192.168.4.1")

    while True:
        # Скануємо доступні мережі при кожному відкритті сторінки
        sta = network.WLAN(network.STA_IF)
        sta.active(True)
        nets = sta.scan()
        ssid_options = "".join(
            f'<option value="{net[0].decode()}">{net[0].decode()} ({net[3]} dBm)</option>'
            for net in nets
        )

        cl, addr = s.accept()
        req = cl.recv(1024).decode()
        if "ssid=" in req:
            try:
                params = req.split("ssid=")[1].split(" ")[0]
                ssid, password = params.split("&pwd=")
                ssid, password = url_decode(ssid), url_decode(password)
                save_wifi(ssid, password)
                cl.send("HTTP/1.0 200 OK\r\n\r\nSaved! Reboot Pico.")
                cl.close()
                time.sleep(2)
                machine.reset()
            except:
                cl.send("HTTP/1.0 200 OK\r\n\r\nError parsing")
                cl.close()
        else:
            page = f"""HTTP/1.0 200 OK\r\nContent-type: text/html\r\n\r\n
            <html>
            <head>
              <meta name="viewport" content="width=device-width, initial-scale=1.0">
              <style>
                body {{
                  display: flex;
                  justify-content: center;
                  align-items: center;
                  height: 100vh;
                  font-family: Arial, sans-serif;
                }}
                .container {{
                  text-align: center;
                  border: 2px solid #333;
                  padding: 20px;
                  border-radius: 10px;
                  box-shadow: 2px 2px 10px rgba(0,0,0,0.3);
                }}
                input, select {{
                  padding: 6px;
                  margin: 8px;
                }}
                input[type=submit] {{
                  background: #4CAF50;
                  color: white;
                  border: none;
                  border-radius: 5px;
                  cursor: pointer;
                  padding: 8px 16px;
                }}
                input[type=submit]:hover {{
                  background: #45a049;
                }}
              </style>
              <script>
                function togglePassword() {{
                  var pwd = document.getElementById('pwd');
                  pwd.type = (pwd.type === 'password') ? 'text' : 'password';
                }}
              </script>
            </head>
            <body>
              <div class="container">
                <h2>Setup WiFi</h2>
                <form>
                  SSID: <select name="ssid">{ssid_options}</select><br>
                  Password: <input id="pwd" name="pwd" type="password"><br>
                  <input type="checkbox" onclick="togglePassword()"> Show password<br><br>
                  <input type="submit" value="Save">
                </form>
                <p style="color:red"><b>Device Key: {device_key}</b></p>
              </div>
            </body>
            </html>"""
            cl.send(page)
            cl.close()
