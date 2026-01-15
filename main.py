# Continuidad -> picos -> autenti
# Autenti vid
# Autenti fot
import os
import sys
import cv2
import numpy as np
from PyQt5.QtCore import Qt
import matplotlib.pyplot as plt
from PyQt5.QtGui import QPixmap, QImage, QCursor
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QFileDialog, QMessageBox, QLabel, QMenu, QDialog, QGridLayout, QCheckBox, QSpinBox, QLineEdit, QHBoxLayout, QProgressBar
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from datetime import datetime
import torch
import torch.nn as nn
import torchvision.transforms as transforms
from PIL import Image

# Import YOLOv8
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("ADVERTENCIA: ultralytics no está instalado. Use: pip install ultralytics")


class FrameExtractionDialog(QDialog):
    def __init__(self, total_frames, fps):
        super().__init__()
        self.total_frames = total_frames
        self.fps = fps
        self.setupUI()
    
    def setupUI(self):
        self.setWindowTitle("Configuración de Extracción de Fotogramas")
        self.setGeometry(200, 200, 400, 350)
        
        layout = QGridLayout()
        
        # Range selection
        layout.addWidget(QLabel("Rango de fotogramas:"), 0, 0, 1, 2)
        
        self.all_frames_cb = QCheckBox("Todos los fotogramas")
        self.all_frames_cb.setChecked(True)
        self.all_frames_cb.stateChanged.connect(self.toggle_range)
        layout.addWidget(self.all_frames_cb, 1, 0, 1, 2)
        
        # Start frame
        layout.addWidget(QLabel("Fotograma inicial (t1):"), 2, 0)
        self.start_frame = QSpinBox()
        self.start_frame.setMinimum(1)
        self.start_frame.setMaximum(self.total_frames)
        self.start_frame.setValue(1)
        self.start_frame.setEnabled(False)
        layout.addWidget(self.start_frame, 2, 1)
        
        # End frame
        layout.addWidget(QLabel("Fotograma final (t2):"), 3, 0)
        self.end_frame = QSpinBox()
        self.end_frame.setMinimum(1)
        self.end_frame.setMaximum(self.total_frames)
        self.end_frame.setValue(self.total_frames)
        self.end_frame.setEnabled(False)
        layout.addWidget(self.end_frame, 3, 1)
        
        # Skip frames
        layout.addWidget(QLabel("Salto entre fotogramas:"), 4, 0)
        self.skip_frames = QSpinBox()
        self.skip_frames.setMinimum(1)
        self.skip_frames.setMaximum(100)
        self.skip_frames.setValue(1)
        layout.addWidget(self.skip_frames, 4, 1)
        
        # Brightness adjustment
        layout.addWidget(QLabel("Ajuste de brillo:"), 5, 0)
        self.brightness_adjustment = QSpinBox()
        self.brightness_adjustment.setMinimum(-100)
        self.brightness_adjustment.setMaximum(100)
        self.brightness_adjustment.setValue(20)  # Default brightness increase
        self.brightness_adjustment.setSuffix(" unidades")
        layout.addWidget(self.brightness_adjustment, 5, 1)
        
        # Output options
        layout.addWidget(QLabel("Opciones de salida:"), 6, 0, 1, 2)
        
        self.color_frames_cb = QCheckBox("Fotogramas a color")
        self.color_frames_cb.setChecked(True)
        layout.addWidget(self.color_frames_cb, 7, 0, 1, 2)
        
        self.grayscale_frames_cb = QCheckBox("Fotogramas en escala de grises (con brillo ajustado)")
        self.grayscale_frames_cb.setChecked(False)
        layout.addWidget(self.grayscale_frames_cb, 8, 0, 1, 2)
        
        # Output directory
        layout.addWidget(QLabel("Directorio de salida:"), 9, 0)
        self.output_dir = QLineEdit()
        self.output_dir.setPlaceholderText("Seleccionar directorio...")
        layout.addWidget(self.output_dir, 9, 1)
        
        self.browse_btn = QPushButton("Examinar")
        self.browse_btn.clicked.connect(self.browse_output_dir)
        layout.addWidget(self.browse_btn, 10, 0, 1, 2)
        
        # Info label
        self.info_label = QLabel()
        self.update_info()
        layout.addWidget(self.info_label, 11, 0, 1, 2)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.ok_btn = QPushButton("Extraer")
        self.cancel_btn = QPushButton("Cancelar")
        
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(self.ok_btn)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout, 12, 0, 1, 2)
        
        self.setLayout(layout)
        
        # Connect signals to update info
        self.start_frame.valueChanged.connect(self.update_info)
        self.end_frame.valueChanged.connect(self.update_info)
        self.skip_frames.valueChanged.connect(self.update_info)
    
    def toggle_range(self):
        enabled = not self.all_frames_cb.isChecked()
        self.start_frame.setEnabled(enabled)
        self.end_frame.setEnabled(enabled)
        self.update_info()
    
    def browse_output_dir(self):
        directory = QFileDialog.getExistingDirectory(self, "Seleccionar Directorio de Salida")
        if directory:
            self.output_dir.setText(directory)
    
    def update_info(self):
        if self.all_frames_cb.isChecked():
            start, end = 1, self.total_frames
        else:
            start, end = self.start_frame.value(), self.end_frame.value()
        
        frames_to_extract = len(range(start, end + 1, self.skip_frames.value()))
        duration = (end - start + 1) / self.fps if self.fps > 0 else 0
        
        info_text = f"Total de frames: {self.total_frames}\n"
        info_text += f"Rango: {start} - {end}\n"
        info_text += f"Fotogramas a extraer: {frames_to_extract}\n"
        info_text += f"Duración del rango: {duration:.2f} segundos"
        
        self.info_label.setText(info_text)
    
    def get_config(self):
        return {
            'all_frames': self.all_frames_cb.isChecked(),
            'start_frame': self.start_frame.value(),
            'end_frame': self.end_frame.value(),
            'skip_frames': self.skip_frames.value(),
            'brightness_adjustment': self.brightness_adjustment.value(),
            'color_frames': self.color_frames_cb.isChecked(),
            'grayscale_frames': self.grayscale_frames_cb.isChecked(),
            'output_dir': self.output_dir.text()
        }

class SimpleGUI(QWidget):
    def __init__(self):
        super().__init__()

        # Set the title and size of the window
        self.setWindowTitle("Simple GUI")
        self.setGeometry(100, 100, 300, 300)

        # Create a vertical layout
        layout = QVBoxLayout()

        # Create buttons
        self.btn_fotos = QPushButton("Autenticidad fotos")
        self.btn_video = QPushButton("Autenticidad video")
        self.btn_continuidad = QPushButton("Continuidad")
        self.btn_extract_frames = QPushButton("Extraer Fotogramas")
        self.btn_convert_grayscale = QPushButton("Convertir a Escala de Grises")

        # Add buttons to the layout
        layout.addWidget(self.btn_fotos)
        layout.addWidget(self.btn_video)
        layout.addWidget(self.btn_continuidad)
        layout.addWidget(self.btn_extract_frames)
        layout.addWidget(self.btn_convert_grayscale)

        # Set the layout for the window
        self.setLayout(layout)

        # Connect the buttons to functions
        self.btn_fotos.clicked.connect(self.fotos_function)
        self.btn_video.clicked.connect(self.video_function)
        self.btn_continuidad.clicked.connect(self.continuidad_function)
        self.btn_extract_frames.clicked.connect(self.extract_frames_function)
        self.btn_convert_grayscale.clicked.connect(self.convert_grayscale_function)

        # Store references to image windows and processed images
        self.image_windows = []
        self.processed_images = []
        
        # Initialize YOLOv8 model for black rectangle detection
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.yolo_model = None
        self._load_yolo_model()

    def _load_yolo_model(self):
        """Carga el modelo YOLOv8 pre-entrenado"""
        if not YOLO_AVAILABLE:
            QMessageBox.critical(self, "Error de dependencias", 
                               "ultralytics no está instalado.\n"
                               "Instale con: pip install ultralytics")
            return
            
        model_path = 'modelo/best.pt'
        try:
            if os.path.exists(model_path):
                # Load YOLOv8 model
                self.yolo_model = YOLO(model_path)
                
                # Set device
                if torch.cuda.is_available():
                    self.yolo_model.to('cuda')
                
                print(f"Modelo YOLOv8 cargado exitosamente desde: {model_path}")
                print(f"Usando dispositivo: {self.device}")
                
                # Print model info
                if hasattr(self.yolo_model, 'names'):
                    print(f"Clases detectables: {self.yolo_model.names}")
                    
            else:
                print(f"ADVERTENCIA: No se encontró el modelo en {model_path}")
                print(f"Ruta completa buscada: {os.path.abspath(model_path)}")
                QMessageBox.warning(self, "Modelo no encontrado", 
                                  f"El modelo {model_path} no se encontró. "
                                  f"La detección de rectángulos negros no funcionará.\n\n"
                                  f"Ruta completa: {os.path.abspath(model_path)}")
        except Exception as e:
            print(f"Error cargando el modelo YOLOv8: {str(e)}")
            QMessageBox.warning(self, "Error de modelo", 
                              f"Error al cargar el modelo YOLOv8 desde {model_path}:\n{str(e)}\n\n"
                              f"Verifique que el archivo existe y es un modelo válido de YOLOv8.")
            self.yolo_model = None

    def detect_black_rectangles(self, frame):
        """Detecta rectángulos negros en un frame usando YOLOv8"""
        if self.yolo_model is None:
            return []
        
        try:
            # YOLOv8 puede trabajar directamente con imágenes BGR o RGB
            # Convertir frame si es escala de grises
            if len(frame.shape) == 2:
                frame_input = cv2.cvtColor(frame, cv2.COLOR_GRAY2RGB)
            else:
                frame_input = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Realizar predicción con YOLOv8
            results = self.yolo_model(frame_input, verbose=False)
            
            detections = []
            
            # Procesar resultados
            for result in results:
                boxes = result.boxes
                if boxes is not None and len(boxes) > 0:
                    # Obtener coordenadas, confianza y clases
                    xyxy = boxes.xyxy.cpu().numpy()  # coordenadas x1,y1,x2,y2
                    conf = boxes.conf.cpu().numpy()  # confianza
                    cls = boxes.cls.cpu().numpy()   # clases
                    
                    # Procesar cada detección
                    for i in range(len(xyxy)):
                        x1, y1, x2, y2 = xyxy[i]
                        confidence = conf[i]
                        class_id = int(cls[i])
                        
                        # Convertir coordenadas a formato x, y, w, h
                        x = int(x1)
                        y = int(y1)
                        w = int(x2 - x1)
                        h = int(y2 - y1)
                        
                        # Filtrar por confianza mínima
                        if confidence > 0.5:  # Umbral de confianza
                            detection_info = {
                                'bbox': (x, y, w, h),
                                'confidence': confidence,
                                'class_id': class_id,
                                'class_name': self.yolo_model.names[class_id] if hasattr(self.yolo_model, 'names') else f'class_{class_id}'
                            }
                            detections.append(detection_info)
                            
            return detections
            
        except Exception as e:
            print(f"Error en detección YOLOv8: {str(e)}")
            return []

    def fotos_function(self):
        # Open file dialog for images
        options = QFileDialog.Options()
        options |= QFileDialog.ReadOnly
        files, _ = QFileDialog.getOpenFileNames(self, "Select Image Files", "", "Images (*.png *.jpg *.jpeg *.bmp *.gif)")

        if files:
            for file in files:
                # Read the image
                frame = cv2.imread(file)
                
                # Perform ELA
                ela_image = self.ela_analysis(frame)

                # Convert ELA image to displayable format
                ela_image_rgb = cv2.cvtColor(ela_image, cv2.COLOR_BGR2RGB)
                height, width, channel = ela_image_rgb.shape
                bytes_per_line = 3 * width
                q_img = QImage(ela_image_rgb.data, width, height, bytes_per_line, QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(q_img)

                # Display the ELA image in a new window
                self.display_image(pixmap, ela_image)

        else:
            QMessageBox.warning(self, "No Files Selected", "No image files were selected.")

    def video_function(self):
        # Open file dialog for videos
        options = QFileDialog.Options()
        options |= QFileDialog.ReadOnly
        files, _ = QFileDialog.getOpenFileNames(self, "Select Video Files", "", "Videos (*.mp4 *.avi *.mov *.mkv *.wmv)")

        if files:
            if self.yolo_model is None:
                QMessageBox.warning(self, "Error", "El modelo YOLOv8 no está cargado. No se puede procesar el video.")
                return
                
            self.processed_images = []  # Clear previous results
            all_detections =  []# Store all detections for report
            
            for video_path in files:
                # Create a subdirectory for the video
                video_name = os.path.basename(video_path)
                video_name_no_ext = os.path.splitext(video_name)[0]
                output_dir = os.path.join(os.path.dirname(video_path), f"{video_name_no_ext}_yolo_analysis")

                if not os.path.exists(output_dir):
                    os.makedirs(output_dir)

                # Process each video
                cap = cv2.VideoCapture(video_path)
                if not cap.isOpened():
                    QMessageBox.warning(self, "Error", f"Error opening video file {video_path}.")
                    continue

                frame_count = 0
                fps = cap.get(cv2.CAP_PROP_FPS)
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                detections_for_video = []

                print(f"Procesando video: {video_name}")
                print(f"Total frames: {total_frames}, FPS: {fps}")

                while True:
                    ret, frame = cap.read()
                    if not ret:
                        break

                    # Process every second of video (or every frame if fps is low)
                    if frame_count % max(1, int(fps)) == 0:
                        # Apply brightness adjustment before converting to grayscale
                        brightened_frame = self.adjust_brightness(frame, 20)  # Increase brightness by 20
                        
                        # Convert brightened frame to grayscale for reference
                        gray_frame = cv2.cvtColor(brightened_frame, cv2.COLOR_BGR2GRAY)
                        
                        # Save the brightened grayscale frame for reference
                        gray_frame_path = os.path.join(output_dir, f"gray_frame_{frame_count}.png")
                        cv2.imwrite(gray_frame_path, gray_frame)
                        
                        # Detect using YOLOv8 (works with brightened color frame)
                        detections = self.detect_black_rectangles(brightened_frame)
                        
                        if detections:
                            # Create a copy of the brightened frame for visualization
                            detection_frame = brightened_frame.copy()
                            
                            for det_idx, detection in enumerate(detections):
                                x, y, w, h = detection['bbox']
                                confidence = detection['confidence']
                                class_name = detection['class_name']
                                
                                # Draw detected rectangle with thick red border
                                cv2.rectangle(detection_frame, (x, y), (x + w, y + h), (0, 0, 255), 3)
                                
                                # Draw corner markers for better visibility
                                corner_size = 10
                                # Top-left corner
                                cv2.line(detection_frame, (x, y), (x + corner_size, y), (0, 255, 255), 3)
                                cv2.line(detection_frame, (x, y), (x, y + corner_size), (0, 255, 255), 3)
                                # Top-right corner
                                cv2.line(detection_frame, (x + w, y), (x + w - corner_size, y), (0, 255, 255), 3)
                                cv2.line(detection_frame, (x + w, y), (x + w, y + corner_size), (0, 255, 255), 3)
                                # Bottom-left corner
                                cv2.line(detection_frame, (x, y + h), (x + corner_size, y + h), (0, 255, 255), 3)
                                cv2.line(detection_frame, (x, y + h), (x, y + h - corner_size), (0, 255, 255), 3)
                                # Bottom-right corner
                                cv2.line(detection_frame, (x + w, y + h), (x + w - corner_size, y + h), (0, 255, 255), 3)
                                cv2.line(detection_frame, (x + w, y + h), (x + w, y + h - corner_size), (0, 255, 255), 3)
                                
                                # Add center point marker
                                center_x, center_y = x + w // 2, y + h // 2
                                cv2.circle(detection_frame, (center_x, center_y), 5, (255, 0, 255), -1)
                                
                                # Calculate relative position information
                                frame_height, frame_width = brightened_frame.shape[:2]
                                rel_x = (x / frame_width) * 100
                                rel_y = (y / frame_height) * 100
                                rel_w = (w / frame_width) * 100
                                rel_h = (h / frame_height) * 100
                                
                                # Add comprehensive text information with background for better readability
                                time_seconds = frame_count / fps if fps > 0 else frame_count
                                
                                # Create text background rectangles for better readability
                                info_texts = [
                                    f"YOLO DETECCION: {class_name.upper()}",
                                    f"Confianza: {confidence:.3f} | Frame: {frame_count}",
                                    f"Tiempo: {time_seconds:.2f}s | Brillo: +20",
                                    f"Posicion absoluta: ({x}, {y})",
                                    f"Dimensiones: {w} x {h} pixels",
                                    f"Centro: ({center_x}, {center_y})",
                                    f"Posicion relativa: ({rel_x:.1f}%, {rel_y:.1f}%)",
                                    f"Tamaño relativo: {rel_w:.1f}% x {rel_h:.1f}%",
                                    f"Area: {w * h} pixels² ({(rel_w * rel_h / 100):.2f}% del frame)"
                                ]
                                
                                # Add text with background rectangles
                                y_offset = 25 + (det_idx * 270)  # Offset for multiple detections
                                for i, text in enumerate(info_texts):
                                    text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
                                    
                                    # Draw background rectangle for text
                                    if i == 0:  # Title
                                        bg_color = (0, 100, 0)  # Dark green background for YOLO detection
                                        text_color = (255, 255, 255)  # White text
                                        font_scale = 0.7
                                        thickness = 2
                                    elif i == 1:  # Confidence
                                        bg_color = (100, 0, 100)  # Purple background for confidence
                                        text_color = (255, 255, 255)  # White text
                                        font_scale = 0.6
                                        thickness = 2
                                    else:
                                        bg_color = (50, 50, 50)  # Dark gray background
                                        text_color = (0, 255, 0) if i < 5 else (0, 255, 255)  # Green for basic info, yellow for details
                                        font_scale = 0.6
                                        thickness = 2
                                    
                                    cv2.rectangle(detection_frame, 
                                                (10, y_offset + i * 30 - 20), 
                                                (15 + text_size[0], y_offset + i * 30 + 5), 
                                                bg_color, -1)
                                    
                                    cv2.putText(detection_frame, text, (12, y_offset + i * 30), 
                                              cv2.FONT_HERSHEY_SIMPLEX, font_scale, text_color, thickness)
                                
                                # Add coordinate labels near the rectangle
                                coord_font_scale = 0.5
                                coord_thickness = 1
                                
                                # Top-left coordinates with confidence
                                cv2.putText(detection_frame, f"({x},{y}) {confidence:.2f}", 
                                          (max(0, x - 40), max(15, y - 5)), 
                                          cv2.FONT_HERSHEY_SIMPLEX, coord_font_scale, (0, 255, 255), coord_thickness)
                                
                                # Bottom-right coordinates
                                cv2.putText(detection_frame, f"({x+w},{y+h})", 
                                          (min(frame_width - 80, x + w + 5), min(frame_height - 5, y + h + 15)), 
                                          cv2.FONT_HERSHEY_SIMPLEX, coord_font_scale, (0, 255, 255), coord_thickness)
                                
                                # Center coordinates
                                cv2.putText(detection_frame, f"Centro: ({center_x},{center_y})", 
                                          (center_x - 60, center_y - 10), 
                                          cv2.FONT_HERSHEY_SIMPLEX, coord_font_scale, (255, 0, 255), coord_thickness)
                                
                                # Store detailed detection info
                                detection_info = {
                                    'frame': frame_count,
                                    'time': time_seconds,
                                    'bbox': (x, y, w, h),
                                    'center': (center_x, center_y),
                                    'confidence': confidence,
                                    'class_name': class_name,
                                    'class_id': detection['class_id'],
                                    'relative_position': (rel_x, rel_y),
                                    'relative_size': (rel_w, rel_h),
                                    'area_pixels': w * h,
                                    'area_percentage': (rel_w * rel_h / 100),
                                    'frame_size': (frame_width, frame_height),
                                    'brightness_applied': 20  # Record brightness adjustment
                                }
                                detections_for_video.append(detection_info)
                                
                                print(f"  → {class_name} detectado en frame {frame_count}: "
                                      f"Confianza={confidence:.3f} Pos=({x},{y}) Tamaño={w}x{h} "
                                      f"Centro=({center_x},{center_y}) Área={w*h}px² Brillo=+20")
                            
                            # Save the detection image with annotations
                            image_filename = f"yolo_detection_frame_{frame_count}.png"
                            image_path = os.path.join(output_dir, image_filename)
                            cv2.imwrite(image_path, detection_frame)
                        
                        self.processed_images.append(gray_frame)

                    frame_count += 1
                    
                    # Show progress every 100 frames
                    if frame_count % 100 == 0:
                        progress = (frame_count / total_frames) * 100 if total_frames > 0 else 0
                        print(f"Progreso: {progress:.1f}% ({frame_count}/{total_frames})")

                cap.release()
                
                # Generate summary for this video
                video_summary = {
                    'video_path': video_path,
                    'video_name': video_name,
                    'output_dir': output_dir,
                    'total_frames': frame_count,
                    'fps': fps,
                    'duration': frame_count / fps if fps > 0 else 0,
                    'detections': detections_for_video,
                    'detection_count': len(detections_for_video),
                    'brightness_applied': 20  # Record brightness adjustment
                }
                all_detections.append(video_summary)
                
                print(f"Video procesado. Detecciones encontradas: {len(detections_for_video)}")
            
            # Generate report
            self.generate_yolo_detection_report(all_detections)
                
            QMessageBox.information(self, "Processing Complete", 
                                  f"Procesamiento de video YOLOv8 completado (con brillo +20). "
                                  f"Frames procesados y detecciones almacenadas. "
                                  f"Total de detecciones: {sum(len(v['detections']) for v in all_detections)}")

        else:
            QMessageBox.warning(self, "No Files Selected", "No video files were selected.")

    def generate_yolo_detection_report(self, all_detections):
        """Generate a DOCX report with YOLOv8 detection results"""
        try:
            # Create a new document
            doc = Document()
            
            # Add title
            title = doc.add_heading('Informe de Detección YOLOv8 en Video', 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Add date and time
            doc.add_paragraph(f'Fecha de análisis: {datetime.now().strftime("%d/%m/%Y %H:%M:%S")}')
            doc.add_paragraph()
            
            # Add summary section
            doc.add_heading('Resumen Ejecutivo', level=1)
            total_videos = len(all_detections)
            total_detections = sum(len(video['detections']) for video in all_detections)
            
            summary_para = doc.add_paragraph()
            summary_para.add_run(f'Total de videos analizados: ').bold = True
            summary_para.add_run(f'{total_videos}\n')
            summary_para.add_run(f'Total de objetos detectados: ').bold = True
            summary_para.add_run(f'{total_detections}\n')
            
            if total_detections > 0:
                # Calculate statistics
                all_confidences = [det['confidence'] for video in all_detections for det in video['detections']]
                avg_confidence = np.mean(all_confidences)
                avg_area = sum(det['area_pixels'] for video in all_detections for det in video['detections']) / total_detections
                
                # Get unique classes
                unique_classes = set(det['class_name'] for video in all_detections for det in video['detections'])
                
                summary_para.add_run('Estado: ').bold = True
                summary_para.add_run('Se detectaron objetos en el/los video(s)\n')
                summary_para.add_run('Confianza promedio: ').bold = True
                summary_para.add_run(f'{avg_confidence:.3f}\n')
                summary_para.add_run('Clases detectadas: ').bold = True
                summary_para.add_run(f'{", ".join(unique_classes)}\n')
                summary_para.add_run('Área promedio detectada: ').bold = True
                summary_para.add_run(f'{avg_area:.0f} píxeles²')
            else:
                summary_para.add_run('Estado: ').bold = True
                summary_para.add_run('No se detectaron objetos significativos')
            
            # Add detailed analysis for each video with detection information
            if total_detections > 0:
                doc.add_page_break()
                doc.add_heading('Análisis Detallado por Video', level=1)
                
                for i, video_data in enumerate(all_detections, 1):
                    if video_data['detections']:  # Only show videos with detections
                        doc.add_heading(f'Video {i}: {video_data["video_name"]}', level=2)
                        
                        # Video summary table
                        summary_table = doc.add_table(rows=1, cols=9)
                        summary_table.style = 'Table Grid'
                        
                        # Headers
                        headers = ['Frame', 'Tiempo (s)', 'Clase', 'Confianza', 'X', 'Y', 'Ancho', 'Alto', 'Área (%)']
                        header_cells = summary_table.rows[0].cells
                        for j, header in enumerate(headers):
                            header_cells[j].text = header
                            header_cells[j].paragraphs[0].runs[0].bold = True
                        
                        # Add detection data
                        for detection in video_data['detections']:
                            row_cells = summary_table.add_row().cells
                            x, y, w, h = detection['bbox']
                            
                            row_cells[0].text = str(detection['frame'])
                            row_cells[1].text = f"{detection['time']:.2f}"
                            row_cells[2].text = detection['class_name']
                            row_cells[3].text = f"{detection['confidence']:.3f}"
                            row_cells[4].text = str(x)
                            row_cells[5].text = str(y)
                            row_cells[6].text = str(w)
                            row_cells[7].text = str(h)
                            row_cells[8].text = f"{detection['area_percentage']:.2f}%"
                        
                        doc.add_paragraph()
            
            # Methodology section
            doc.add_heading('Metodología y Tecnología', level=1)
            methodology = doc.add_paragraph()
            methodology.add_run('Técnica de detección: ').bold = True
            methodology.add_run('YOLOv8 (You Only Look Once versión 8)\n')
            methodology.add_run('Modelo utilizado: ').bold = True
            methodology.add_run('modelo/best.pt (modelo personalizado entrenado)\n')
            methodology.add_run('Procesamiento: ').bold = True
            methodology.add_run('Detección de objetos en tiempo real con bounding boxes y confianza\n')
            methodology.add_run('Visualización: ').bold = True
            methodology.add_run('Cada detección se marca con rectángulos rojos, marcadores de esquina y información detallada\n')
            methodology.add_run('Umbral de confianza: ').bold = True
            methodology.add_run('0.5 (50%)\n')
            methodology.add_run('Dispositivo de procesamiento: ').bold = True
            methodology.add_run(f'{self.device}')
            
            # Save the document
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            doc_filename = f'Informe_YOLOv8_Deteccion_{timestamp}.docx'
            doc.save(doc_filename)
            
            print(f"Informe YOLOv8 generado: {doc_filename}")
            return doc_filename
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error generando el informe DOCX: {str(e)}")
            return None

    def continuidad_function(self):
        # Open file dialog for continuity videos
        options = QFileDialog.Options()
        options |= QFileDialog.ReadOnly
        files, _ = QFileDialog.getOpenFileNames(self, "Select Continuity Video Files", "", "Videos (*.mp4 *.avi *.mov *.mkv *.wmv)")

        if files:
            # Store all analysis results for the report
            analysis_results = []
            
            for video_path in files:
                # Open the video file
                cap = cv2.VideoCapture(video_path)
                if not cap.isOpened():
                    QMessageBox.warning(self, "Error", f"Error opening video file {video_path}.")
                    continue

                frame_count = 0
                euclidean_distance = []
                frames = []
                discontinuities = []  # Store detected discontinuities
                
                prev_frame = None
                fps = cap.get(cv2.CAP_PROP_FPS)
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                duration = total_frames / fps if fps > 0 else 0

                while True:
                    ret, frame = cap.read()
                    if not ret:
                        print("> End of video.")
                        break
                    
                    if prev_frame is not None:
                        A = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
                        B = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

                        histA = cv2.calcHist([A], [0], None, [256], [0, 256])
                        cv2.normalize(histA, histA, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)
                        histB = cv2.calcHist([B], [0], None, [256], [0, 256])
                        cv2.normalize(histB, histB, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)
                        value = 1 - cv2.compareHist(histA, histB, cv2.HISTCMP_CORREL)
                        
                        # Check for discontinuity (threshold > 1)
                        if value > 1:
                            time_seconds = frame_count / fps if fps > 0 else frame_count
                            discontinuity_info = {
                                'frame': frame_count,
                                'time': time_seconds,
                                'distance': value
                            }
                            discontinuities.append(discontinuity_info)
                            
                            # Save comparison image
                            comb = np.concatenate((prev_frame, frame), axis=1)
                            discontinuity_filename = f'Discontinuidad_frame_{frame_count}.jpg'
                            cv2.imwrite(discontinuity_filename, comb)
                        
                        euclidean_distance.append(value)
                    
                    prev_frame = frame
                    frame_count += 1

                cap.release()

                # Generate and save plot with better formatting
                plt.figure(figsize=(12, 8))
                plt.plot(euclidean_distance, linewidth=1.5, color='blue', alpha=0.8)
                plt.xlabel('Número de Frame', fontsize=12, fontweight='bold')
                plt.ylabel('Distancia de Correlación', fontsize=12, fontweight='bold')
                plt.title(f'Análisis de Continuidad - {os.path.basename(video_path)}', fontsize=14, fontweight='bold')
                plt.grid(True, alpha=0.3)
                
                # Mark discontinuities on the plot with improved visibility
                for disc in discontinuities:
                    if disc['frame'] - 1 < len(euclidean_distance):
                        plt.axvline(x=disc['frame'] - 1, color='red', linestyle='--', alpha=0.8, linewidth=2)
                        # Add text annotation for each discontinuity
                        plt.annotate(f'Frame {disc["frame"]}', 
                                   xy=(disc['frame'] - 1, euclidean_distance[disc['frame'] - 1]), 
                                   xytext=(10, 10), 
                                   textcoords='offset points',
                                   bbox=dict(boxstyle='round,pad=0.3', facecolor='red', alpha=0.7),
                                   fontsize=8, color='white', fontweight='bold')
                
                # Add threshold line
                plt.axhline(y=1.0, color='orange', linestyle=':', alpha=0.7, linewidth=2, 
                          label='Umbral de Discontinuidad (1.0)')
                plt.legend()
                
                # Improve plot appearance
                plt.tight_layout()
                
                # Save plot with unique name and high quality
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                plot_filename = f'grafico_continuidad_{os.path.splitext(os.path.basename(video_path))[0]}_{timestamp}.png'
                plt.savefig(plot_filename, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
                
                # Show the plot
                plt.show()
                
                print(f"Gráfico guardado como: {plot_filename}")

                # Store results for this video
                video_result = {
                    'video_path': video_path,
                    'video_name': os.path.basename(video_path),
                    'total_frames': frame_count,
                    'fps': fps,
                    'duration': duration,
                    'discontinuities': discontinuities,
                    'euclidean_distances': euclidean_distance,
                    'plot_filename': plot_filename,  # Ensure this is stored
                    'max_distance': max(euclidean_distance) if euclidean_distance else 0,
                    'avg_distance': np.mean(euclidean_distance) if euclidean_distance else 0
                }
                analysis_results.append(video_result)

            # Generate DOCX report with embedded graphs
            report_filename = self.generate_continuity_report(analysis_results)
            
            if report_filename:
                QMessageBox.information(self, "Processing Complete", 
                                      f"Análisis de continuidad completado para {len(files)} archivo(s).\n"
                                      f"Informe DOCX generado: {report_filename}\n"
                                      f"Los gráficos han sido incluidos en el informe.")
            else:
                QMessageBox.warning(self, "Advertencia", 
                                  "El análisis se completó pero hubo problemas generando el informe.")

        else:
            QMessageBox.warning(self, "No Files Selected", "No continuity video files were selected.")

    def ela_analysis(self, frame, SCALE=50, QUALITY=200):
        _, compressed_image_buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), QUALITY])
        compressed_image = cv2.imdecode(compressed_image_buffer, 1)

        diff = np.abs(frame.astype(np.float32) - compressed_image.astype(np.float32)) * SCALE
        output_image = diff.astype(np.uint8)

        gray_output = cv2.cvtColor(output_image, cv2.COLOR_BGR2GRAY)
        _, thresh = cv2.threshold(gray_output, 30, 255, cv2.THRESH_BINARY)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for contour in contours:
            if cv2.contourArea(contour) > 40:
                x, y, w, h = cv2.boundingRect(contour)
                cv2.rectangle(output_image, (x, y), (x + w, y + h), (0, 0, 255), 2)
        return output_image

    def generate_continuity_report(self, analysis_results):
        """Generate a DOCX report with continuity analysis results"""
        try:
            # Create a new document
            doc = Document()
            
            # Add title
            title = doc.add_heading('Informe de Análisis de Continuidad de Video', 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Add date and time
            doc.add_paragraph(f'Fecha de análisis: {datetime.now().strftime("%d/%m/%Y %H:%M:%S")}')
            doc.add_paragraph()
            
            # Add summary section
            doc.add_heading('Resumen Ejecutivo', level=1)
            total_videos = len(analysis_results)
            total_discontinuities = sum(len(result['discontinuities']) for result in analysis_results)
            
            summary_para = doc.add_paragraph()
            summary_para.add_run(f'Total de videos analizados: ').bold = True
            summary_para.add_run(f'{total_videos}\n')
            summary_para.add_run(f'Total de discontinuidades detectadas: ').bold = True
            summary_para.add_run(f'{total_discontinuities}\n')
            
            if total_discontinuities > 0:
                summary_para.add_run('Estado: ').bold = True
                summary_para.add_run('Se detectaron posibles cortes o ediciones en el/los video(s)\n')
                summary_para.add_run('Discontinuidades promedio por video: ').bold = True
                summary_para.add_run(f'{total_discontinuities / total_videos:.1f}\n')
            else:
                summary_para.add_run('Estado: ').bold = True
                summary_para.add_run('No se detectaron discontinuidades significativas')
            
            doc.add_page_break()
            
            # Detailed analysis for each video
            for i, result in enumerate(analysis_results, 1):
                doc.add_heading(f'Análisis Detallado - Video {i}', level=1)
                
                # Video information
                info_table = doc.add_table(rows=6, cols=2)
                info_table.style = 'Table Grid'
                
                info_data = [
                    ('Nombre del archivo:', result['video_name']),
                    ('Ruta completa:', result['video_path']),
                    ('Total de frames:', str(result['total_frames'])),
                    ('FPS:', f"{result['fps']:.2f}"),
                    ('Duración:', f"{result['duration']:.2f} segundos"),
                    ('Discontinuidades detectadas:', str(len(result['discontinuities'])))
                ]
                
                for row, (label, value) in enumerate(info_data):
                    info_table.cell(row, 0).text = label
                    info_table.cell(row, 0).paragraphs[0].runs[0].bold = True
                    info_table.cell(row, 1).text = value
                
                doc.add_paragraph()
                
                # Statistics
                doc.add_heading('Estadísticas de Distancia', level=2)
                stats_para = doc.add_paragraph()
                stats_para.add_run('Distancia máxima: ').bold = True
                stats_para.add_run(f'{result["max_distance"]:.4f}\n')
                stats_para.add_run('Distancia promedio: ').bold = True
                stats_para.add_run(f'{result["avg_distance"]:.4f}\n')
                
                # Add graph BEFORE discontinuities section for better layout
                doc.add_heading('Gráfico de Análisis de Continuidad', level=2)
                
                # Check if graph file exists and add it to the document
                if 'plot_filename' in result and os.path.exists(result['plot_filename']):
                    try:
                        # Add explanatory text before the graph
                        graph_explanation = doc.add_paragraph()
                        graph_explanation.add_run('El siguiente gráfico muestra la distancia entre frames consecutivos a lo largo del video. ')
                        graph_explanation.add_run('Los picos elevados (especialmente valores > 1.0) ').bold = True
                        graph_explanation.add_run('indican posibles discontinuidades o cortes en el video:')
                        
                        doc.add_paragraph()  # Add some space
                        
                        # Insert the graph with appropriate size
                        doc.add_picture(result['plot_filename'], width=Inches(6.5))
                        
                        # Center the image
                        last_paragraph = doc.paragraphs[-1]
                        last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        
                        doc.add_paragraph()  # Add space after graph
                        
                        # Add graph interpretation
                        interpretation_para = doc.add_paragraph()
                        interpretation_para.add_run('Interpretación del gráfico: ').bold = True
                        interpretation_para.add_run(
                            f'El gráfico muestra {len(result["euclidean_distances"])} comparaciones entre frames consecutivos. '
                            f'La línea roja discontinua marca los puntos donde se detectaron discontinuidades '
                            f'(distancia > 1.0), indicando posibles cortes o transiciones abruptas en el contenido.'
                        )
                        
                    except Exception as e:
                        error_para = doc.add_paragraph()
                        error_para.add_run('Error al insertar gráfico: ').bold = True
                        error_para.add_run(f'{str(e)}')
                        error_para.add_run(f'\nRuta del archivo: {result["plot_filename"]}')
                        print(f"Error insertando gráfico {result['plot_filename']}: {str(e)}")
                else:
                    no_graph_para = doc.add_paragraph()
                    no_graph_para.add_run('Gráfico no disponible. ')
                    if 'plot_filename' in result:
                        no_graph_para.add_run(f'Archivo esperado: {result["plot_filename"]}')
                    print(f"Archivo de gráfico no encontrado: {result.get('plot_filename', 'No especificado')}")
                
                doc.add_paragraph()
                
                # Discontinuities section
                if result['discontinuities']:
                    doc.add_heading('Discontinuidades Detectadas', level=2)
                    
                    # Create table for discontinuities
                    disc_table = doc.add_table(rows=1, cols=4)
                    disc_table.style = 'Table Grid'
                    
                    # Header row
                    header_cells = disc_table.rows[0].cells
                    header_cells[0].text = 'Frame'
                    header_cells[1].text = 'Tiempo (s)'
                    header_cells[2].text = 'Tiempo (mm:ss)'
                    header_cells[3].text = 'Distancia'
                    
                    # Make header bold
                    for cell in header_cells:
                        for paragraph in cell.paragraphs:
                            for run in paragraph.runs:
                                run.bold = True
                    
                    # Add discontinuity data
                    for disc in result['discontinuities']:
                        row_cells = disc_table.add_row().cells
                        row_cells[0].text = str(disc['frame'])
                        row_cells[1].text = f"{disc['time']:.2f}"
                        
                        # Convert to mm:ss format
                        minutes = int(disc['time'] // 60)
                        seconds = int(disc['time'] % 60)
                        row_cells[2].text = f"{minutes:02d}:{seconds:02d}"
                        
                        row_cells[3].text = f"{disc['distance']:.4f}"
                    
                    doc.add_paragraph()
                    
                    # Add interpretation
                    interpretation = doc.add_paragraph()
                    interpretation.add_run('Interpretación de discontinuidades: ').bold = True
                    interpretation.add_run(
                        'Las discontinuidades detectadas (distancia > 1.0) indican posibles cortes, '
                        'ediciones o cambios abruptos en el contenido del video. Estos puntos requieren '
                        'revisión manual para determinar si son ediciones intencionales o indicativos '
                        'de manipulación. Observe la correspondencia entre los picos del gráfico y las '
                        'entradas de esta tabla.'
                    )
                else:
                    doc.add_heading('Discontinuidades Detectadas', level=2)
                    no_disc_para = doc.add_paragraph('No se detectaron discontinuidades significativas en este video.')
                    no_disc_para.add_run(' Esto sugiere continuidad en el contenido sin cortes abruptos evidentes.')
                
                # Add page break between videos (except for the last one)
                if i < len(analysis_results):
                    doc.add_page_break()
            
            # Add conclusions section
            doc.add_page_break()
            doc.add_heading('Conclusiones y Recomendaciones', level=1)
            
            conclusions = doc.add_paragraph()
            if total_discontinuities > 0:
                conclusions.add_run('Conclusiones:').bold = True
                conclusions.add_run(
                    f'\n• Se analizaron {total_videos} video(s) y se detectaron {total_discontinuities} '
                    f'discontinuidad(es) que podrían indicar ediciones o cortes.\n'
                    '• Las discontinuidades se identificaron mediante el análisis de correlación '
                    'de histogramas entre frames consecutivos.\n'
                    '• Los puntos marcados requieren verificación manual para determinar su naturaleza.\n\n'
                )
                conclusions.add_run('Recomendaciones:').bold = True
                conclusions.add_run(
                    '\n• Revisar manualmente los frames marcados como discontinuidades.\n'
                    '• Analizar el contexto de cada corte detectado.\n'
                    '• Considerar realizar análisis adicionales si se requiere mayor precisión.\n'
                    '• Documentar cualquier hallazgo relevante para futuras referencias.'
                )
            else:
                conclusions.add_run('Conclusiones:').bold = True
                conclusions.add_run(
                    f'\n• Se analizaron {total_videos} video(s) sin detectar discontinuidades significativas.\n'
                    '• El análisis sugiere continuidad en el contenido del video.\n'
                    '• No se identificaron indicios evidentes de ediciones o cortes abruptos.\n\n'
                )
                conclusions.add_run('Recomendaciones:').bold = True
                conclusions.add_run(
                    '\n• Los resultados indican continuidad aparente en el material analizado.\n'
                    '• Se recomienda mantener estos resultados como referencia.\n'
                    '• Considerar análisis complementarios si se requiere verificación adicional.'
                )
            
            # Add methodology section
            doc.add_heading('Metodología Empleada', level=1)
            methodology = doc.add_paragraph()
            methodology.add_run('Técnica utilizada: ').bold = True
            methodology.add_run('Análisis de correlación de histogramas\n')
            methodology.add_run('Umbral de detección: ').bold = True
            methodology.add_run('Distancia > 1.0\n')
            methodology.add_run('Procesamiento: ').bold = True
            methodology.add_run(
                'Conversión a escala de grises, cálculo de histogramas normalizados, '
                'comparación mediante correlación entre frames consecutivos.'
            )
            
            # Save the document
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            doc_filename = f'Informe_Continuidad_{timestamp}.docx'
            doc.save(doc_filename)
            
            print(f"Informe de continuidad generado con gráficos incluidos: {doc_filename}")
            return doc_filename
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error generando el informe DOCX: {str(e)}")
            print(f"Error detallado en generate_continuity_report: {str(e)}")
            return None

    def extract_frames_function(self):
        """Extract frames from video with user-specified parameters"""
        # Open file dialog for video selection
        options = QFileDialog.Options()
        options |= QFileDialog.ReadOnly
        files, _ = QFileDialog.getOpenFileNames(self, "Seleccionar Videos para Extraer Fotogramas", "", "Videos (*.mp4 *.avi *.mov *.mkv *.wmv)")

        if not files:
            QMessageBox.warning(self, "No Files Selected", "No se seleccionaron archivos de video.")
            return

        for video_path in files:
            # Open video to get properties
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                QMessageBox.warning(self, "Error", f"Error abriendo el archivo de video {video_path}.")
                continue

            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            cap.release()

            # Show configuration dialog
            config_dialog = FrameExtractionDialog(total_frames, fps)
            if config_dialog.exec_() != QDialog.Accepted:
                continue

            config = config_dialog.get_config()
            
            # Validate configuration
            if not config['color_frames'] and not config['grayscale_frames']:
                QMessageBox.warning(self, "Configuración inválida", 
                                  "Debe seleccionar al menos una opción de salida (color o escala de grises).")
                continue
            
            if not config['output_dir']:
                QMessageBox.warning(self, "Directorio requerido", 
                                  "Debe seleccionar un directorio de salida.")
                continue

            # Extract frames
            self.extract_frames_from_video(video_path, config)

    def extract_frames_from_video(self, video_path, config):
        """Extract frames from a single video based on configuration"""
        try:
            # Create output directories
            video_name = os.path.splitext(os.path.basename(video_path))[0]
            base_output_dir = os.path.join(config['output_dir'], f"{video_name}_frames")
            
            if not os.path.exists(base_output_dir):
                os.makedirs(base_output_dir)
            
            color_dir = None
            gray_dir = None
            
            if config['color_frames']:
                color_dir = os.path.join(base_output_dir, "color")
                if not os.path.exists(color_dir):
                    os.makedirs(color_dir)
            
            if config['grayscale_frames']:
                gray_dir = os.path.join(base_output_dir, "grayscale")
                if not os.path.exists(gray_dir):
                    os.makedirs(gray_dir)

            # Open video
            cap = cv2.VideoCapture(video_path)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)

            # Determine frame range
            if config['all_frames']:
                start_frame, end_frame = 1, total_frames
            else:
                start_frame, end_frame = config['start_frame'], config['end_frame']

            # Calculate frames to extract
            frames_to_extract = list(range(start_frame, end_frame + 1, config['skip_frames']))
            total_extractions = len(frames_to_extract)

            # Create progress dialog
            progress = QProgressBar()
            progress.setWindowTitle(f"Extrayendo fotogramas - {video_name}")
            progress.setRange(0, total_extractions)
            progress.show()

            extracted_count = 0
            extraction_info = []
            brightness_value = config.get('brightness_adjustment', 20)

            for i, frame_number in enumerate(frames_to_extract):
                # Set frame position
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number - 1)
                ret, frame = cap.read()
                
                if not ret:
                    print(f"Error leyendo frame {frame_number}")
                    continue

                # Calculate time
                time_seconds = (frame_number - 1) / fps if fps > 0 else 0
                time_formatted = f"{int(time_seconds // 60):02d}m{int(time_seconds % 60):02d}s"

                # Apply brightness adjustment first
                brightened_frame = self.adjust_brightness(frame, brightness_value)

                # Save color frame (brightened)
                if config['color_frames'] and color_dir:
                    color_filename = f"frame_{frame_number:06d}_t{time_seconds:.2f}s_bright{brightness_value:+d}.png"
                    color_path = os.path.join(color_dir, color_filename)
                    cv2.imwrite(color_path, brightened_frame)

                # Save grayscale frame (from brightened color frame)
                if config['grayscale_frames'] and gray_dir:
                    gray_frame = cv2.cvtColor(brightened_frame, cv2.COLOR_BGR2GRAY)
                    gray_filename = f"frame_{frame_number:06d}_t{time_seconds:.2f}s_bright{brightness_value:+d}_gray.png"
                    gray_path = os.path.join(gray_dir, gray_filename)
                    cv2.imwrite(gray_path, gray_frame)

                # Store extraction info
                frame_info = {
                    'frame_number': frame_number,
                    'time_seconds': time_seconds,
                    'time_formatted': time_formatted,
                    'brightness_applied': brightness_value,
                    'color_saved': config['color_frames'],
                    'grayscale_saved': config['grayscale_frames']
                }
                extraction_info.append(frame_info)

                extracted_count += 1
                progress.setValue(i + 1)
                
                # Process events to keep UI responsive
                QApplication.processEvents()

            cap.release()
            progress.close()

            # Generate extraction report
            self.generate_frame_extraction_report(video_path, config, extraction_info, base_output_dir)

            QMessageBox.information(self, "Extracción Completada", 
                                  f"Extracción completada exitosamente.\n\n"
                                  f"Video: {os.path.basename(video_path)}\n"
                                  f"Fotogramas extraídos: {extracted_count}\n"
                                  f"Ajuste de brillo aplicado: {brightness_value:+d}\n"
                                  f"Directorio de salida: {base_output_dir}")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error durante la extracción de fotogramas: {str(e)}")

    def adjust_brightness(self, image, brightness_value):
        """
        Ajusta el brillo de una imagen
        brightness_value: valor entre -100 y 100
        """
        if brightness_value == 0:
            return image
        
        # Convertir a float para evitar overflow
        image_float = image.astype(np.float32)
        
        # Aplicar ajuste de brillo
        brightened = image_float + brightness_value
        
        # Asegurar que los valores estén en el rango [0, 255]
        brightened = np.clip(brightened, 0, 255)
        
        # Convertir de vuelta a uint8
        return brightened.astype(np.uint8)

    def convert_grayscale_function(self):
        """Convert selected images to grayscale and save them in a separate directory"""
        # Open file dialog for image selection
        options = QFileDialog.Options()
        options |= QFileDialog.ReadOnly
        files, _ = QFileDialog.getOpenFileNames(
            self, 
            "Seleccionar Imágenes para Convertir a Escala de Grises", 
            "", 
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.webp)"
        )

        if not files:
            QMessageBox.warning(self, "No Files Selected", "No se seleccionaron archivos de imagen.")
            return

        # Ask user to select output directory
        output_dir = QFileDialog.getExistingDirectory(
            self, 
            "Seleccionar Directorio de Salida para Imágenes en Escala de Grises"
        )
        
        if not output_dir:
            QMessageBox.warning(self, "Directorio requerido", "Debe seleccionar un directorio de salida.")
            return

        # Create subdirectory for grayscale images
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        grayscale_dir = os.path.join(output_dir, f"imagenes_escala_grises_{timestamp}")
        
        if not os.path.exists(grayscale_dir):
            os.makedirs(grayscale_dir)

        # Create progress bar
        progress = QProgressBar()
        progress.setWindowTitle("Convirtiendo imágenes a escala de grises")
        progress.setRange(0, len(files))
        progress.show()

        converted_images = []
        conversion_errors = []

        for i, file_path in enumerate(files):
            try:
                # Read the image
                image = cv2.imread(file_path)
                
                if image is None:
                    conversion_errors.append(f"No se pudo leer: {os.path.basename(file_path)}")
                    continue

                # Convert to grayscale
                gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

                # Generate output filename
                original_name = os.path.splitext(os.path.basename(file_path))[0]
                original_ext = os.path.splitext(file_path)[1].lower()
                
                # Use .png for better quality preservation if original was not .png
                if original_ext != '.png':
                    output_filename = f"{original_name}_gray.png"
                else:
                    output_filename = f"{original_name}_gray{original_ext}"
                
                output_path = os.path.join(grayscale_dir, output_filename)

                # Save grayscale image
                success = cv2.imwrite(output_path, gray_image)
                
                if success:
                    # Get image dimensions
                    height, width = gray_image.shape
                    original_height, original_width = image.shape[:2]
                    
                    image_info = {
                        'original_path': file_path,
                        'original_name': os.path.basename(file_path),
                        'output_path': output_path,
                        'output_name': output_filename,
                        'original_size': (original_width, original_height),
                        'grayscale_size': (width, height),
                        'original_channels': 3 if len(image.shape) == 3 else 1,
                        'file_size_original': os.path.getsize(file_path),
                        'file_size_grayscale': os.path.getsize(output_path)
                    }
                    converted_images.append(image_info)
                    
                    print(f"Convertido: {os.path.basename(file_path)} -> {output_filename}")
                else:
                    conversion_errors.append(f"Error guardando: {os.path.basename(file_path)}")
                    
            except Exception as e:
                conversion_errors.append(f"Error procesando {os.path.basename(file_path)}: {str(e)}")
                print(f"Error converting {file_path}: {str(e)}")

            # Update progress
            progress.setValue(i + 1)
            QApplication.processEvents()

        progress.close()

        # Generate conversion report
        report_path = self.generate_grayscale_conversion_report(
            converted_images, 
            conversion_errors, 
            grayscale_dir, 
            files
        )

        # Show completion message
        success_count = len(converted_images)
        error_count = len(conversion_errors)
        
        message = f"Conversión completada:\n\n"
        message += f"• Imágenes convertidas exitosamente: {success_count}\n"
        message += f"• Errores encontrados: {error_count}\n"
        message += f"• Directorio de salida: {grayscale_dir}\n"
        
        if report_path:
            message += f"• Informe generado: {os.path.basename(report_path)}"

        if error_count > 0:
            message += f"\n\nErrores:\n" + "\n".join(conversion_errors[:5])
            if error_count > 5:
                message += f"\n... y {error_count - 5} errores adicionales (ver informe completo)"

        if success_count > 0:
            QMessageBox.information(self, "Conversión Completada", message)
        else:
            QMessageBox.warning(self, "Conversión Fallida", 
                              f"No se pudieron convertir las imágenes.\n\nErrores:\n" + 
                              "\n".join(conversion_errors))

    def generate_grayscale_conversion_report(self, converted_images, conversion_errors, output_dir, original_files):
        """Generate a report for the grayscale conversion process"""
        try:
            # Create report document
            doc = Document()
            
            # Title
            title = doc.add_heading('Informe de Conversión a Escala de Grises', 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Basic info
            doc.add_paragraph(f'Fecha de conversión: {datetime.now().strftime("%d/%m/%Y %H:%M:%S")}')
            doc.add_paragraph()
            
            # Summary section
            doc.add_heading('Resumen de Conversión', level=1)
            
            summary_table = doc.add_table(rows=5, cols=2)
            summary_table.style = 'Table Grid'
            
            total_files = len(original_files)
            success_count = len(converted_images)
            error_count = len(conversion_errors)
            success_rate = (success_count / total_files * 100) if total_files > 0 else 0
            
            summary_data = [
                ('Total de archivos seleccionados:', str(total_files)),
                ('Conversiones exitosas:', str(success_count)),
                ('Errores encontrados:', str(error_count)),
                ('Tasa de éxito:', f"{success_rate:.1f}%"),
                ('Directorio de salida:', output_dir)
            ]
            
            for row, (label, value) in enumerate(summary_data):
                summary_table.cell(row, 0).text = label
                summary_table.cell(row, 0).paragraphs[0].runs[0].bold = True
                summary_table.cell(row, 1).text = value
            
            doc.add_paragraph()
            
            # Successful conversions section
            if converted_images:
                doc.add_heading('Imágenes Convertidas Exitosamente', level=1)
                
                # Create table for successful conversions
                conv_table = doc.add_table(rows=1, cols=6)
                conv_table.style = 'Table Grid'
                
                # Headers
                headers = ['Imagen Original', 'Imagen Convertida', 'Resolución Original', 'Tamaño Original (KB)', 'Tamaño Convertido (KB)', 'Reducción (%)']
                header_cells = conv_table.rows[0].cells
                for j, header in enumerate(headers):
                    header_cells[j].text = header
                    header_cells[j].paragraphs[0].runs[0].bold = True
                
                # Add conversion data
                for img_info in converted_images:
                    row_cells = conv_table.add_row().cells
                    
                    original_size_kb = img_info['file_size_original'] / 1024
                    grayscale_size_kb = img_info['file_size_grayscale'] / 1024
                    size_reduction = ((original_size_kb - grayscale_size_kb) / original_size_kb * 100) if original_size_kb > 0 else 0
                    
                    row_cells[0].text = img_info['original_name']
                    row_cells[1].text = img_info['output_name']
                    row_cells[2].text = f"{img_info['original_size'][0]}x{img_info['original_size'][1]}"
                    row_cells[3].text = f"{original_size_kb:.1f}"
                    row_cells[4].text = f"{grayscale_size_kb:.1f}"
                    row_cells[5].text = f"{size_reduction:.1f}%"
                
                doc.add_paragraph()
                
                # Statistics
                if len(converted_images) > 1:
                    doc.add_heading('Estadísticas de Conversión', level=2)
                    
                    total_original_size = sum(img['file_size_original'] for img in converted_images)
                    total_grayscale_size = sum(img['file_size_grayscale'] for img in converted_images)
                    avg_reduction = ((total_original_size - total_grayscale_size) / total_original_size * 100) if total_original_size > 0 else 0
                    
                    stats_para = doc.add_paragraph()
                    stats_para.add_run('Tamaño total original: ').bold = True
                    stats_para.add_run(f'{total_original_size / (1024*1024):.2f} MB\n')
                    stats_para.add_run('Tamaño total convertido: ').bold = True
                    stats_para.add_run(f'{total_grayscale_size / (1024*1024):.2f} MB\n')
                    stats_para.add_run('Reducción promedio de tamaño: ').bold = True
                    stats_para.add_run(f'{avg_reduction:.1f}%\n')
                    stats_para.add_run('Espacio ahorrado: ').bold = True
                    stats_para.add_run(f'{(total_original_size - total_grayscale_size) / (1024*1024):.2f} MB')

            # Errors section
            if conversion_errors:
                doc.add_paragraph()
                doc.add_heading('Errores Encontrados', level=1)
                
                error_para = doc.add_paragraph()
                error_para.add_run('Los siguientes archivos no pudieron ser procesados:\n\n').bold = True
                
                for i, error in enumerate(conversion_errors, 1):
                    error_para.add_run(f'{i}. {error}\n')

            # Technical information
            doc.add_paragraph()
            doc.add_heading('Información Técnica', level=1)
            
            tech_para = doc.add_paragraph()
            tech_para.add_run('Método de conversión: ').bold = True
            tech_para.add_run('OpenCV cv2.cvtColor() con CV_BGR2GRAY\n')
            tech_para.add_run('Formatos soportados: ').bold = True
            tech_para.add_run('PNG, JPG, JPEG, BMP, GIF, TIFF, WEBP\n')
            tech_para.add_run('Formato de salida: ').bold = True
            tech_para.add_run('PNG para preservar calidad, mismo formato para archivos PNG originales\n')
            tech_para.add_run('Convención de nombres: ').bold = True
            tech_para.add_run('nombre_original_gray.extension')

            # Save report
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_filename = f"Informe_Conversion_Escala_Grises_{timestamp}.docx"
            report_path = os.path.join(output_dir, report_filename)
            doc.save(report_path)
            
            print(f"Informe de conversión generado: {report_path}")
            return report_path
            
        except Exception as e:
            print(f"Error generando informe de conversión: {str(e)}")
            QMessageBox.warning(self, "Error de informe", f"Error generando el informe: {str(e)}")
            return None

    def display_image(self, pixmap, ela_image):
        # Create a new window to display the image
        image_window = ImageWindow(pixmap, ela_image)
        image_window.setWindowTitle("ELA Result")
        image_window.setGeometry(100, 100, pixmap.width(), pixmap.height())

        # Keep a reference to the window
        self.image_windows.append(image_window)

        # Show the new window
        image_window.show()

class ImageWindow(QWidget):
    def __init__(self, pixmap, ela_image):
        super().__init__()
        self.ela_image = ela_image

        # Set up the label to display the image
        label = QLabel(self)
        label.setPixmap(pixmap)

        # Set layout
        layout = QVBoxLayout()
        layout.addWidget(label)
        self.setLayout(layout)

        # Enable right-click context menu
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.open_menu)

    def open_menu(self, position):
        menu = QMenu(self)

        save_action = menu.addAction("Save As")
        save_action.triggered.connect(self.save_image)

        menu.exec_(QCursor.pos())

    def save_image(self):
        # Open a file dialog to save the image
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Image As", "", "Images (*.png *.jpg *.jpeg *.bmp);;All Files (*)", options=options)
        if file_path:
            cv2.imwrite(file_path, self.ela_image)
            QMessageBox.information(self, "Image Saved", f"Image saved to {file_path}")

    def display_image(self, pixmap, ela_image):
        # Create a new window to display the image
        image_window = ImageWindow(pixmap, ela_image)
        image_window.setWindowTitle("ELA Result")
        image_window.setGeometry(100, 100, pixmap.width(), pixmap.height())

        # Keep a reference to the window
        self.image_windows.append(image_window)

        # Show the new window
        image_window.show()

class ImageWindow(QWidget):
    def __init__(self, pixmap, ela_image):
        super().__init__()
        self.ela_image = ela_image

        # Set up the label to display the image
        label = QLabel(self)
        label.setPixmap(pixmap)

        # Set layout
        layout = QVBoxLayout()
        layout.addWidget(label)
        self.setLayout(layout)

        # Enable right-click context menu
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.open_menu)

    def open_menu(self, position):
        menu = QMenu(self)

        save_action = menu.addAction("Save As")
        save_action.triggered.connect(self.save_image)

        menu.exec_(QCursor.pos())

    def save_image(self):
        # Open a file dialog to save the image
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Image As", "", "Images (*.png *.jpg *.jpeg *.bmp);;All Files (*)", options=options)
        if file_path:
            cv2.imwrite(file_path, self.ela_image)
            QMessageBox.information(self, "Image Saved", f"Image saved to {file_path}")

    def display_image(self, pixmap, ela_image):
        # Create a new window to display the image
        image_window = ImageWindow(pixmap, ela_image)
        image_window.setWindowTitle("ELA Result")
        image_window.setGeometry(100, 100, pixmap.width(), pixmap.height())

        # Keep a reference to the window
        self.image_windows.append(image_window)

        # Show the new window
        image_window.show()

class ImageWindow(QWidget):
    def __init__(self, pixmap, ela_image):
        super().__init__()
        self.ela_image = ela_image

        # Set up the label to display the image
        label = QLabel(self)
        label.setPixmap(pixmap)

        # Set layout
        layout = QVBoxLayout()
        layout.addWidget(label)
        self.setLayout(layout)

        # Enable right-click context menu
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.open_menu)

    def open_menu(self, position):
        menu = QMenu(self)

        save_action = menu.addAction("Save As")
        save_action.triggered.connect(self.save_image)

        menu.exec_(QCursor.pos())

    def save_image(self):
        # Open a file dialog to save the image
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Image As", "", "Images (*.png *.jpg *.jpeg *.bmp);;All Files (*)", options=options)
        if file_path:
            cv2.imwrite(file_path, self.ela_image)
            QMessageBox.information(self, "Image Saved", f"Image saved to {file_path}")

    def display_image(self, pixmap, ela_image):
        # Create a new window to display the image
        image_window = ImageWindow(pixmap, ela_image)
        image_window.setWindowTitle("ELA Result")
        image_window.setGeometry(100, 100, pixmap.width(), pixmap.height())

        # Keep a reference to the window
        self.image_windows.append(image_window)

        # Show the new window
        image_window.show()

class ImageWindow(QWidget):
    def __init__(self, pixmap, ela_image):
        super().__init__()
        self.ela_image = ela_image

        # Set up the label to display the image
        label = QLabel(self)
        label.setPixmap(pixmap)

        # Set layout
        layout = QVBoxLayout()
        layout.addWidget(label)
        self.setLayout(layout)

        # Enable right-click context menu
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.open_menu)

    def open_menu(self, position):
        menu = QMenu(self)

        save_action = menu.addAction("Save As")
        save_action.triggered.connect(self.save_image)

        menu.exec_(QCursor.pos())

    def save_image(self):
        # Open a file dialog to save the image
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Image As", "", "Images (*.png *.jpg *.jpeg *.bmp);;All Files (*)", options=options)
        if file_path:
            cv2.imwrite(file_path, self.ela_image)
            QMessageBox.information(self, "Image Saved", f"Image saved to {file_path}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    gui = SimpleGUI()
    gui.show()
    sys.exit(app.exec_())
