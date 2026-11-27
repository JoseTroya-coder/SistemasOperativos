import threading
import time
import random


class RecursoBasicoSinSync:
    nombre = "BÁSICO SIN SINCRONIZACIÓN"
    etiqueta = "[SIN SYNC]"
    demora = 0.01

    def __init__(self, total_pcs):
        self.total_pcs = total_pcs
        self.computadoras_disponibles = total_pcs
        self.registro_pc = {}
        self.carreras = []
        self.eventos = []
        self.t0 = time.time()

    def registrar(self, usuario_id, operacion, antes, resultado, despues):
        self.eventos.append({"t": round((time.time() - self.t0) * 1000), "hilo": usuario_id, "operacion": operacion, "antes": antes, "resultado": resultado, "despues": despues})
        print(f"{self.etiqueta} {usuario_id} | {operacion} | antes: {antes} | {resultado} | después: {despues}")

    def estado(self):
        return f"Disponibles={self.computadoras_disponibles}"

    def reservar_pc(self, usuario_id):
        antes = self.estado()
        if self.computadoras_disponibles > 0:
            pc_objetivo = f"PC_{self.computadoras_disponibles:02d}"
            time.sleep(self.demora)
            self.computadoras_disponibles -= 1
            duenos = [u for u, pc in list(self.registro_pc.items()) if pc == pc_objetivo]
            self.registro_pc[usuario_id] = pc_objetivo
            resultado = f"obtuvo {pc_objetivo}"
            if self.computadoras_disponibles < 0:
                detalle = f"{pc_objetivo} también es de {', '.join(duenos)}" if duenos else f"contador negativo ({self.computadoras_disponibles})"
                resultado = f"CARRERA: {detalle}"
                self.carreras.append(usuario_id)
            self.registrar(usuario_id, "RESERVAR", antes, resultado, self.estado())
            return pc_objetivo
        self.registrar(usuario_id, "RESERVAR", antes, "sin disponibilidad", self.estado())
        return None

    def liberar_pc(self, usuario_id):
        antes = self.estado()
        if usuario_id in self.registro_pc:
            pc_lib = self.registro_pc.pop(usuario_id)
            self.computadoras_disponibles += 1
            self.registrar(usuario_id, "LIBERAR", antes, f"liberó {pc_lib}", self.estado())

    def estado_final(self):
        return f"computadoras_disponibles={self.computadoras_disponibles}, registro_pc={self.registro_pc}"


class RecursoBasicoSincronizado(RecursoBasicoSinSync):
    nombre = "BÁSICO SINCRONIZADO CON MUTEX (Lock)"
    etiqueta = "[BASICO SINC]"
    demora = 0.005

    def __init__(self, total_pcs):
        super().__init__(total_pcs)
        self.lock = threading.Lock()

    def reservar_pc(self, usuario_id):
        with self.lock:
            return super().reservar_pc(usuario_id)

    def liberar_pc(self, usuario_id):
        with self.lock:
            super().liberar_pc(usuario_id)


class LaboratorioManager:
    nombre = "COMPLEJO SIN LOCK"
    etiqueta = "[COMPLEJO SIN SYNC]"

    def __init__(self, lista_pcs):
        self.estado_computadoras = {
            pc: {"estado": "disponible", "usuario_id": None, "tiempo_inicio": None}
            for pc in lista_pcs
        }
        self.lock = threading.Lock()
        self.carreras = []
        self.eventos = []
        self.t0 = time.time()

    def registrar(self, usuario_id, operacion, antes, resultado, despues):
        self.eventos.append({"t": round((time.time() - self.t0) * 1000), "hilo": usuario_id, "operacion": operacion, "antes": antes, "resultado": resultado, "despues": despues})
        print(f"{self.etiqueta} {usuario_id} | {operacion} | antes: {antes} | {resultado} | después: {despues}")

    def estado(self):
        return ", ".join(f"{pc}:{d['usuario_id'] or 'libre'}" for pc, d in self.estado_computadoras.items())

    def asignar_computadora(self, usuario_id):
        antes = self.estado()
        for pc_id, datos in self.estado_computadoras.items():
            if datos["estado"] == "disponible":
                time.sleep(0.01)
                usuario_previo = datos["usuario_id"]
                datos["estado"] = "ocupado"
                datos["usuario_id"] = usuario_id
                datos["tiempo_inicio"] = time.time()
                resultado = f"obtuvo {pc_id}"
                if usuario_previo is not None:
                    resultado = f"CARRERA: sobrescribió a {usuario_previo} en {pc_id}"
                    self.carreras.append(usuario_id)
                self.registrar(usuario_id, "ASIGNAR", antes, resultado, self.estado())
                return pc_id
        self.registrar(usuario_id, "ASIGNAR", antes, "no hay estaciones libres", self.estado())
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
        self.registrar(usuario_id, "LIBERAR", antes, resultado, self.estado())

    def estado_final(self):
        return self.estado_computadoras


class LaboratorioManagerSincronizado(LaboratorioManager):
    nombre = "COMPLEJO SINCRONIZADO CON MUTEX (Lock)"
    etiqueta = "[COMPLEJO SINC]"

    def asignar_computadora(self, usuario_id):
        with self.lock:
            return super().asignar_computadora(usuario_id)

    def liberar_computadora(self, pc_id, usuario_id):
        with self.lock:
            super().liberar_computadora(pc_id, usuario_id)


class UsuarioThread(threading.Thread):
    def __init__(self, usuario_id, recurso, modo="basico", demora_inicial=None):
        super().__init__()
        self.id_usuario = usuario_id
        self.recurso = recurso
        self.modo = modo
        self.demora_inicial = demora_inicial

    def run(self):
        if self.demora_inicial is not None:
            time.sleep(self.demora_inicial)
        else:
            time.sleep(random.uniform(0.005, 0.03))

        if self.modo == "basico":
            pc = self.recurso.reservar_pc(self.id_usuario)
            if pc:
                time.sleep(random.uniform(0.02, 0.05))
                self.recurso.liberar_pc(self.id_usuario)
        elif self.modo == "complejo":
            pc_asignada = self.recurso.asignar_computadora(self.id_usuario)
            if pc_asignada:
                time.sleep(random.uniform(0.02, 0.05))
                self.recurso.liberar_computadora(pc_asignada, self.id_usuario)


VERSIONES = [
    (RecursoBasicoSinSync, "basico"),
    (RecursoBasicoSincronizado, "basico"),
    (LaboratorioManager, "complejo"),
    (LaboratorioManagerSincronizado, "complejo"),
]


def ejecutar(opcion, hilos, pcs, llegada="simultanea"):
    clase, modo = VERSIONES[opcion]
    recurso = clase(pcs) if modo == "basico" else clase([f"PC_{i:02d}" for i in range(1, pcs + 1)])
    print("\n" + "=" * 65)
    print(f" {clase.nombre} ({hilos} hilos, {pcs} PCs)")
    print("=" * 65)
    usuarios = [UsuarioThread(f"Est_{i}", recurso, modo=modo,
                              demora_inicial=0.01 if llegada == "simultanea" else random.uniform(0, 0.1))
                for i in range(hilos)]
    recurso.t0 = time.time()
    for u in usuarios:
        u.start()
    for u in usuarios:
        u.join()
    print("Estado final del recurso:", recurso.estado_final())
    veredicto = "ÍNTEGRO" if not recurso.carreras else "CORRUPTO"
    print(f"Carreras detectadas: {len(recurso.carreras)} -> {veredicto}")
    return {"nombre": clase.nombre, "etiqueta": clase.etiqueta, "hilos": hilos, "pcs": pcs, "llegada": llegada, "eventos": recurso.eventos,
            "estado_final": recurso.estado_final(), "carreras": len(recurso.carreras), "veredicto": veredicto}


def pedir(mensaje, actual):
    valor = input(f"{mensaje} [{actual}]: ").strip()
    return int(valor) if valor.isdigit() and int(valor) > 0 else actual


if __name__ == "__main__":
    hilos, pcs, llegada = 3, 1, "simultanea"
    while True:
        print(f"\n--- LABORATORIO DE COMPUTACIÓN ({hilos} hilos, {pcs} PCs, llegada {llegada}) ---")
        print("1. Básico sin sincronización")
        print("2. Básico sincronizado con Lock")
        print("3. Complejo sin Lock")
        print("4. Complejo sincronizado con Lock")
        print("5. Comparar las 4 versiones")
        print("6. Configurar hilos y PCs")
        print("7. Cambiar llegada (simultánea / escalonada)")
        print("0. Salir")
        opcion = input("Opción: ").strip()
        if opcion in ("1", "2", "3", "4"):
            ejecutar(int(opcion) - 1, hilos, pcs, llegada)
        elif opcion == "5":
            resumen = [ejecutar(i, hilos, pcs, llegada) for i in range(4)]
            print("\n=== RESUMEN ===")
            for r in resumen:
                print(f"{r['nombre']:<40} | carreras: {r['carreras']} | {r['veredicto']}")
        elif opcion == "6":
            hilos = max(2, pedir("Número de hilos", hilos))
            pcs = pedir("Número de PCs", pcs)
        elif opcion == "7":
            llegada = "escalonada" if llegada == "simultanea" else "simultanea"
        elif opcion == "0":
            break