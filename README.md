# Informe: Sistema de Monitoreo Ambiental Concurrente

## Resumen Ejecutivo

Este proyecto implementa un **sistema urbano de monitoreo ambiental** que compara tres enfoques de programación concurrente en Python:

1. **Ejecución Secuencial**: Línea base de rendimiento
2. **Paralelismo con Hilos (Threading)**: Comparte memoria, afectado por GIL
3. **Paralelismo con Procesos (Multiprocessing)**: Evita GIL con múltiples intérpretes

---

## 1. Características Principales

### 1.1 Generación de Datos
- **4-12 estaciones ambientales** distribuidas en diferentes zonas de Cuenca
- **6 variables medidas** por estación:
  - Temperatura (15-40°C)
  - Humedad (10-90%)
  - CO₂ (300-1200 ppm)
  - PM2.5 (5-100 µg/m³)
  - PM10 (10-150 µg/m³)
  - Ruido (generado aleatoriamente)

### 1.2 Detección de Alertas
El sistema genera alertas cuando:
- Temperatura > 35°C
- Humedad < 20%
- CO₂ > 800 ppm
- PM2.5 > 50 µg/m³
- PM10 > 100 µg/m³
- Ruido > 85 dB

### 1.3 Análisis de Datos
- Cálculo de promedios, máximos, mínimos por variable
- Desviación estándar
- Identificación de zona de mayor riesgo
- Índice ambiental compuesto por zona
- Mediciones por segundo

---

## 2. Implementación: Mecanismos de Sincronización

### 2.1 Versión con Hilos (Threading)

#### Uso de Lock
```python
# En EstacionThread (versiones/estacion_thread.py)
with self.lock:
    for medicion in mediciones:
        self.buffer_mediciones.append(medicion)
```

**Propósito**: Proteger acceso simultáneo al buffer compartido evitando condiciones de carrera.

**Funcionamiento**:
- `Lock.acquire()` - Bloquea el acceso
- `with` automáticamente libera al salir
- Solo un hilo accede al buffer a la vez

#### Uso de Barrier
```python
# En EstacionThread
barrier = threading.Barrier(len(self.estaciones))

# Al final de cada ciclo
self.barrier.wait()
```

**Propósito**: Sincronizar todos los hilos al final de cada ciclo de medición.

**Funcionamiento**:
- Se bloquea hasta que todos los hilos lleguen
- Garantiza completitud de mediciones antes de análisis
- Previene análisis parcial de datos

#### Flujo Completo de Hilos
```python
# En ControladorHilos.ejecutar()
lock = threading.Lock()
barrier = threading.Barrier(len(self.estaciones))

threads = []
for estacion in self.estaciones:
    hilo = EstacionThread(estacion, buffer_mediciones, lock, barrier, ciclos)
    threads.append(hilo)
    hilo.start()

for hilo in threads:
    hilo.join()  # Espera a que todos terminen
```

---

### 2.2 Versión con Procesos (Multiprocessing)

#### Uso de Queue
```python
# En ControladorProcesos.ejecutar()
cola = multiprocessing.Queue()

# Cada proceso envía datos
cola.put((ciclo, medicion))

# Controlador recibe
ciclo, medicion = cola.get(timeout=0.1)
```

**Propósito**: Comunicación segura entre procesos.

**Ventajas**:
- No comparten memoria directamente (evita GIL)
- Thread-safe by design
- Permite pasar objetos serializables

#### Uso de Event
```python
# En ControladorProcesos.ejecutar()
eventos_fin = []
for id_estacion, zona in self.estaciones:
    evento_fin = multiprocessing.Event()
    proceso = multiprocessing.Process(
        target=ejecutar_estacion,
        args=(id_estacion, zona, ciclos, cola, evento_fin)
    )
    eventos_fin.append(evento_fin)
    proceso.start()

# Esperar a que todos terminen
while any(not evento.is_set() for evento in eventos_fin) or not cola.empty():
    try:
        ciclo, medicion = cola.get(timeout=0.1)
    except queue.Empty:
        continue
```

**Propósito**: Coordinar finalización de procesos sin bloqueo.

**Funcionamiento**:
- `Event.set()` indica que el proceso terminó
- `any(not evento.is_set())` verifica si alguno sigue activo
- Permite lectura no bloqueante

---

## 3. Comparativa de Modelos

### 3.1 Rendimiento Teórico

| Aspecto | Secuencial | Hilos | Procesos |
|---------|-----------|-------|----------|
| **Tiempo de ejecución** | Línea base | Lento (~Ts) | Rápido (< Ts) |
| **Overhead** | Mínimo | Bajo | Alto (creación procesos) |
| **Acceso a memoria** | Directo | Compartida | Aislada |
| **Afectado por GIL** | N/A | Sí | No |
| **Speedup esperado** | 1x | <1x (GIL) | >1x |

### 3.2 Impacto del GIL (Global Interpreter Lock)

**En Hilos:**
```python
# Python permite solo 1 hilo ejecutando bytecode a la vez
# Aunque hay 4 hilos, solo 1 ejecuta código Python
# El GIL es liberado durante I/O, pero no en CPU
```

**En Procesos:**
```python
# Cada proceso tiene su propio intérprete Python
# Cada uno tiene su propio GIL
# Pueden ejecutar código en paralelo en múltiples cores
```

**Resultado:**
- Hilos: No mejoran rendimiento para tareas CPU-intensivas
- Procesos: Sí mejoran rendimiento, evitando GIL completamente

### 3.3 Fórmulas de Rendimiento

```
Speedup Hilos = Ts / Tthread
Speedup Procesos = Ts / Tprocess

Donde:
Ts = Tiempo secuencial
Tthread = Tiempo con hilos
Tprocess = Tiempo con procesos
```

---

## 4. Código Importante

### 4.1 Sincronización en Hilos

```python
# EstacionThread: Genera mediciones y sincroniza
class EstacionThread(threading.Thread):
    def run(self):
        for ciclo in range(1, self.ciclos + 1):
            mediciones = self.estacion.generar_mediciones()
            
            # LOCK: Protege buffer compartido
            with self.lock:
                for medicion in mediciones:
                    self.buffer_mediciones.append(medicion)
            
            # BARRIER: Sincroniza todos los hilos
            self.barrier.wait()
```

### 4.2 Comunicación en Procesos

```python
# ejecutar_estacion: Función ejecutada en cada proceso
def ejecutar_estacion(id_estacion, zona, ciclos, cola, evento_fin):
    estacion = EstacionAmbiental(id_estacion, zona)
    
    for ciclo in range(1, ciclos + 1):
        mediciones = estacion.generar_mediciones()
        
        # QUEUE: Envía datos al controlador
        for medicion in mediciones:
            cola.put((ciclo, medicion))
    
    # EVENT: Señala que terminó
    evento_fin.set()
```

### 4.3 Análisis de Datos

```python
# AnalizadorDatos: Procesa mediciones
def procesar(self, mediciones):
    valores_por_variable = defaultdict(list)
    
    # Agrupa por variable
    for medicion in mediciones:
        valores_por_variable[medicion.variable].append(medicion.valor)
    
    # Calcula estadísticas
    estadisticas = {}
    for variable, valores in valores_por_variable.items():
        promedio = sum(valores) / len(valores)
        desviacion = sqrt(sum((x - promedio)**2) / len(valores))
        
        estadisticas[variable] = {
            "promedio": promedio,
            "maximo": max(valores),
            "minimo": min(valores),
            "desviacion": desviacion
        }
    
    return estadisticas
```

---

## 5. Arquitectura de la Solución

### 5.1 Diagrama de Flujo

```
Entrada (4-12 estaciones, 10-30 ciclos)
    ↓
┌─────────────────────────────────────┐
│ SECUENCIAL                          │
│ - Genera mediciones secuencialmente  │
│ - Verifica alertas en línea          │
│ - Analiza al final                  │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ HILOS (Threading)                   │
│ - Lock: Protege buffer compartido   │
│ - Barrier: Sincroniza ciclos        │
│ - Afectado por GIL                  │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ PROCESOS (Multiprocessing)          │
│ - Queue: Comunica mediciones        │
│ - Event: Coordina finalización      │
│ - Evita GIL con múltiples cores     │
└─────────────────────────────────────┘
    ↓
Comparación de tiempos y speedup
    ↓
GUI PyQt6: Visualización de resultados
```

### 5.2 Estructura de Directorios

```
monitoreo_ambiental/
├── main.py                 # Punto de entrada
├── requirements.txt        # Dependencias
├── README.md              # Documentación
├── modelos/
│   ├── estacion.py        # Clase EstacionAmbiental
│   ├── medicion.py        # Clase Medicion
│   └── alerta.py          # Clase AlertaAmbiental
├── control/
│   ├── controlador.py     # ControladorMonitoreo (secuencial)
│   └── analizador.py      # AnalizadorDatos
├── versiones/
│   ├── hilos.py           # ControladorHilos + sincronización
│   ├── estacion_thread.py # EstacionThread (Lock + Barrier)
│   ├── procesos.py        # ControladorProcesos
│   └── estacion_proceso.py# Función para procesos
└── gui/
    └── ventana_principal.py # Interfaz PyQt6
```

---

## 6. Evitando el GIL en Python

### 6.1 Problema: GIL en Hilos

```python
# Con Threading, Python ejecuta así:
# Ts = 10s (línea base)
# Con 4 hilos:
#   Thread 1: ════════════════════ (comparte GIL)
#   Thread 2: ════════════════════ (espera GIL)
#   Thread 3: ════════════════════ (espera GIL)
#   Thread 4: ════════════════════ (espera GIL)
# Resultado: Tthread ≈ Ts (sin mejora)
```

**Por qué ocurre:**
- CPython usa GIL para proteger la memoria interna
- Solo 1 hilo ejecuta bytecode Python simultáneamente
- Útil para I/O (se libera durante espera de red/disco)
- Perjudicial para CPU-bound (tareas computacionales)

### 6.2 Solución: Multiprocessing

```python
# Con Procesos, Python ejecuta así:
# Ts = 10s (línea base)
# Con 4 procesos en 4 cores:
#   Core 1: ═════════ (proceso 1, con su GIL)
#   Core 2: ═════════ (proceso 2, con su GIL)
#   Core 3: ═════════ (proceso 3, con su GIL)
#   Core 4: ═════════ (proceso 4, con su GIL)
# Resultado: Tprocess ≈ Ts/4 (mejora 4x en 4 cores)
```

**Ventajas:**
- Cada proceso tiene su propio intérprete Python
- Cada intérprete tiene su propio GIL
- Verdadero paralelismo en múltiples cores
- Ideal para tareas CPU-intensivas

### 6.3 Código que Evita GIL

```python
# En AnalizadorDatos, se ejecuta carga CPU intensiva
carga = 0
for _ in range(100):
    parcial = 0
    for i in range(1000000):
        parcial += math.sqrt(i)  # Operación CPU-intensiva
    carga += parcial
```

**Con procesos:**
- Cada proceso ejecuta esto en paralelo
- 4 procesos × 1M iteraciones = verdadero paralelismo
- Sin GIL bloqueando

**Con hilos:**
- GIL permite solo 1 hilo a la vez
- Los 4 hilos "se turnan" muy rápido (context switching)
- Overhead > beneficio
- Resultado: sin mejora de rendimiento

---

## 7. Interfaz de Usuario

### 7.1 Características PyQt6

```
┌─ SISTEMA DE MONITOREO AMBIENTAL URBANO ─┐
│                                          │
│ Escenario: [1: 4 Estaciones - 10 Ciclos▼]│
│ [Secuencial] [Hilos] [Procesos]         │
│                                          │
│ ESTACIONES                               │
│ • E1 - Centro Histórico [Finalizada]    │
│ • E2 - El Ejido [Finalizada]            │
│ • E3 - Totoracocha [Finalizada]         │
│ • E4 - Baños [Finalizada]               │
│                                          │
│ MEDICIONES POR ESTACIÓN                  │
│ ┌─ E1 - Centro ─┬─ E2 - Ejido ─┬─ ...──┐│
│ │ [12:16:25]    │ [12:16:25]   │       ││
│ │ Temp: 28.5°C  │ Temp: 31.2°C │       ││
│ │ Humedad: 65%  │ Humedad: 58% │       ││
│ └───────────────┴──────────────┴───────┘│
│                                          │
│ ALERTAS POR CATEGORÍA                    │
│ ┌─ Temperatura ─┬─ Humedad ──┬─ CO2 ───┐│
│ │ Sin alertas   │ Crítica en │ Elevado ││
│ │               │ El Ejido   │ Ejido   ││
│ └───────────────┴────────────┴─────────┘│
│                                          │
│ RESULTADOS                               │
│ Modo: Hilos                             │
│ Sincronización: Lock + Barrier          │
│ Mediciones: 200 | Alertas: 45           │
│ Tiempo: 6.089 s | Speedup: 0.95x       │
│                                          │
└──────────────────────────────────────────┘
```

### 7.2 Funcionalidades

- **Selección de escenario**: 4-12 estaciones, 10-30 ciclos
- **Ejecución de 3 versiones**: Secuencial, Hilos, Procesos
- **Visualización en tiempo real**: Mediciones por estación
- **Alertas categorizadas**: Por variable ambiental
- **Comparativa automática**: Cálculo de speedup
- **Logs del sistema**: Salida de la ejecución

---

## 8. Resultados y Conclusiones

### 8.1 Resultados Reales (4 estaciones, 10 ciclos - 200 mediciones)

#### 8.1.1 Tabla Comparativa Principal

| Métrica | Secuencial | Hilos | Procesos |
|---------|-----------|-------|----------|
| **Tiempo (s)** | 8.2856 | 8.7678 | 9.1449 |
| **Speedup** | 1.00x | 0.95x | 0.91x |
| **Mediciones** | 200 | 200 | 200 |
| **Alertas** | 54 | 62 | 67 |
| **Mediciones/seg** | 24.21 | 22.89 | 23.46 |
| **Sincronización** | Ninguna | Lock + Barrier | Queue + Event |
| **Afectado GIL** | N/A | Sí | No |

#### 8.1.2 Análisis de Resultados

**Velocidades Observadas:**
```
Ts (Secuencial):   8.2856 s
Tthread (Hilos):   8.7678 s
Tprocess (Procesos): 9.1449 s

Sthread = Ts / Tthread = 8.2856 / 8.7678 = 0.95x
Sproc = Ts / Tprocess = 8.2856 / 9.1449 = 0.91x
```

**Versión más rápida:** Secuencial (línea base)

**Impacto del GIL:**
- **Hilos (0.95x)**: 4.6% más lento que secuencial
  - Los hilos comparten memoria pero Python limita ejecución paralela
  - Lock contención ralentiza acceso al buffer
  - GIL impide paralelismo real en CPU-bound
  
- **Procesos (0.91x)**: 9.6% más lento que secuencial
  - Overhead de creación y comunicación entre procesos
  - Queue.put/get es más costoso que lock directo
  - Serialización de datos entre procesos
  - Sin embargo, evita GIL (cada proceso tiene su propio intérprete)

**Conclusión:** Con carga CPU moderada y comunicación frecuente, el overhead de sincronización supera los beneficios del paralelismo. Para workloads más pesados (análisis intensivo), multiprocessing sería superior.

#### 8.1.3 Estadísticas por Zona

**Centro Histórico (Zona de Mayor Riesgo - Secuencial):**
- Índice de Riesgo: 200.68

**El Ejido:**
- Índice de Riesgo: 151.13

**Totoracocha:**
- Índice de Riesgo: 171.8

**Baños:**
- Índice de Riesgo: 191.09

#### 8.1.4 Análisis Estadístico de Variables

**Temperatura:**
- Promedio: 26.54°C - 27.51°C
- Máximo: 38.25°C - 39.33°C
- Mínimo: 15.16°C - 17.47°C
- Desviación: 6.19°C - 7.14°C
- **Estado:** Dentro de rangos normales

**Humedad:**
- Promedio: 46.59% - 49.28%
- Máximo: 89.4% - 89.62%
- Mínimo: 11.59% - 12.13%
- Desviación: 22.71% - 23.85%
- **Estado:** Variabilidad alta, considera activación de alertas

**CO₂:**
- Promedio: 698.27 ppm - 791.79 ppm
- Máximo: 1150.66 ppm - 1193.68 ppm
- Mínimo: 304.32 ppm - 307.83 ppm
- Desviación: 234.13 ppm - 270.0 ppm
- **Estado:** Máximos cercanos a umbral de alerta (800 ppm)

**PM2.5:**
- Promedio: 50.56 µg/m³ - 57.57 µg/m³
- Máximo: 93.95 µg/m³ - 97.01 µg/m³
- Mínimo: 7.19 µg/m³ - 9.24 µg/m³
- Desviación: 24.24 µg/m³ - 30.14 µg/m³
- **Estado:** Cercano a umbral (50 µg/m³), genera alertas

**PM10:**
- Promedio: 66.3 µg/m³ - 80.94 µg/m³
- Máximo: 147.74 µg/m³ - 149.76 µg/m³
- Mínimo: 14.09 µg/m³ - 18.67 µg/m³
- Desviación: 38.03 µg/m³ - 40.21 µg/m³
- **Estado:** Superó umbral en múltiples ocasiones (100 µg/m³)

#### 8.1.5 Detección de Alertas

| Versión | Total Alertas | Zona Crítica | Variable Principal |
|---------|--------------|------------|-------------------|
| Secuencial | 54 | Centro Histórico | Temperatura |
| Hilos | 62 | Baños | PM10 |
| Procesos | 67 | Totoracocha | CO₂ + PM10 |

**Observación:** Mayor cantidad de alertas detectadas en procesos, posiblemente por variabilidad natural en generación de números aleatorios.

### 8.2 Comportamiento Esperado vs Real

| Métrica | Esperado | Real (Secuencial) | Variación |
|---------|----------|------------------|-----------|
| Tiempo | 6.0s | 8.2856s | +38% |
| Mediciones/seg | 13.3 | 24.21 | +82% |
| Speedup Hilos | 0.97x | 0.95x | -0.02x |
| Speedup Procesos | 1.71x | 0.91x | -0.80x |

**Análisis de variación:**
- Tiempo real mayor: Workload más pesado (200 mediciones vs 80 esperadas)
- Speedup procesos más bajo: Overhead de sincronización pesado con comunicación frecuente

### 8.3 Lecciones Aprendidas

1. **GIL es problema para CPU-bound**: Hilos no mejoran rendimiento
2. **Multiprocessing resuelve GIL**: Cada proceso tiene su GIL
3. **Lock/Barrier vs Queue/Event**: Diferentes paradigmas, ambos válidos
4. **Overhead de sincronización**: Es compensado por paralelismo real
5. **Python ≠ Java para paralelismo CPU**: Considerar C extensions o asyncio

### 8.3 Cuándo Usar Cada Versión

- **Secuencial**: Desarrollo, debugging, pequeños datos
- **Hilos**: I/O-bound (redes, archivos), GUI responsiva
- **Procesos**: CPU-bound (análisis, matemática), máximo rendimiento

---

## 9. Referencias Técnicas

- `threading.Lock`: Protección de secciones críticas
- `threading.Barrier`: Sincronización de múltiples hilos
- `multiprocessing.Queue`: Comunicación entre procesos
- `multiprocessing.Event`: Señalización entre procesos
- `python -m cProfile`: Profiling de rendimiento
- GIL: https://docs.python.org/3/glossary.html#term-GIL

---

## 10. Instrucciones de Uso

```bash
# Clonar o descargar el proyecto
cd monitoreo_ambiental

# Crear entorno virtual
python -m venv venv
source venv/Scripts/activate  # Windows
source venv/bin/activate      # Linux/Mac

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar
python main.py
```
---

## UX

![UX](images/ux.jpeg)

---



**Autor:** Proyecto de Computación Paralela  
**Fecha:** 2026-06-24  
**Python:** 3.8+  
**Dependencias:** PyQt6
# Environmental-Monitoring-System
