# Laboratorio de Computacion
Integrantes: Jose Troya y Eddy Lima  
Descripcion: Plataforma que organiza el uso de computadoras en un laboratorio académico, registrando disponibilidad y tiempos de utilización por parte de los estudiantes.

## Interfaz web (Flask)
Requiere Python 3 y Flask.

```bash
pip install -r requirements.txt
python app.py
```
Abrir http://127.0.0.1:5000 en el navegador.

- Elegir la versión con los botones (una de las 4 o "Comparar las 4 versiones"), el número de hilos, de PCs y la velocidad, y pulsar **Ejecutar**.
- La salida aparece línea por línea en una consola dentro de la página, con colores.
- El panel **Laboratorio en vivo** muestra el recurso en cada paso (contador o PCs con su dueño) y cuenta operaciones OK, rechazos y carreras.
- Al comparar, un gráfico de barras muestra las carreras de cada versión.
- Además, por cada versión se muestra una tabla con: hilo, operación (RESERVAR / ASIGNAR / LIBERAR), estado antes, resultado y estado después. Verde = OK, amarillo = rechazado, rojo = condición de carrera.
- Debajo de cada tabla: estado final del recurso, carreras detectadas y veredicto (ÍNTEGRO / CORRUPTO).
- Al comparar, primero aparece una tabla resumen con las 4 versiones.

| Clase | Recurso compartido | Mecanismo |
|---|---|---|
| `RecursoBasicoSinSync` | Entero (`computadoras_disponibles`) | Ninguno |
| `RecursoBasicoSincronizado` | Entero | `threading.Lock` |
| `LaboratorioManager` | Diccionario (`estado_computadoras`) | Ninguno |
| `LaboratorioManagerSincronizado` | Diccionario | `threading.Lock` |

Un resultado `CARRERA` indica una PC asignada a más de un hilo, un contador negativo, un registro sobrescrito o la liberación de una PC que ya no pertenecía al hilo.

## Estructura
```
main.py               clases del recurso, hilos y menú por consola (python main.py)
app.py                servidor Flask
templates/index.html  página de la interfaz
requirements.txt
```