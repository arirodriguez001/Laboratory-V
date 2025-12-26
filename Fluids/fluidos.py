# -*- coding: utf-8 -*-
"""
Created on Fri Sep 26 10:11:06 2025

@author: Publico
"""

# -*- coding: utf-8 -*-

import cv2
import os

# Ruta al archivo .mov (modificá esto si hace falta)
video_path = r"C:\Users\publico\Desktop\medicion_prueba2.mov"

# Verificar si el archivo existe
if not os.path.isfile(video_path):
    print(" El archivo no existe en la ruta indicada.")
    exit()

# Abrir el video
cap = cv2.VideoCapture(video_path)

# Verificar que se pudo abrir
if not cap.isOpened():
    print(" Error al abrir el video. Verificá el formato o los códecs.")
    exit()

# Obtener propiedades del video
fps = int(cap.get(cv2.CAP_PROP_FPS))
width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# Configurar salida (.mov en blanco y negro)
out = cv2.VideoWriter(
    "2bynl5g1medicion_prueba.mov",  # nombre de salida
    cv2.VideoWriter_fourcc(*"avc1"),  # códec H.264 compatible con .mov
    fps,
    (width, height),
    isColor=False
)

print("Procesando video...")

# Procesar cada cuadro
while True:
    ret, frame = cap.read()
    if not ret:
        print("Video procesado correctamente.")
        break

    # Convertir a escala de grises
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Estimar el fondo con desenfoque (para corrección de iluminación)
    background = cv2.medianBlur(gray, 51)
    corrected = cv2.subtract(gray, background)

    # Threshold automático con Otsu
    _, thresh = cv2.threshold(
        corrected, 0, 255,  # (0, 255) -> blanco y negro
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )

    # Escribir el cuadro procesado
    out.write(thresh)

    # Mostrar el proceso (opcional)
    cv2.imshow("Original", gray)
    cv2.imshow("Corregida", corrected)
    cv2.imshow("Threshold (Blanco y Negro)", thresh)

    # Salir con la tecla 'q'
    if cv2.waitKey(1) & 0xFF == ord("q"):
        print("Procesamiento interrumpido por el usuario.")
        break

# Liberar recursos
cap.release()
out.release()
cv2.destroyAllWindows()
