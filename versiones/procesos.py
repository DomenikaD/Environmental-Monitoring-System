import multiprocessing
import time
import queue

from modelos.alerta import AlertaAmbiental
from control.analizador import AnalizadorDatos
from versiones.estacion_proceso import ejecutar_estacion


class ControladorProcesos:

    TEMPERATURA_MAX = 35
    HUMEDAD_MIN = 20
    CO2_MAX = 800
    PM25_MAX = 50
    PM10_MAX = 100

    def __init__(self, num_estaciones=4):
        
        zonas = [
            "Centro Histórico",
            "El Ejido",
            "Totoracocha",
            "Baños",
            "Misicata",
            "Ricaurte",
            "Sinincay",
            "Yanuncay",
            "Bellavista",
            "Nulti",
            "Sayausí",
            "Monay"
        ]
        
        self.estaciones = []
        
        for i in range(num_estaciones):
            # Corregido: Se añade como una tupla explícita
            self.estaciones.append(
                (f"E{i + 1}", zonas[i])
            )

        self.analizador = AnalizadorDatos()
        self.mediciones = []
        self.alertas = []

    def verificar_alerta(self, medicion):

        if (
            medicion.variable == "Temperatura"
            and medicion.valor > self.TEMPERATURA_MAX
        ):
            return AlertaAmbiental(
                medicion.zona,
                medicion.variable,
                medicion.valor,
                "Temperatura elevada"
            )

        if (
            medicion.variable == "Humedad"
            and medicion.valor < self.HUMEDAD_MIN
        ):
            return AlertaAmbiental(
                medicion.zona,
                medicion.variable,
                medicion.valor,
                "Humedad crítica"
            )

        if (
            medicion.variable == "CO2"
            and medicion.valor > self.CO2_MAX
        ):
            return AlertaAmbiental(
                medicion.zona,
                medicion.variable,
                medicion.valor,
                "CO2 elevado"
            )

        if (
            medicion.variable == "PM2.5"
            and medicion.valor > self.PM25_MAX
        ):
            return AlertaAmbiental(
                medicion.zona,
                medicion.variable,
                medicion.valor,
                "PM2.5 elevado"
            )

        if (
            medicion.variable == "PM10"
            and medicion.valor > self.PM10_MAX
        ):
            return AlertaAmbiental(
                medicion.zona,
                medicion.variable,
                medicion.valor,
                "PM10 elevado"
            )

        return None

    def ejecutar(self, ciclos=10):

        inicio = time.perf_counter()
        cola = multiprocessing.Queue()
        eventos_fin = []
        procesos = []

        for id_estacion, zona in self.estaciones:

            evento_fin = multiprocessing.Event()

            proceso = multiprocessing.Process(
                target=ejecutar_estacion,
                args=(
                    id_estacion,
                    zona,
                    ciclos,
                    cola,
                    evento_fin
                )
            )

            procesos.append(proceso)
            eventos_fin.append(evento_fin)
            proceso.start()

        while any(
            not evento.is_set()
            for evento in eventos_fin
        ) or not cola.empty():

            try:
                ciclo, medicion = cola.get(
                    timeout=0.1
                )
            except queue.Empty:
                continue

            self.mediciones.append(medicion)

            print(f"[CICLO {ciclo}] {medicion}")

            alerta = self.verificar_alerta(medicion)

            if alerta:
                self.alertas.append(alerta)
                print(f"[CICLO {ciclo}] {alerta}")

        for proceso in procesos:
            proceso.join()

        resultado = self.analizador.procesar(self.mediciones)
        tiempo_total = time.perf_counter() - inicio
        tiempo_promedio_ciclo = round(
            tiempo_total / ciclos,
            4
        )

        return {
            "resultado": resultado,
            "alertas": len(self.alertas),
            "tiempo": round(tiempo_total, 4),
            "tiempo_promedio_ciclo": tiempo_promedio_ciclo
        }