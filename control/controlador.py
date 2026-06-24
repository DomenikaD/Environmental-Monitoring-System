import time

from modelos.estacion import EstacionAmbiental
from modelos.alerta import AlertaAmbiental
from control.analizador import AnalizadorDatos


class ControladorMonitoreo:

    TEMPERATURA_MAX = 35
    HUMEDAD_MIN = 20
    CO2_MAX = 800
    PM25_MAX = 50
    PM10_MAX = 100
    RUIDO_MAX = 85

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
            
            self.estaciones.append(
                EstacionAmbiental(
                    f"E{i+1}",
                    zonas[i]
                )
            )

        self.analizador = AnalizadorDatos()

        self.mediciones = []
        self.alertas = []
    
    def configurar_estaciones(self, cantidad):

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

        for i in range(cantidad):

            self.estaciones.append(
                EstacionAmbiental(
                    f"E{i+1}",
                    zonas[i]
                )
            )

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

        if (
            medicion.variable == "Ruido"
            and medicion.valor > self.RUIDO_MAX
        ):
            return AlertaAmbiental(
                medicion.zona,
                medicion.variable,
                medicion.valor,
                "Ruido excesivo"
            )

        return None

    def ejecutar_secuencial(self, ciclos=10):

        inicio = time.perf_counter()

        tiempos_ciclo = []

        for ciclo in range(ciclos):

            inicio_ciclo = time.perf_counter()

            print(
                f"\n===== CICLO {ciclo + 1} ====="
            )

            for estacion in self.estaciones:

                mediciones = (
                    estacion.generar_mediciones()
                )

                for medicion in mediciones:

                    self.mediciones.append(
                        medicion
                    )

                    print(
                        f"[CICLO {ciclo + 1}] {medicion}"
                    )

                    alerta = (
                        self.verificar_alerta(
                            medicion
                        )
                    )

                    if alerta:

                        self.alertas.append(
                            alerta
                        )

                        print(
                            f"[CICLO {ciclo + 1}] {alerta}"
                        )

            fin_ciclo = time.perf_counter()

            tiempos_ciclo.append(
                fin_ciclo - inicio_ciclo
            )

        resultado = (
            self.analizador.procesar(
                self.mediciones
            )
        )

        tiempo_total = (
            time.perf_counter()
            - inicio
        )

        tiempo_promedio_ciclo = (
            sum(tiempos_ciclo)
            / len(tiempos_ciclo)
        )

        salida = {
            "resultado": resultado,
            "alertas": len(self.alertas),
            "tiempo": round(
                tiempo_total,
                4
            ),
            "tiempo_promedio_ciclo": round(
                tiempo_promedio_ciclo,
                4
            )
        }

        print("\n=== RESUMEN ===")
        print(f"Tiempo: {salida['tiempo']} s")
        print(f"Alertas: {salida['alertas']}")
        print(f"Mediciones: {salida['resultado']['mediciones']}")
        print(f"Mediciones/s: {salida['resultado']['mediciones_por_segundo']}")

        return salida