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

- Elegir la versión con los botones (una de las 4 o "Comparar las 4 versiones"), el número de hilos, de PCs, la **llegada de los estudiantes** y la velocidad, y pulsar **Ejecutar**.
- **Llegada simultánea:** todos piden PC en el mismo instante (peor caso, repetible). **Llegada escalonada:** cada estudiante llega en un momento al azar entre 0 y 100 ms (más parecido a la realidad; la carrera solo ocurre si dos coinciden, y aparece casi siempre con más hilos).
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

Un resultado `CARRERA` indica un contador negativo (versión básica) o, en la versión compleja, una PC sobrescrita por otro hilo o la liberación de una PC que ya no pertenecía al hilo. Cada operación muestra además su tiempo en ms desde el inicio.

## Estructura
```
main.py               clases del recurso, hilos y menú por consola (python main.py; opción 7 cambia la llegada)
app.py                servidor Flask
templates/index.html  página de la interfaz
requirements.txt
```