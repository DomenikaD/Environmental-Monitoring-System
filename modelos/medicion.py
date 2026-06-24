from datetime import datetime


class Medicion:
    def __init__(self, estacion, zona, variable, valor):
        self.estacion = estacion
        self.zona = zona
        self.variable = variable
        self.valor = valor
        self.timestamp = datetime.now()

    def __str__(self):
        return (
            f"[{self.timestamp.strftime('%H:%M:%S')}] "
            f"{self.estacion} | "
            f"{self.zona} | "
            f"{self.variable}: {self.valor}"
        )