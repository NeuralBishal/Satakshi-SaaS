import cv2
import threading
import time
import threading
import time

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    print("⚠️ OpenCV not available. Camera feeds will be disabled.")

try:
    from app.services.yolo_detector import YOLODetectorOnly
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False

# Safely try to import YOLO. If it fails (like on Render), just flag it.
try:
    from app.services.yolo_detector import YOLODetectorOnly
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False

class CameraManager:
    def __init__(self):
        self.active_threads = {}
        self.frames = {}
        self.locks = {}
        self.captures = {}
        self.detector = None
        self.running = True

    def start_camera(self, camera):
        # If on Render free tier, do not start the thread
        if not YOLO_AVAILABLE:
            print(f"⚠️ AI Model not available (Free Tier). Camera {camera.name} will not start.")
            return

        if self.detector is None:
            self.detector = YOLODetectorOnly()
            
        if camera.id not in self.active_threads:
            self.frames[camera.id] = None
            self.locks[camera.id] = threading.Lock()
            thread = threading.Thread(target=self._capture_loop, args=(camera,), daemon=True)
            thread.start()
            self.active_threads[camera.id] = thread


    def stop_camera(self, camera_id):
        if camera_id in self.active_threads:
            # 1. Signal thread to stop
            del self.active_threads[camera_id]
            
            # 2. Properly release the camera resource so the OS frees the port
            if camera_id in self.captures:
                self.captures[camera_id].release()
                del self.captures[camera_id]
                
            # 3. Clean up frames and locks
            if camera_id in self.frames:
                del self.frames[camera_id]
            if camera_id in self.locks:
                del self.locks[camera_id]

    def _capture_loop(self, camera):
        url = f"{camera.protocol}://{camera.ip}:{camera.port}/video"
        cap = cv2.VideoCapture(url)
        self.captures[camera.id] = cap
        
        while self.running and camera.id in self.active_threads:
            ret, frame = cap.read()
            if not ret:
                # Properly close the dead connection before retrying
                cap.release()
                time.sleep(2)
                
                # Check if we should still be running before reconnecting
                if camera.id not in self.active_threads:
                    break
                    
                cap = cv2.VideoCapture(url)
                self.captures[camera.id] = cap
                continue
                
            detections = self.detector.detect(frame)
            frame, _ = self.detector.draw_detections(frame, detections)
            
            with self.locks[camera.id]:
                self.frames[camera.id] = frame
                
            # TODO: Add Cloudflare R2 logic here to upload snapshot if detections found
                
            time.sleep(0.05) # ~20 FPS cap to save CPU

    def get_frame(self, camera_id):
        if camera_id in self.frames and camera_id in self.locks:
            with self.locks[camera_id]:
                return self.frames[camera_id].copy() if self.frames[camera_id] is not None else None
        return None

camera_manager = CameraManager()