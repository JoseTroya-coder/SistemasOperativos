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

- Elegir la versión (una de las 4 o "Comparar las 4 versiones"), el número de hilos y de PCs, la **llegada**, el **tiempo de uso de la PC** (mínimo y máximo en ms), el **tope de seguridad** y la velocidad, y pulsar **Ejecutar**. El botón **Saltar al final** completa la reproducción al instante.
- **Los hilos esperan:** si no hay PC libre, el estudiante queda `EN ESPERA` (se registra una vez) y reintenta cada 5 a 20 ms, fuera del Lock, hasta conseguir una PC. La usa un tiempo al azar entre el mínimo y el máximo y la libera. El hilo solo termina cuando completó su uso.
- **Llegada simultánea:** todos piden PC en el mismo instante (peor caso). **Llegada escalonada:** cada estudiante llega en un momento al azar entre 0 y 100 ms (más parecido a la realidad).
- **Tope de seguridad** (activo por defecto): sin Lock se puede perder una liberación y dejar hilos esperando para siempre. El tope aborta la ejecución si pasa el tiempo máximo (3 x techo(hilos/PCs) x uso máximo, mínimo 10 s) o si hay hilos esperando, nadie usa una PC y pasan 2 s sin actividad. La versión queda como ABORTADO. Con Lock nunca se activa.
- La salida aparece línea por línea en una consola dentro de la página: hilo, operación (RESERVAR / ASIGNAR / LIBERAR), estado antes, resultado y estado después. Verde = OK, amarillo = EN ESPERA, rojo = condición de carrera o abortado.
- El panel **Laboratorio en vivo** muestra el recurso en cada paso (contador o PCs con su dueño), la **fila de espera** y cuatro contadores: OK, En espera, Carreras y Máx. simult. (estudiantes usando PC a la vez / PCs que existen).
- Por cada versión hay una tabla con todas las operaciones y su tiempo en ms, y debajo: estado final del recurso, atendidos, máximo simultáneo, tiempo total, carreras y veredicto.
- **Veredicto:** ÍNTEGRO si no hubo carreras, nunca hubo más usuarios que PCs, todos fueron atendidos y el estado final es el inicial. CORRUPTO si falla alguna de esas condiciones. ABORTADO si actuó el tope.
- Al comparar, un gráfico de barras muestra las carreras, el máximo simultáneo, el tiempo y el veredicto de cada versión.

| Clase | Recurso compartido | Mecanismo |
|---|---|---|
| `RecursoBasicoSinSync` | Entero (`computadoras_disponibles`) | Ninguno |
| `RecursoBasicoSincronizado` | Entero | `threading.Lock` |
| `LaboratorioManager` | Diccionario (`estado_computadoras`) | Ninguno |
| `LaboratorioManagerSincronizado` | Diccionario | `threading.Lock` |

Un resultado `CARRERA` indica un contador negativo, una actualización del contador perdida al liberar (versión básica) o, en la versión compleja, una PC sobrescrita por otro hilo o la liberación de una PC que ya no pertenecía al hilo.

Limitación: la espera es por reintentos, así que no hay orden de llegada estricto; consigue la PC el hilo que reintenta primero cuando se libera una.

## Estructura
```
main.py               clases del recurso, hilos y menú por consola (python main.py)
app.py                servidor Flask
templates/index.html  página de la interfaz
requirements.txt
.gitignore
```