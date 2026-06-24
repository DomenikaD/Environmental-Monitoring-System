import threading
import time

from modelos.estacion import EstacionAmbiental
from modelos.alerta import AlertaAmbiental
from control.analizador import AnalizadorDatos
from versiones.estacion_thread import EstacionThread


class ControladorHilos:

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
            "Baños","Misicata",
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
            
            self.estaciones.append(
                EstacionAmbiental(
                    f"E{i + 1}",
                    zonas[i]
                )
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
                "PM2.5 elevada"
            )
        if (
            medicion.variable == "PM10"
            and medicion.valor > self.PM10_MAX
        ):
            return AlertaAmbiental(
                medicion.zona,
                medicion.variable,
                medicion.valor,
                "PM10 elevada"
            )

        return None

    def ejecutar(self, ciclos=10):

        inicio = time.perf_counter()

        buffer_mediciones = []

        lock = threading.Lock()

        barrier = threading.Barrier(
            len(self.estaciones)
        )

        threads = []

        for estacion in self.estaciones:

            hilo = EstacionThread(
                estacion,
                buffer_mediciones,
                lock,
                barrier,
                ciclos
            )

            threads.append(hilo)

            hilo.start()

        for hilo in threads:
            hilo.join()

        self.mediciones = buffer_mediciones

        print("\n===== EJECUCIÓN CON HILOS =====\n")

        for medicion in self.mediciones:

            print(
                f"{medicion}"
            )

            alerta = self.verificar_alerta(
                medicion
            )

            if alerta:

                self.alertas.append(
                    alerta
                )

                print(alerta)

        resultado = (
            self.analizador.procesar(
                self.mediciones
            )
        )

        tiempo_total = (
            time.perf_counter()
            - inicio
        )

        tiempo_promedio_ciclo = round(
            tiempo_total / ciclos,
            4
        )

        return {
            "resultado": resultado,
            "alertas": len(self.alertas),
            "tiempo": round(
                tiempo_total,
                4
            ),
            "tiempo_promedio_ciclo": tiempo_promedio_ciclo
        }