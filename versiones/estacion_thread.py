import threading

from modelos.estacion import EstacionAmbiental


class EstacionThread(threading.Thread):

    def __init__(
        self,
        estacion,
        buffer_mediciones,
        lock,
        barrier,
        ciclos
    ):
        super().__init__()

        self.estacion = estacion
        self.buffer_mediciones = buffer_mediciones
        self.lock = lock
        self.barrier = barrier
        self.ciclos = ciclos

    def run(self):

        for ciclo in range(1, self.ciclos + 1):

            mediciones = (
                self.estacion.generar_mediciones()
            )

            with self.lock:
                for medicion in mediciones:
                    self.buffer_mediciones.append(medicion)

            self.barrier.wait()