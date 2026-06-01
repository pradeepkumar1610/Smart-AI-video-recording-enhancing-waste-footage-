# 1. CRITICAL: Import AI engine before GUI to prevent Windows DLL errors
import torch
from ultralytics import YOLO

# 2. Standard Imports
import sys
import cv2
import os
import time
import winsound
import threading
from datetime import datetime

# 3. GUI Imports
from PyQt6.QtWidgets import (QApplication, QMainWindow, QPushButton, QVBoxLayout, 
                             QHBoxLayout, QWidget, QLabel, QTextEdit, QFrame, QLineEdit)
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QImage, QPixmap

class SmartMonitor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Sentinel - Professional Security")
        self.setMinimumSize(1100, 750)
        
        # AI & Video Settings
        self.model = YOLO('yolov8n.pt') 
        self.source = 0  # Start with Laptop Cam
        self.cap = cv2.VideoCapture(self.source)
        
        self.is_recording = False
        self.video_writer = None
        self.last_alarm_time = 0 

        if not os.path.exists("recordings"):
            os.makedirs("recordings")

        self.initUI()

    def initUI(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)

        # --- SIDEBAR ---
        sidebar = QFrame()
        sidebar.setFixedWidth(260)
        sidebar.setStyleSheet("background-color: #1a1a1a; border-radius: 5px;")
        side_layout = QVBoxLayout(sidebar)

        header = QLabel("🛡️ SECURITY CORE")
        header.setStyleSheet("color: #00ff00; font-weight: bold; font-size: 16px; margin: 10px;")
        side_layout.addWidget(header)
        
        # IP Input Field (So you don't have to edit code anymore!)
        ip_label = QLabel("Mobile IP Address:")
        ip_label.setStyleSheet("color: #aaa; font-size: 12px; margin-left: 5px;")
        side_layout.addWidget(ip_label)

        self.ip_input = QLineEdit()
        self.ip_input.setText("10.185.235.186") # Your current IP
        self.ip_input.setStyleSheet("background-color: #222; color: #00ff00; padding: 8px; border: 1px solid #444;")
        side_layout.addWidget(self.ip_input)

        self.btn_mobile = QPushButton("📱 Connect Mobile")
        self.btn_laptop = QPushButton("💻 Laptop Camera")
        self.btn_folder = QPushButton("📁 Saved Footage")
        
        for btn in [self.btn_mobile, self.btn_laptop, self.btn_folder]:
            btn.setStyleSheet("background-color: #333; color: white; padding: 12px; border: 1px solid #444; margin-top: 5px;")
            side_layout.addWidget(btn)
        
        # Connect Buttons
        self.btn_mobile.clicked.connect(self.connect_mobile)
        self.btn_laptop.clicked.connect(lambda: self.switch_source(0))
        self.btn_folder.clicked.connect(lambda: os.startfile("recordings"))
        
        side_layout.addStretch()
        main_layout.addWidget(sidebar)

        # --- MONITORING AREA ---
        content_layout = QVBoxLayout()
        self.video_screen = QLabel("Initializing AI...")
        self.video_screen.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_screen.setStyleSheet("background-color: #000; border: 2px solid #333;")
        content_layout.addWidget(self.video_screen, stretch=8)

        self.log_bar = QTextEdit()
        self.log_bar.setReadOnly(True)
        self.log_bar.setMaximumHeight(150)
        self.log_bar.setStyleSheet("background-color: #0c0c0c; color: #00ff00; font-family: 'Courier New';")
        self.add_log("SYSTEM ONLINE: Monitoring active.")
        content_layout.addWidget(self.log_bar, stretch=2)

        main_layout.addLayout(content_layout)

        self.timer = QTimer()
        self.timer.timeout.connect(self.process_frame)
        self.timer.start(30)

    def add_log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_bar.append(f"[{timestamp}] {message}")

    def connect_mobile(self):
        ip = self.ip_input.text().strip()
        # Automatically adds /video for IP Webcam stability
        url = f"http://{ip}:8080/video"
        self.switch_source(url)

    def trigger_alarm(self):
        current_time = time.time()
        if current_time - self.last_alarm_time > 5:
            self.last_alarm_time = current_time
            threading.Thread(target=self.play_sound, daemon=True).start()

    def play_sound(self):
        try:
            if os.path.exists("alarm.wav"):
                winsound.PlaySound("alarm.wav", winsound.SND_FILENAME)
            else:
                winsound.Beep(1000, 500)
        except:
            pass

    def switch_source(self, new_source):
        self.add_log(f"SWITCHING TO: {new_source}")
        self.source = new_source
        self.cap.release()
        self.cap = cv2.VideoCapture(self.source)
        
        # Buffer fix to prevent "Stream Ends Prematurely"
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1) 

    def process_frame(self):
        ret, frame = self.cap.read()
        if not ret: return

        # YOLO Detection (Class 0 is Person)
        results = self.model(frame, classes=[0], verbose=False)
        detections = results[0].boxes
        
        if len(detections) > 0:
            self.trigger_alarm()
            if not self.is_recording:
                self.start_recording(frame)
            frame = results[0].plot() 
        else:
            if self.is_recording:
                self.stop_recording()

        if self.is_recording and self.video_writer:
            self.video_writer.write(frame)

        # Convert to GUI format
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        qt_img = QImage(rgb_image.data, w, h, w * ch, QImage.Format.Format_RGB888)
        self.video_screen.setPixmap(QPixmap.fromImage(qt_img).scaled(
            self.video_screen.width(), self.video_screen.height(), Qt.AspectRatioMode.KeepAspectRatio))

    def start_recording(self, frame):
        self.is_recording = True
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = f"recordings/security_clip_{timestamp}.avi"
        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        self.video_writer = cv2.VideoWriter(filepath, fourcc, 20.0, (frame.shape[1], frame.shape[0]))
        self.add_log(f"⚠️ ALERT: PERSON DETECTED.")

    def stop_recording(self):
        self.is_recording = False
        if self.video_writer:
            self.video_writer.release()
        self.add_log("✅ AREA CLEAR: Footage saved.")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SmartMonitor()
    window.show()
    sys.exit(app.exec())