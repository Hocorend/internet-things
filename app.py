from flask import Flask, jsonify, request

from config import HOST, PORT
from garland import MODES, Garland

app = Flask(__name__, static_folder="static", static_url_path="")
app.json.ensure_ascii = False
garland = Garland()


@app.get("/api/status")
def api_status():
    return jsonify(garland.state())


@app.post("/api/on")
def api_on():
    garland.set_mode("on")
    return jsonify(garland.state())


@app.post("/api/off")
def api_off():
    garland.set_mode("off")
    return jsonify(garland.state())


@app.post("/api/mode")
def api_mode():
    data = request.get_json(silent=True)
    mode = data.get("mode") if isinstance(data, dict) else None
    if mode not in MODES:
        return (
            jsonify({"error": f"Неизвестный режим {mode!r}. Доступные: {', '.join(MODES)}", "modes": list(MODES)}),
            400,
        )
    garland.set_mode(mode)
    return jsonify(garland.state())


@app.get("/")
def index():
    return app.send_static_file("index.html")


if __name__ == "__main__":
    print("GPIO:", "эмулятор" if garland.emulator else "реальные пины")
    print(f"Сервер запущен: http://0.0.0.0:{PORT}")
    app.run(host=HOST, port=PORT)
