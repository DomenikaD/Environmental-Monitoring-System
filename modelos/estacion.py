import random
from modelos.medicion import Medicion


class EstacionAmbiental:

    def __init__(self, id_estacion, zona):

        self.id_estacion = id_estacion
        self.zona = zona
        self.estado = "Activa"

    def set_estado(self, estado):

        self.estado = estado

    def generar_mediciones(self):

        mediciones = []

        temperatura = round(
            random.uniform(15, 40),
            2
        )

        humedad = round(
            random.uniform(10, 90),
            2
        )

        co2 = round(
            random.uniform(300, 1200),
            2
        )

        pm25 = round(
            random.uniform(5, 100),
            2
        )

        pm10 = round(
            random.uniform(10, 150),
            2
        )

        mediciones.append(
            Medicion(
                self.id_estacion,
                self.zona,
                "Temperatura",
                temperatura
            )
        )

        mediciones.append(
            Medicion(
                self.id_estacion,
                self.zona,
                "Humedad",
                humedad
            )
        )

        mediciones.append(
            Medicion(
                self.id_estacion,
                self.zona,
                "CO2",
                co2
            )
        )

        mediciones.append(
            Medicion(
                self.id_estacion,
                self.zona,
                "PM2.5",
                pm25
            )
        )

        mediciones.append(
            Medicion(
                self.id_estacion,
                self.zona,
                "PM10",
                pm10
            )
        )

        return mediciones