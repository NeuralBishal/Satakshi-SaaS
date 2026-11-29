import cv2
import numpy as np
import torch
import urllib.request
import os

class YOLODetectorOnly:
    def __init__(self):
        # We will use the TorchScript version of the model
        model_path = "yolov8n.torchscript"
        
        if not os.path.exists(model_path):
            print("Downloading TorchScript model...")
            # Download a pre-exported TorchScript model from Ultralytics
            urllib.request.urlretrieve(
                "https://github.com/ultralytics/assets/releases/download/v8.1.0/yolov8n.torchscript", 
                model_path
            )
            
        self.model = torch.jit.load(model_path)
        self.model.eval()
        
        self.target_classes = ['person', 'car', 'bus', 'truck', 'motorcycle', 'bicycle']
        self.class_names = {0: 'person', 1: 'bicycle', 2: 'car', 3: 'motorcycle', 5: 'bus', 7: 'truck'}

    def detect(self, frame, confidence_threshold=0.5):
        h, w = frame.shape[:2]
        
        # Preprocess
        img = cv2.resize(frame, (640, 640))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = img.transpose(2, 0, 1)
        img = np.expand_dims(img, axis=0).astype(np.float32) / 255.0
        img = torch.from_numpy(img)

        # Inference
        with torch.no_grad():
            outputs = self.model(img)[0]
            
        predictions = outputs.numpy().T

        boxes = []
        confidences = []
        class_ids = []

        for pred in predictions:
            classes_scores = pred[4:]
            class_id = np.argmax(classes_scores)
            confidence = classes_scores[class_id]

            if confidence > confidence_threshold and class_id in self.class_names:
                x, y, w_box, h_box = pred[0], pred[1], pred[2], pred[3]
                
                x = int((x - w_box / 2) * (w / 640))
                y = int((y - h_box / 2) * (h / 640))
                w_box = int(w_box * (w / 640))
                h_box = int(h_box * (h / 640))

                boxes.append([x, y, w_box, h_box])
                confidences.append(float(confidence))
                class_ids.append(class_id)

        # NMS
        indices = cv2.dnn.NMSBoxes(boxes, confidences, confidence_threshold, 0.45)
        
        detections = []
        if len(indices) > 0:
            for i in indices.flatten():
                box = boxes[i]
                detections.append({
                    'class': self.class_names[class_ids[i]],
                    'confidence': confidences[i],
                    'bbox': [box[0], box[1], box[0] + box[2], box[1] + box[3]]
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