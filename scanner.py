import cv2
from pyzbar.pyzbar import decode
import numpy as np


class BarcodeScanner:
    def __init__(self, camera_index=0):

        self.camera_index = camera_index
        self.camera = None
    
    def get_available_cameras(self):

        available_cameras = []
        
        for i in range(5):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, frame = cap.read()
                if ret:
                    if i == 0:
                        name = "Laptop Camera"
                    else:
                        name = f"External Camera {i}"
                    available_cameras.append((i, name))
                cap.release()
        
        return available_cameras
    
    def set_camera(self, camera_index):

        self.camera_index = camera_index
        if self.camera is not None:
            self.camera.release()
            self.camera = None
    
    def start_camera(self):
        if self.camera is None or not self.camera.isOpened():
            self.camera = cv2.VideoCapture(self.camera_index)
            if not self.camera.isOpened():
                raise Exception(f"Could not open camera {self.camera_index}")
    
    def stop_camera(self):
        if self.camera is not None:
            self.camera.release()
            self.camera = None
    
    def get_frame(self):

        if self.camera is None or not self.camera.isOpened():
            return None
        
        ret, frame = self.camera.read()
        if ret:
            return frame
        return None
    
    def scan_barcode(self, frame):

        if frame is None:
            return None, None
        
        barcodes = decode(frame)
        
        if barcodes:
            for barcode in barcodes:
                barcode_data = barcode.data.decode('utf-8')
                barcode_type = barcode.type
                
                if barcode_type in ['EAN13', 'UPCA', 'EAN8', 'UPCE']:
                    if len(barcode_data) == 12 and barcode_data.isdigit():
                        return barcode_data, barcode_type
                    elif len(barcode_data) == 13 and barcode_data.isdigit() and barcode_data[0] == '0':
                        return barcode_data[1:], barcode_type
        
        return None, None
    
    def scan_from_camera(self, timeout=30):

        self.start_camera()
        
        import time
        start_time = time.time()
        
        try:
            while True:
                frame = self.get_frame()
                if frame is None:
                    break
                
                barcode_data, barcode_type = self.scan_barcode(frame)
                
                if barcode_data:
                    return barcode_data
                
                if time.time() - start_time > timeout:
                    break
                
                time.sleep(0.1)
        
        finally:
            self.stop_camera()
        
        return None
    
    def draw_barcode_box(self, frame):

        if frame is None:
            return None
        
        barcodes = decode(frame)
        
        for barcode in barcodes:
            points = barcode.polygon
            
            if len(points) == 4:
                pts = np.array(points, dtype=np.int32)
                pts = pts.reshape((-1, 1, 2))
                cv2.polylines(frame, [pts], True, (0, 255, 0), 3)
                
                barcode_data = barcode.data.decode('utf-8')
                barcode_type = barcode.type
                
                text = f"{barcode_type}: {barcode_data}"
                x = barcode.rect.left
                y = barcode.rect.top - 10
                cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.6, (0, 255, 0), 2)
        
        return frame
    
    def __del__(self):
        self.stop_camera()
