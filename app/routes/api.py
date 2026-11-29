from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Camera, CameraHistory
from app.services.camera_manager import camera_manager
import time

api_bp = Blueprint('api', __name__)

@api_bp.route('/cameras', methods=['POST'])
@login_required
def add_camera():
    data = request.json
    new_cam = Camera(
        id=f"cam_{int(time.time())}",
        name=data['name'],
        ip=data['ip'],
        port=int(data['port']),
        user_id=current_user.id
    )
    db.session.add(new_cam)
    
    # Log history
    history = CameraHistory(
        camera_name=data['name'], 
        ip=data['ip'], 
        action='Added', 
        user_id=current_user.id
    )
    db.session.add(history)
    db.session.commit()
    
    camera_manager.start_camera(new_cam)
    return jsonify({'status': 'success', 'id': new_cam.id})

@api_bp.route('/cameras/<camera_id>', methods=['DELETE'])
@login_required
def delete_camera(camera_id):
    cam = Camera.query.filter_by(id=camera_id, user_id=current_user.id).first()
    if cam:
        camera_manager.stop_camera(cam.id)
        
        history = CameraHistory(
            camera_name=cam.name, 
            ip=cam.ip, 
            action='Removed', 
            user_id=current_user.id
        )
        db.session.add(history)
        
        db.session.delete(cam)
        db.session.commit()
        return jsonify({'status': 'deleted'})
    return jsonify({'error': 'Unauthorized or not found'}), 404