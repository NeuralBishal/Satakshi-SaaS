import torch
import ultralytics
from ultralytics import YOLO

# Fix PyTorch 2.6 strict loading
_original_load = torch.load
def safe_load(*args, **kwargs):
    kwargs['weights_only'] = False
    return _original_load(*args, **kwargs)
torch.load = safe_load

print("Loading YOLO model...")
model = YOLO('yolov8n.pt')

print("Exporting to TorchScript...")
model.export(format='torchscript')
print("Success! yolov8n.torchscript has been created.")
