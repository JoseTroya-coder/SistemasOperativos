from flask import Flask, render_template, request, jsonify
from main import ejecutar, VERSIONES

app = Flask(__name__)


@app.route("/")
def index():
    nombres = [clase.nombre for clase, _ in VERSIONES]
    return render_template("index.html", nombres=nombres)


def entero(valor, defecto, minimo, maximo):
    try:
        return max(minimo, min(maximo, int(valor)))
    except (TypeError, ValueError):
        return defecto


@app.route("/api/ejecutar", methods=["POST"])
def api_ejecutar():
    datos = request.get_json()
    hilos = entero(datos.get("hilos"), 4, 2, 30)
    pcs = entero(datos.get("pcs"), 2, 1, 10)
    uso_min = entero(datos.get("uso_min"), 100, 50, 1000)
    uso_max = max(uso_min, entero(datos.get("uso_max"), 300, 50, 1000))
    tope = datos.get("tope", True) is not False
    version = datos.get("version", "todas")
    llegada = datos.get("llegada") if datos.get("llegada") in ("simultanea", "escalonada") else "simultanea"
    indices = range(len(VERSIONES)) if version == "todas" else [int(version)]
    resultados = []
    for i in indices:
        r = ejecutar(i, hilos, pcs, llegada, uso_min, uso_max, tope)
        r["estado_final"] = str(r["estado_final"])
        resultados.append(r)
    return jsonify(resultados)


if __name__ == "__main__":
    app.run(debug=True)