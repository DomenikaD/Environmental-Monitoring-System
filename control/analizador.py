from collections import defaultdict
import math
import time


class AnalizadorDatos:

    def __init__(self):
        self.total_mediciones = 0

    def procesar(self, mediciones):

        inicio = time.perf_counter()

        resultados = {}

        valores_por_variable = defaultdict(list)
        valores_por_zona = defaultdict(list)

        for medicion in mediciones:

            valores_por_variable[
                medicion.variable
            ].append(
                medicion.valor
            )

            valores_por_zona[
                medicion.zona
            ].append(
                medicion.valor
            )

        # =====================================
        # Estadísticas por variable
        # =====================================

        estadisticas = {}

        for variable, valores in valores_por_variable.items():

            promedio = (
                sum(valores)
                / len(valores)
            )

            desviacion = (
                sum(
                    (x - promedio) ** 2
                    for x in valores
                )
                / len(valores)
            ) ** 0.5

            estadisticas[variable] = {

                "promedio": round(
                    promedio,
                    2
                ),

                "maximo": round(
                    max(valores),
                    2
                ),

                "minimo": round(
                    min(valores),
                    2
                ),

                "desviacion": round(
                    desviacion,
                    2
                )
            }

        # =====================================
        # Zona de mayor riesgo
        # =====================================

        zona_riesgo = max(
            valores_por_zona,
            key=lambda zona:
            sum(valores_por_zona[zona])
            / len(valores_por_zona[zona])
        )

        # =====================================
        # Índice ambiental compuesto
        # =====================================

        indice_riesgo = {}

        for zona, valores in valores_por_zona.items():

            indice_riesgo[zona] = round(
                sum(valores)
                / len(valores),
                2
            )

        # =====================================
        # Carga CPU para comparar
        # hilos vs procesos
        # =====================================

        carga = 0

        for _ in range(100):

            parcial = 0

            for i in range(1000000):
                parcial += math.sqrt(i)

            carga += parcial

        # =====================================
        # Métricas
        # =====================================

        tiempo_procesamiento = (
            time.perf_counter()
            - inicio
        )

        self.total_mediciones += len(
            mediciones
        )

        mediciones_por_segundo = round(
            len(mediciones)
            / tiempo_procesamiento,
            2
        )

        tiempo_promedio_medicion = round(
            tiempo_procesamiento
            / len(mediciones),
            8
        )

        # =====================================
        # Resultados
        # =====================================

        resultados["estadisticas"] = (
            estadisticas
        )

        resultados["zona_riesgo"] = (
            zona_riesgo
        )

        resultados["indice_riesgo"] = (
            indice_riesgo
        )

        resultados["mediciones"] = (
            self.total_mediciones
        )

        resultados["mediciones_por_segundo"] = (
            mediciones_por_segundo
        )

        resultados["tiempo_promedio_medicion"] = (
            tiempo_promedio_medicion
        )

        resultados["carga_cpu"] = round(
            carga,
            2
        )

        return resultados