import math
import random
import threading
import time


def texto_obtuvo(pc, intentos, espera_ms):
    return f"obtuvo {pc}" + (f" tras {intentos} intentos ({espera_ms} ms de espera)" if intentos > 1 else "")


class RecursoBase:
    def __init__(self):
        self.carreras = []
        self.eventos = []
        self.meta = threading.Lock()
        self.detenido = threading.Event()
        self.en_uso = 0
        self.esperando = 0
        self.atendidos = 0
        self.max_simultaneos = 0
        self.t0 = self.ultimo_evento = time.time()

    def registrar(self, usuario_id, operacion, antes, resultado, despues, uso=0, espera=0):
        with self.meta:
            self.en_uso += uso
            self.esperando += espera
            self.max_simultaneos = max(self.max_simultaneos, self.en_uso)
            if uso < 0:
                self.atendidos += 1
            self.ultimo_evento = time.time()
            self.eventos.append({"t": round((self.ultimo_evento - self.t0) * 1000), "hilo": usuario_id, "operacion": operacion,
                                 "antes": antes, "resultado": resultado, "despues": despues,
                                 "en_uso": self.en_uso, "esperando": self.esperando})
        print(f"{self.etiqueta} {usuario_id} | {operacion} | antes: {antes} | {resultado} | después: {despues}")

    def abandonar(self, usuario_id):
        estado = self.estado()
        self.registrar(usuario_id, "RESERVAR", estado, "ABORTADO: tope de seguridad, sigue sin PC", estado, espera=-1)

    def estancado(self):
        return self.en_uso == 0 and self.esperando > 0 and time.time() - self.ultimo_evento > 2


class RecursoBasicoSinSync(RecursoBase):
    nombre = "BÁSICO SIN SINCRONIZACIÓN"
    etiqueta = "[SIN SYNC]"
    demora = 0.01

    def __init__(self, total_pcs):
        super().__init__()
        self.total_pcs = total_pcs
        self.computadoras_disponibles = total_pcs
        self.registro_pc = {}

    def estado(self):
        return f"Disponibles={self.computadoras_disponibles}"

    def reservar_pc(self, usuario_id, intentos=1, espera_ms=0):
        antes = self.estado()
        if self.computadoras_disponibles > 0:
            ocupadas = list(self.registro_pc.values())
            libres = [f"PC_{i:02d}" for i in range(1, self.total_pcs + 1) if f"PC_{i:02d}" not in ocupadas]
            pc_objetivo = libres[0] if libres else f"PC_{self.computadoras_disponibles:02d}"
            time.sleep(self.demora)
            self.computadoras_disponibles -= 1
            duenos = [u for u, pc in list(self.registro_pc.items()) if pc == pc_objetivo]
            self.registro_pc[usuario_id] = pc_objetivo
            resultado = texto_obtuvo(pc_objetivo, intentos, espera_ms)
            if self.computadoras_disponibles < 0:
                detalle = f"{pc_objetivo} también es de {', '.join(duenos)}" if duenos else f"contador negativo ({self.computadoras_disponibles})"
                resultado = f"CARRERA: {detalle}"
                self.carreras.append(usuario_id)
            self.registrar(usuario_id, "RESERVAR", antes, resultado, self.estado(), uso=1, espera=-1 if intentos > 1 else 0)
            return pc_objetivo
        if intentos == 1:
            self.registrar(usuario_id, "RESERVAR", antes, "EN ESPERA: sin disponibilidad", self.estado(), espera=1)
        return None

    def liberar_pc(self, usuario_id):
        antes = self.estado()
        if usuario_id in self.registro_pc:
            pc_lib = self.registro_pc.pop(usuario_id)
            leido = self.computadoras_disponibles
            time.sleep(self.demora)
            perdida = self.computadoras_disponibles != leido
            self.computadoras_disponibles = leido + 1
            resultado = f"liberó {pc_lib}"
            if perdida:
                resultado = f"CARRERA: actualización perdida al liberar {pc_lib}"
                self.carreras.append(usuario_id)
            self.registrar(usuario_id, "LIBERAR", antes, resultado, self.estado(), uso=-1)

    def estado_final(self):
        return f"computadoras_disponibles={self.computadoras_disponibles}, registro_pc={self.registro_pc}"

    def esta_libre(self):
        return self.computadoras_disponibles == self.total_pcs and not self.registro_pc


class RecursoBasicoSincronizado(RecursoBasicoSinSync):
    nombre = "BÁSICO SINCRONIZADO CON MUTEX (Lock)"
    etiqueta = "[BASICO SINC]"
    demora = 0.005

    def __init__(self, total_pcs):
        super().__init__(total_pcs)
        self.lock = threading.Lock()

    def reservar_pc(self, usuario_id, intentos=1, espera_ms=0):
        with self.lock:
            return super().reservar_pc(usuario_id, intentos, espera_ms)

    def liberar_pc(self, usuario_id):
        with self.lock:
            super().liberar_pc(usuario_id)


class LaboratorioManager(RecursoBase):
    nombre = "COMPLEJO SIN LOCK"
    etiqueta = "[COMPLEJO SIN SYNC]"

    def __init__(self, lista_pcs):
        super().__init__()
        self.estado_computadoras = {
            pc: {"estado": "disponible", "usuario_id": None, "tiempo_inicio": None}
            for pc in lista_pcs
        }
        self.lock = threading.Lock()

    def estado(self):
        return ", ".join(f"{pc}:{d['usuario_id'] or 'libre'}" for pc, d in self.estado_computadoras.items())

    def asignar_computadora(self, usuario_id, intentos=1, espera_ms=0):
        antes = self.estado()
        for pc_id, datos in self.estado_computadoras.items():
            if datos["estado"] == "disponible":
                time.sleep(0.01)
                usuario_previo = datos["usuario_id"]
                datos["estado"] = "ocupado"
                datos["usuario_id"] = usuario_id
                datos["tiempo_inicio"] = time.time()
                resultado = texto_obtuvo(pc_id, intentos, espera_ms)
                if usuario_previo is not None:
                    resultado = f"CARRERA: sobrescribió a {usuario_previo} en {pc_id}"
                    self.carreras.append(usuario_id)
                self.registrar(usuario_id, "ASIGNAR", antes, resultado, self.estado(), uso=1, espera=-1 if intentos > 1 else 0)
                return pc_id
        if intentos == 1:
            self.registrar(usuario_id, "ASIGNAR", antes, "EN ESPERA: no hay estaciones libres", self.estado(), espera=1)
        return None

    def liberar_computadora(self, pc_id, usuario_id):
        antes = self.estado()
        datos = self.estado_computadoras[pc_id]
        if datos["usuario_id"] == usuario_id:
            datos["estado"] = "disponible"
            datos["usuario_id"] = None
            datos["tiempo_inicio"] = None
            resultado = f"liberó {pc_id}"
        else:
            resultado = f"CARRERA: {pc_id} ya no era suya"
            self.carreras.append(usuario_id)
        self.registrar(usuario_id, "LIBERAR", antes, resultado, self.estado(), uso=-1)

    def estado_final(self):
        return self.estado_computadoras

    def esta_libre(self):
        return all(d["estado"] == "disponible" and d["usuario_id"] is None for d in self.estado_computadoras.values())


class LaboratorioManagerSincronizado(LaboratorioManager):
    nombre = "COMPLEJO SINCRONIZADO CON MUTEX (Lock)"
    etiqueta = "[COMPLEJO SINC]"

    def asignar_computadora(self, usuario_id, intentos=1, espera_ms=0):
        with self.lock:
            return super().asignar_computadora(usuario_id, intentos, espera_ms)

    def liberar_computadora(self, pc_id, usuario_id):
        with self.lock:
            super().liberar_computadora(pc_id, usuario_id)


class UsuarioThread(threading.Thread):
    def __init__(self, usuario_id, recurso, modo, demora_inicial, uso_min, uso_max):
        super().__init__(daemon=True)
        self.id_usuario = usuario_id
        self.recurso = recurso
        self.modo = modo
        self.demora_inicial = demora_inicial
        self.uso_min = uso_min
        self.uso_max = uso_max

    def pedir_pc(self, intentos, espera_ms):
        if self.modo == "basico":
            return self.recurso.reservar_pc(self.id_usuario, intentos, espera_ms)
        return self.recurso.asignar_computadora(self.id_usuario, intentos, espera_ms)

    def run(self):
        time.sleep(self.demora_inicial)
        intentos, inicio_espera, pc = 0, None, None
        while not self.recurso.detenido.is_set():
            intentos += 1
            espera_ms = round((time.time() - inicio_espera) * 1000) if inicio_espera else 0
            pc = self.pedir_pc(intentos, espera_ms)
            if pc:
                break
            if inicio_espera is None:
                inicio_espera = time.time()
            time.sleep(random.uniform(0.005, 0.02))
        if not pc:
            if inicio_espera is not None:
                self.recurso.abandonar(self.id_usuario)
            return
        time.sleep(random.uniform(self.uso_min, self.uso_max))
        if self.modo == "basico":
            self.recurso.liberar_pc(self.id_usuario)
        else:
            self.recurso.liberar_computadora(pc, self.id_usuario)


VERSIONES = [
    (RecursoBasicoSinSync, "basico"),
    (RecursoBasicoSincronizado, "basico"),
    (LaboratorioManager, "complejo"),
    (LaboratorioManagerSincronizado, "complejo"),
]


def ejecutar(opcion, hilos, pcs, llegada="simultanea", uso_min=100, uso_max=300, tope=True):
    clase, modo = VERSIONES[opcion]
    recurso = clase(pcs) if modo == "basico" else clase([f"PC_{i:02d}" for i in range(1, pcs + 1)])
    print("\n" + "=" * 65)
    print(f" {clase.nombre} ({hilos} hilos, {pcs} PCs, uso {uso_min}-{uso_max} ms)")
    print("=" * 65)
    usuarios = [UsuarioThread(f"Est_{i}", recurso, modo,
                              0.01 if llegada == "simultanea" else random.uniform(0, 0.1),
                              uso_min / 1000, uso_max / 1000)
                for i in range(hilos)]
    limite = max(10, 3 * math.ceil(hilos / pcs) * uso_max / 1000)
    recurso.t0 = recurso.ultimo_evento = inicio = time.time()
    for u in usuarios:
        u.start()
    abortado, motivo = False, ""
    while any(u.is_alive() for u in usuarios):
        time.sleep(0.02)
        if tope:
            if time.time() - inicio > limite:
                abortado, motivo = True, f"se superó el tiempo máximo de {limite:.0f} s"
            elif recurso.estancado():
                abortado, motivo = True, "hilos esperando y ninguno usa una PC: el recurso quedó inconsistente"
            if abortado:
                recurso.detenido.set()
                break
    for u in usuarios:
        u.join()
    if abortado:
        veredicto = "ABORTADO"
    elif recurso.carreras or recurso.max_simultaneos > pcs or not recurso.esta_libre() or recurso.atendidos < hilos:
        veredicto = "CORRUPTO"
    else:
        veredicto = "ÍNTEGRO"
    tiempo_ms = max((e["t"] for e in recurso.eventos), default=0)
    print("Estado final del recurso:", recurso.estado_final())
    print(f"Atendidos: {recurso.atendidos}/{hilos} | Máx. simultáneos: {recurso.max_simultaneos}/{pcs} | Tiempo: {tiempo_ms} ms")
    if abortado:
        print(f"ABORTADO por tope de seguridad: {motivo}")
    print(f"Carreras detectadas: {len(recurso.carreras)} -> {veredicto}")
    return {"nombre": clase.nombre, "etiqueta": clase.etiqueta, "hilos": hilos, "pcs": pcs, "llegada": llegada,
            "uso_min": uso_min, "uso_max": uso_max, "eventos": recurso.eventos, "estado_final": recurso.estado_final(),
            "carreras": len(recurso.carreras), "max_simultaneos": recurso.max_simultaneos, "atendidos": recurso.atendidos,
            "tiempo_ms": tiempo_ms, "abortado": abortado, "motivo": motivo, "veredicto": veredicto}


def pedir(mensaje, actual, minimo=1):
    valor = input(f"{mensaje} [{actual}]: ").strip()
    return int(valor) if valor.isdigit() and int(valor) >= minimo else actual


if __name__ == "__main__":
    hilos, pcs, llegada, uso_min, uso_max, tope = 4, 2, "simultanea", 100, 300, True
    while True:
        print(f"\n--- LABORATORIO DE COMPUTACIÓN ({hilos} hilos, {pcs} PCs, llegada {llegada}, uso {uso_min}-{uso_max} ms, tope {'sí' if tope else 'no'}) ---")
        print("1. Básico sin sincronización")
        print("2. Básico sincronizado con Lock")
        print("3. Complejo sin Lock")
        print("4. Complejo sincronizado con Lock")
        print("5. Comparar las 4 versiones")
        print("6. Configurar hilos y PCs")
        print("7. Cambiar llegada (simultánea / escalonada)")
        print("8. Configurar tiempo de uso de la PC (mín y máx en ms)")
        print("9. Activar / desactivar tope de seguridad")
        print("0. Salir")
        opcion = input("Opción: ").strip()
        if opcion in ("1", "2", "3", "4"):
            ejecutar(int(opcion) - 1, hilos, pcs, llegada, uso_min, uso_max, tope)
        elif opcion == "5":
            resumen = [ejecutar(i, hilos, pcs, llegada, uso_min, uso_max, tope) for i in range(4)]
            print("\n=== RESUMEN ===")
            for r in resumen:
                print(f"{r['nombre']:<40} | carreras: {r['carreras']} | máx. simultáneos: {r['max_simultaneos']}/{pcs} | {r['tiempo_ms']} ms | {r['veredicto']}")
        elif opcion == "6":
            hilos = max(2, pedir("Número de hilos", hilos))
            pcs = pedir("Número de PCs", pcs)
        elif opcion == "7":
            llegada = "escalonada" if llegada == "simultanea" else "simultanea"
        elif opcion == "8":
            uso_min = pedir("Uso mínimo (ms)", uso_min, 50)
            uso_max = max(uso_min, pedir("Uso máximo (ms)", uso_max, 50))
        elif opcion == "9":
            tope = not tope
        elif opcion == "0":
            break