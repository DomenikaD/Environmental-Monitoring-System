from datetime import datetime


class AlertaAmbiental:
    def __init__(self, zona, variable, valor, mensaje):
        self.zona = zona
        self.variable = variable
        self.valor = valor
        self.mensaje = mensaje
        self.timestamp = datetime.now()

    def __str__(self):
        return (
            f"[ALERTA] "
            f"{self.zona} | "
            f"{self.variable} = {self.valor} | "
            f"{self.mensaje}"
        )