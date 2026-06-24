from modelos.estacion import EstacionAmbiental


def ejecutar_estacion(
    id_estacion,
    zona,
    ciclos,
    cola,
    evento_fin
):

    estacion = EstacionAmbiental(
        id_estacion,
        zona
    )

    for ciclo in range(1, ciclos + 1):

        mediciones = (
            estacion.generar_mediciones()
        )

        for medicion in mediciones:

            cola.put(
                (
                    ciclo,
                    medicion
                )
            )

    evento_fin.set()