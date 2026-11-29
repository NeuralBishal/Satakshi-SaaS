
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
    from app.services.storage import upload_detection_image
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("⚠️ YOLO model or R2 storage not available. AI detection will be disabled.")

class CameraManager:
    def __init__(self):
        self.active_threads = {}
        self.frames = {}
        self.locks = {}
        self.captures = {}
        self.detector = None
        self.running = True

    def start_all(self, cameras):
        """Starts capture threads for all cameras belonging to a user."""
        for cam in cameras:
            self.start_camera(cam)

    def start_camera(self, camera):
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
            del self.active_threads[camera_id]
            if camera_id in self.captures:
                self.captures[camera_id].release()
                del self.captures[camera_id]
            if camera_id in self.frames:
                del self.frames[camera_id]
            if camera_id in self.locks:
                del self.locks[camera_id]

    def _capture_loop(self, camera):
        url = f"{camera.protocol}://{camera.ip}:{camera.port}/video"
        cap = cv2.VideoCapture(url)
        self.captures[camera.id] = cap
        
        last_upload_time = time.time()
        
        while self.running and camera.id in self.active_threads:
            ret, frame = cap.read()
            if not ret:
                cap.release()
                time.sleep(2)
                if camera.id not in self.active_threads:
                    break
                cap = cv2.VideoCapture(url)
                self.captures[camera.id] = cap
                continue
                
            detections = self.detector.detect(frame)
            frame, _ = self.detector.draw_detections(frame, detections)
            
            with self.locks[camera.id]:
                self.frames[camera.id] = frame
                
            # --- R2 UPLOAD & DATABASE LOGIC ---
            if len(detections) > 0 and (time.time() - last_upload_time) > 5:
                try:
                    _, buffer = cv2.imencode('.jpg', frame)
                    image_bytes = buffer.tobytes()
                    
                    image_url = upload_detection_image(image_bytes)
                    print(f"🚨 SUCCESS! Uploaded to: {image_url}")
                    
                    # SAVE TO DATABASE (WITH APP CONTEXT)
                    from app import create_app, db
                    from app.models import CameraHistory
                    
                    # Create a temporary app context just for this database save
                    app = create_app()
                    with app.app_context():
                        new_log = CameraHistory(
                            camera_name=camera.name,
                            ip=camera.ip,
                            action=f"Detected: {', '.join(set(d['class'] for d in detections))}",
                            image_url=image_url,
                            user_id=camera.user_id
                        )
                        db.session.add(new_log)
                        db.session.commit()
                    
                    last_upload_time = time.time()
                    
                except Exception as e:
                    print(f"❌ Failed to save to database: {e}")
                
            time.sleep(0.05) # <--- CRITICAL: Keeps CPU usage low!

    def get_frame(self, camera_id):
        if camera_id in self.frames and camera_id in self.locks:
            with self.locks[camera_id]:
                return self.frames[camera_id].copy() if self.frames[camera_id] is not None else None
        return None

camera_manager = CameraManager()