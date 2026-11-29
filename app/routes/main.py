from flask import Blueprint, render_template, Response
from flask_login import login_required, current_user
from app.models import Camera, CameraHistory
from app.services.camera_manager import camera_manager
import cv2
import time

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
@login_required
def dashboard():
    user_cameras = Camera.query.filter_by(user_id=current_user.id).all()
    camera_manager.start_all(user_cameras)
    return render_template('main/dashboard.html', cameras=user_cameras)

@main_bp.route('/history')
@login_required
def history():
    logs = CameraHistory.query.filter_by(user_id=current_user.id).order_by(CameraHistory.timestamp.desc()).all()
    return render_template('main/history.html', history=logs)

@main_bp.route('/video_feed/<camera_id>')
@login_required
def video_feed(camera_id):
    cam = Camera.query.filter_by(id=camera_id, user_id=current_user.id).first()
    if not cam:
        return "Unauthorized", 403

    # If OpenCV is missing (Render Free Tier), return a placeholder
    try:
        import cv2
    except ImportError:
        return "Video feed disabled on this deployment tier.", 503

    def generate():
        while True:
            frame = camera_manager.get_frame(camera_id)
            if frame is not None:
                ret, jpeg = cv2.imencode('.jpg', frame)
                if ret:
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')
            time.sleep(0.05)
            
    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')