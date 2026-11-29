import cv2
import numpy as np
import torch
import ultralytics
from ultralytics import YOLO

class YOLODetectorOnly:
    def __init__(self):
        # 1. MUST allow safe globals BEFORE loading the model
        torch.serialization.add_safe_globals([ultralytics.nn.tasks.DetectionModel])
        
        # 2. Now load the model
        self.model = YOLO('yolov8n.pt')
        self.model.to('cpu')
        
        # 3. Set your class configurations
        self.target_classes = ['person', 'car', 'bus', 'truck', 'motorcycle', 'bicycle']
        self.class_names = {0: 'person', 1: 'bicycle', 2: 'car', 3: 'motorcycle', 5: 'bus', 7: 'truck'}

    def detect(self, frame, confidence_threshold=0.5):
        h, w = frame.shape[:2]
        if w > 640:
            scale = 640 / w
            frame_resized = cv2.resize(frame, (640, int(h * scale)))
        else:
            frame_resized = frame

        results = self.model(frame_resized, conf=confidence_threshold, verbose=False, device='cpu')
        detections = []
        
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                conf = float(box.conf[0])
                cls = int(box.cls[0])
                class_name = self.class_names.get(cls, 'unknown')
                
                if class_name in self.target_classes:
                    # Scale bounding boxes back to original frame size if resized
                    if w > 640:
                        x1, x2 = x1 / scale, x2 / scale
                        y1, y2 = y1 / scale, y2 / scale
                    detections.append({
                        'class': class_name, 'confidence': conf,
                        'bbox': [int(x1), int(y1), int(x2), int(y2)]
                    })
        return detections

    def draw_detections(self, frame, detections):
        colors = {'person': (255, 0, 0), 'car': (0, 255, 0), 'bus': (0, 255, 255), 'truck': (0, 165, 255)}
        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            color = colors.get(det['class'], (255, 255, 255))
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, f"{det['class']} {det['confidence']:.2f}", 
                        (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        return frame, detections