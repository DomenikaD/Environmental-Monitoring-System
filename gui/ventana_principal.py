import platform
import os

import io
import contextlib
import sys

from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QListWidget,
    QComboBox,
    QScrollArea,
    QGroupBox,
    QSizePolicy
)

from control.controlador import ControladorMonitoreo
from versiones.hilos import ControladorHilos
from versiones.procesos import ControladorProcesos


class Tee:

    def __init__(self, *files):
        self.files = files

    def write(self, text):

        for file in self.files:
            file.write(text)

    def flush(self):

        for file in self.files:
            file.flush()


class VentanaPrincipal(QWidget):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Sistema de Monitoreo Ambiental Urbano"
        )

        self.resize(
            900,
            750
        )

        self.zonas_disponibles = [
            "Centro Histórico", "El Ejido", "Totoracocha", "Baños",
            "Misicata", "Ricaurte", "Sinincay", "Yanuncay",
            "Bellavista", "Nulti", "Sayausí", "Monay"
        ]

        self.crear_interfaz()

        self.ts = None
        self.tthread = None
        self.tprocess = None

    def crear_interfaz(self):

        layout_principal = QVBoxLayout()

        titulo = QLabel(
            "MONITOREO AMBIENTAL URBANO - CUENCA"
        )

        layout_principal.addWidget(
            titulo
        )

        # Selector de Escenario para Prácticas de Computación Paralela
        layout_escenario = QHBoxLayout()
        layout_escenario.addWidget(QLabel("Seleccionar Escenario de Práctica:"))
        self.combo_escenario = QComboBox()
        self.combo_escenario.addItem("Escenario 1: 4 Estaciones - 10 Ciclos", (4, 10))
        self.combo_escenario.addItem("Escenario 2: 8 Estaciones - 20 Ciclos", (8, 20))
        self.combo_escenario.addItem("Escenario 3: 12 Estaciones - 30 Ciclos", (12, 30))
        layout_escenario.addWidget(self.combo_escenario)
        layout_principal.addLayout(layout_escenario)

        botones = QHBoxLayout()

        self.btn_secuencial = QPushButton(
            "Ejecutar Secuencial"
        )

        self.btn_hilos = QPushButton(
            "Ejecutar Hilos"
        )

        self.btn_procesos = QPushButton(
            "Ejecutar Procesos"
        )

        botones.addWidget(
            self.btn_secuencial
        )

        botones.addWidget(
            self.btn_hilos
        )

        botones.addWidget(
            self.btn_procesos
        )

        layout_principal.addLayout(
            botones
        )

        self.lista_estaciones = QListWidget()
        self._actualizar_lista_estaciones("Esperando")

        layout_principal.addWidget(
            QLabel("ESTACIONES")
        )

        layout_principal.addWidget(
            self.lista_estaciones
        )

        layout_principal.addWidget(
            QLabel("MEDICIONES POR ESTACIÓN")
        )

        self.station_outputs_widget = QWidget()
        self.station_outputs_layout = QGridLayout()
        self.station_outputs_widget.setLayout(
            self.station_outputs_layout
        )

        self.scroll_mediciones_estacion = QScrollArea()
        self.scroll_mediciones_estacion.setWidgetResizable(True)
        self.scroll_mediciones_estacion.setWidget(
            self.station_outputs_widget
        )
        self.scroll_mediciones_estacion.setMinimumHeight(260)

        layout_principal.addWidget(
            self.scroll_mediciones_estacion
        )

        layout_principal.addWidget(
            QLabel("ALERTAS POR CATEGORÍA")
        )

        self.alert_categories = [
            "Temperatura",
            "Humedad",
            "CO2",
            "PM2.5",
            "PM10",
            "Ruido"
        ]

        self.alert_boxes = {}
        alert_container = QWidget()
        alert_layout = QGridLayout()
        alert_container.setLayout(alert_layout)

        columnas_alertas = 3

        for idx, categoria in enumerate(self.alert_categories):
            fila = idx // columnas_alertas
            columna = idx % columnas_alertas
            group = QGroupBox(categoria)
            group_layout = QVBoxLayout()
            text = QTextEdit()
            text.setReadOnly(True)
            text.setMinimumHeight(120)
            group_layout.addWidget(text)
            group.setLayout(group_layout)
            alert_layout.addWidget(group, fila, columna)
            self.alert_boxes[categoria] = text

        self.scroll_alertas = QScrollArea()
        self.scroll_alertas.setWidgetResizable(True)
        self.scroll_alertas.setWidget(alert_container)
        self.scroll_alertas.setMinimumHeight(260)

        layout_principal.addWidget(
            self.scroll_alertas
        )

        self.area_resultados = QTextEdit()

        self.area_resultados.setReadOnly(
            True
        )
        self.area_resultados.setMinimumHeight(120)

        layout_principal.addWidget(
            QLabel("RESULTADOS")
        )

        layout_principal.addWidget(
            self.area_resultados
        )

        layout_principal.addWidget(
            QLabel("LOGS DEL SISTEMA")
        )

        self.area_logs = QTextEdit()

        self.area_logs.setReadOnly(
            True
        )

        layout_principal.addWidget(
            self.area_logs
        )

        # --- ENTORNO CON GIL ---
        info_entorno = (
            f"Python: {platform.python_version()}\n"
            f"Sistema Operativo: {platform.system()}\n"
            f"Núcleos CPU: {os.cpu_count()}\n"
            f"GIL: Activo en la implementación Threading de Python"
        )

        self.lbl_entorno = QLabel(
            info_entorno
        )

        layout_principal.addWidget(
            QLabel("ENTORNO")
        )

        layout_principal.addWidget(
            self.lbl_entorno
        )

        self.btn_secuencial.clicked.connect(
            self.ejecutar_secuencial
        )

        self.btn_hilos.clicked.connect(
            self.ejecutar_hilos
        )

        self.btn_procesos.clicked.connect(
            self.ejecutar_procesos
        )

        self.combo_escenario.currentIndexChanged.connect(
            lambda: self._actualizar_vistas()
        )

        self.setLayout(
            layout_principal
        )

        self._actualizar_vistas()

    def _actualizar_lista_estaciones(self, estado):
        self.lista_estaciones.clear()
        cant_estaciones, _ = self.combo_escenario.currentData()
        for i in range(cant_estaciones):
            zona = self.zonas_disponibles[i]
            self.lista_estaciones.addItem(f"E{i+1} - {zona} [{estado}]")

    def _build_station_output_boxes(self, cantidad):
        for i in reversed(range(self.station_outputs_layout.count())):
            item = self.station_outputs_layout.itemAt(i)
            if item is not None:
                widget = item.widget()
                if widget is not None:
                    widget.setParent(None)

        self.station_output_boxes = []

        columnas = 4
        filas = (cantidad + columnas - 1) // columnas

        for idx in range(cantidad):
            fila = idx // columnas
            columna = idx % columnas
            zona = self.zonas_disponibles[idx]
            group = QGroupBox(f"E{idx+1} - {zona}")
            group_layout = QVBoxLayout()
            text = QTextEdit()
            text.setReadOnly(True)
            text.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Preferred
            )
            group_layout.addWidget(text)
            group.setLayout(group_layout)
            self.station_outputs_layout.addWidget(group, fila, columna)
            self.station_output_boxes.append(text)

        for idx in range(cantidad, filas * columnas):
            fila = idx // columnas
            columna = idx % columnas
            spacer = QWidget()
            spacer.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Expanding
            )
            self.station_outputs_layout.addWidget(spacer, fila, columna)

    def _actualizar_vistas(self):
        self._actualizar_lista_estaciones("Esperando")
        cant_estaciones, _ = self.combo_escenario.currentData()
        self._build_station_output_boxes(cant_estaciones)
        for categoria in self.alert_categories:
            self.alert_boxes[categoria].setPlainText("Sin alertas.")

    def _mostrar_mediciones_por_estacion(self, controlador):
        mediciones_por_estacion = {}

        for medicion in controlador.mediciones:
            estacion = medicion.estacion
            mediciones_por_estacion.setdefault(estacion, []).append(
                str(medicion)
            )

        for index, text_box in enumerate(self.station_output_boxes):
            estacion_id = f"E{index + 1}"
            registros = mediciones_por_estacion.get(estacion_id, [])
            if registros:
                text_box.setPlainText(
                    "\n".join(registros[-20:])
                )
            else:
                text_box.setPlainText("Sin mediciones registradas.")

    def _mostrar_alertas(self, controlador):
        categorias = {categoria: [] for categoria in self.alert_categories}

        for alerta in controlador.alertas:
            categorias.setdefault(alerta.variable, []).append(
                str(alerta)
            )

        for categoria, text_box in self.alert_boxes.items():
            alertas_categoria = categorias.get(categoria, [])
            if alertas_categoria:
                text_box.setPlainText(
                    "\n".join(alertas_categoria)
                )
            else:
                text_box.setPlainText("Sin alertas.")

    def _set_estaciones_procesando(self):
        self._actualizar_lista_estaciones("Procesando")

    def _set_estaciones_finalizadas(self):
        self._actualizar_lista_estaciones("Finalizada")

    def mostrar_resultados(
            self,
            modo,
            resultado
    ):
        
        estadisticas = resultado["resultado"].get(
            "estadisticas",
            {}
        )
        
        mediciones_por_segundo = round(
            resultado["resultado"]["mediciones"]
            / resultado["tiempo"],
            2
        )
        
        texto = (
            f"Modo: {modo}\n\n"
        )
        
        if modo == "Hilos":
            
            texto += (
                "Sincronización: "
                "Lock + Barrier\n\n"
            )
        
        if modo == "Procesos":
            
            texto += (
                "Comunicación: "
                "Queue + Event\n\n"
                )
            
        texto += (
            f"Mediciones: {resultado['resultado']['mediciones']}\n"
            f"Alertas: {resultado['alertas']}\n"
            f"Mediciones por segundo: {mediciones_por_segundo}\n"
            f"Zona Riesgo: {resultado['resultado']['zona_riesgo']}\n"
            f"Tiempo: {resultado['tiempo']} segundos\n"
        )
        texto += (
                f"Mediciones/segundo: "
                f"{resultado['resultado']['mediciones_por_segundo']}\n"
                
                f"Tiempo promedio por medición: "
                f"{resultado['resultado']['tiempo_promedio_medicion']} s\n"
        )
        
        if "tiempo_promedio_ciclo" in resultado:
            
            texto += (
                f"Tiempo promedio ciclo: "
                f"{resultado['tiempo_promedio_ciclo']} s\n"
            )
        
        if self.ts and self.tthread:
            
            speedup_hilos = round(
                self.ts / self.tthread,
                2
         )
            
            texto += (
                f"\nSpeedup Hilos: "
                f"{speedup_hilos}x\n"
            )

        if self.ts and self.tprocess:
            
            speedup_procesos = round(
                self.ts / self.tprocess,
                2
            )
            
            texto += (
                f"Speedup Procesos: "
                f"{speedup_procesos}x\n"
            )
        
        # =====================================
        # COMPARACIÓN DE RENDIMIENTO
        # =====================================

        if (
            self.ts is not None
            and self.tthread is not None
            and self.tprocess is not None
        ):
            
            sthread = round(
                self.ts / self.tthread,
                2
            )
            
            sprocess = round(
                self.ts / self.tprocess,
                2
            )

            texto += (
                "\n=== COMPARACIÓN DE RENDIMIENTO ===\n\n"
                f"Ts (Secuencial): {self.ts} s\n"
                f"Tthread (Hilos): {self.tthread} s\n"
                f"Tprocess (Procesos): {self.tprocess} s\n\n"
                f"Sthread = Ts / Tthread = {sthread}\n"
                f"Sprocess = Ts / Tprocess = {sprocess}\n\n"
                )
        
        if (
            self.ts is not None
            and self.tthread is not None
            and self.tprocess is not None
       ):
            
            texto += "=== ANÁLISIS ===\n\n"
            
            mas_rapido = min(
                self.ts,
                self.tthread,
                self.tprocess
                )
            
            if mas_rapido == self.ts:
                
                texto += (
                    "Versión más rápida: "
                    "Secuencial\n"
                )
                
            elif mas_rapido == self.tthread:
                
                texto += (
                    
                    "Versión más rápida: "
                    "Hilos\n"
                )

            else:
                
                texto += (
                    
                    "Versión más rápida: "
                    "Procesos\n"
                )

            texto += (
                
                "\nImpacto del GIL:\n"
                "Los hilos comparten memoria pero "
                "Python limita la ejecución paralela "
                "de tareas CPU intensivas mediante el GIL.\n\n"
                
                "Los procesos evitan el GIL porque "
                "cada proceso tiene su propio "
                "intérprete de Python.\n\n"
            )

        if estadisticas:
            
            texto += "\n=== ESTADÍSTICAS ===\n\n"

            texto += "\n=== ÍNDICE DE RIESGO POR ZONA ===\n\n"
            
            for zona, indice in resultado["resultado"]["indice_riesgo"].items():
                
                texto += (
                    f"{zona}: {indice}\n"
                )

            
            
            for variable, datos in estadisticas.items():
                
                texto += (
                    f"{variable}\n"
                    f"  Promedio:   {datos['promedio']}\n"
                    f"  Máximo:     {datos['maximo']}\n"
                    f"  Mínimo:     {datos['minimo']}\n"
                    f"  Desviación: {datos['desviacion']}\n\n"
                )
        
        self.area_resultados.setText(
            texto
        )

    def ejecutar_secuencial(self):

        cant_estaciones, ciclos = self.combo_escenario.currentData()
        self._set_estaciones_procesando()

        buffer = io.StringIO()
        tee = Tee(sys.__stdout__, buffer)

        with contextlib.redirect_stdout(tee):
            controlador = ControladorMonitoreo(num_estaciones=cant_estaciones)
            resultado = controlador.ejecutar_secuencial(ciclos=ciclos)

        self.ts = resultado["tiempo"]
        self._set_estaciones_finalizadas()
        self._mostrar_alertas(controlador)
        self._mostrar_mediciones_por_estacion(controlador)

        logs = buffer.getvalue()
        self.area_logs.setPlainText(logs)
        self.mostrar_resultados("Secuencial", resultado)

    def ejecutar_hilos(self):

        cant_estaciones, ciclos = self.combo_escenario.currentData()
        self._set_estaciones_procesando()

        buffer = io.StringIO()
        tee = Tee(sys.__stdout__, buffer)

        with contextlib.redirect_stdout(tee):
            controlador = ControladorHilos(num_estaciones=cant_estaciones)
            resultado = controlador.ejecutar(ciclos=ciclos)
        
        self.tthread = resultado["tiempo"]
        self._set_estaciones_finalizadas()
        self._mostrar_alertas(controlador)
        self._mostrar_mediciones_por_estacion(controlador)

        logs = buffer.getvalue()
        self.area_logs.setPlainText(logs)
        self.mostrar_resultados("Hilos", resultado)

    def ejecutar_procesos(self):

        cant_estaciones, ciclos = self.combo_escenario.currentData()
        self._set_estaciones_procesando()

        buffer = io.StringIO()
        tee = Tee(sys.__stdout__, buffer)

        with contextlib.redirect_stdout(tee):
            controlador = ControladorProcesos(num_estaciones=cant_estaciones)
            resultado = controlador.ejecutar(ciclos=ciclos)
        
        self.tprocess = resultado["tiempo"]
        self._set_estaciones_finalizadas()
        self._mostrar_alertas(controlador)
        self._mostrar_mediciones_por_estacion(controlador)

        logs = buffer.getvalue()
        self.area_logs.setPlainText(logs)
        self.mostrar_resultados("Procesos", resultado)