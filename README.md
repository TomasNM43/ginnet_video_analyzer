# Detector de Rectángulos Negros

Este proyecto contiene dos enfoques para detectar rectángulos negros en imágenes:
1. **Modelo de Deep Learning (PyTorch)**: Más preciso pero requiere entrenamiento
2. **Método tradicional (OpenCV)**: Más rápido y listo para usar

## Instalación

1. Instala las dependencias:
```bash
pip install -r requirements.txt
```

## Opción 1: Detector con Deep Learning (PyTorch)

### Entrenar el modelo

```bash
python black_rectangle_detector.py
```

Selecciona la opción 1 para entrenar. El proceso:
- Genera 2000 imágenes sintéticas con rectángulos negros
- Entrena una red neuronal convolucional
- Guarda el modelo como `black_rectangle_detector.pt`

### Usar el modelo entrenado

```bash
python use_detector.py
```

Opciones disponibles:
1. **Procesar una imagen**: Detecta y visualiza rectángulos en una imagen
2. **Procesar múltiples imágenes**: Procesa varias imágenes a la vez
3. **Procesar directorio**: Procesa todas las imágenes del directorio actual

### Características del modelo PyTorch:
- Red neuronal convolucional de 5 capas
- Entrada: imágenes RGB de 224x224
- Salida: coordenadas del rectángulo (x, y, width, height)
- Entrenado con imágenes sintéticas

## Opción 2: Detector OpenCV (Recomendado para uso inmediato)

```bash
python opencv_detector.py
```

### Características del detector OpenCV:
- **No requiere entrenamiento**
- Detección basada en umbralización y análisis morfológico
- Filtra formas por rectangularidad
- Más rápido que el modelo de deep learning
- Configurable (umbral de negro, área mínima, etc.)

### Parámetros configurables:
- **Umbral de negro**: Valor 0-255 para considerar un píxel como negro (recomendado: 30)
- **Área mínima**: Área mínima del rectángulo en píxeles (recomendado: 100)
- **Rectangularidad**: Qué tan rectangular debe ser la forma (0-1)

## Archivos del proyecto

- `black_rectangle_detector.py`: Entrenamiento del modelo PyTorch
- `use_detector.py`: Uso del modelo PyTorch entrenado
- `opencv_detector.py`: Detector usando métodos tradicionales de OpenCV
- `main.py`: GUI principal para análisis de autenticidad (ELA) y continuidad
- `requirements.txt`: Dependencias del proyecto

## Uso recomendado

1. **Para uso inmediato**: Usa `opencv_detector.py`
2. **Para mayor precisión**: Entrena el modelo PyTorch y usa `use_detector.py`
3. **Para análisis forense completo**: Usa `main.py` (incluye ELA y análisis de continuidad)

## Ejemplos de uso

### Detector OpenCV (método rápido)
```bash
python opencv_detector.py
# Selecciona opción 1
# Ingresa ruta de imagen: imagen_con_rectangulos.jpg
```

### Detector PyTorch (método de IA)
```bash
# 1. Entrenar modelo (solo una vez)
python black_rectangle_detector.py

# 2. Usar modelo entrenado
python use_detector.py
# Selecciona opción 1
# Ingresa ruta de imagen: imagen_con_rectangulos.jpg
```

## Salidas

Ambos detectores generan:
- Imagen con rectángulos detectados marcados en rojo
- Información de coordenadas y dimensiones
- Estadísticas de detección

### Formato de salida OpenCV:
- Rectángulos azules: Todas las regiones negras detectadas
- Rectángulos rojos: Solo las formas rectangulares filtradas
- Información de rectangularidad y aspect ratio

### Formato de salida PyTorch:
- Rectángulo rojo: Rectángulo predicho por la red neuronal
- Coordenadas normalizadas convertidas a píxeles

## Integración con la aplicación principal

Para integrar con `main.py`, puedes agregar un nuevo botón que use cualquiera de los detectores:

```python
# En la clase SimpleGUI, agregar:
self.btn_rectangulos = QPushButton("Detectar Rectángulos Negros")
layout.addWidget(self.btn_rectangulos)
self.btn_rectangulos.clicked.connect(self.rectangulos_function)

def rectangulos_function(self):
    # Usar el detector OpenCV o PyTorch según prefieras
    from opencv_detector import OpenCVBlackRectangleDetector
    detector = OpenCVBlackRectangleDetector()
    # ... implementar lógica de detección
```

## Notas técnicas

### Detector OpenCV:
- Convierte imagen a escala de grises
- Aplica umbralización para detectar píxeles negros
- Usa operaciones morfológicas para limpiar ruido
- Encuentra contornos y los filtra por área y forma
- Calcula métricas de rectangularidad

### Detector PyTorch:
- Arquitectura CNN con 5 capas convolucionales
- Dropout para regularización
- Salida de regresión para coordenadas del bounding box
- Entrenamiento con pérdida MSE
- Datos sintéticos para entrenamiento

## Limitaciones

- **OpenCV**: Puede detectar regiones que no son perfectamente rectangulares
- **PyTorch**: Requiere entrenamiento y puede necesitar más datos reales para mejor precisión
- Ambos están optimizados para rectángulos negros sólidos

## Mejoras futuras

1. Entrenamiento con datos reales
2. Detección de múltiples rectángulos
3. Clasificación de confianza mejorada
4. Soporte para otros colores
5. Interfaz gráfica integrada
