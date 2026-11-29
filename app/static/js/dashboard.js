document.addEventListener('DOMContentLoaded', () => {
    // Modal logic (Click outside to close)
    window.onclick = function(event) {
        const modal = document.getElementById('addCameraModal');
        if (event.target == modal) {
            modal.style.display = "none";
        }
    }
});

// Global function to add a camera
async function addCamera() {
    const name = document.getElementById('camName').value;
    const ip = document.getElementById('camIp').value;
    const port = document.getElementById('camPort').value;
    const submitBtn = document.querySelector('.modal-actions .btn-primary');

    if (!name || !ip || !port) {
        alert("Please fill out all fields.");
        return;
    }

    // UI Loading state
    const originalText = submitBtn.innerText;
    submitBtn.innerText = 'Connecting...';
    submitBtn.disabled = true;

    try {
        const res = await fetch('/api/cameras', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, ip, port })
        });
        
        if (res.ok) {
            submitBtn.innerText = 'Connected!';
            submitBtn.style.backgroundColor = 'var(--success)';
            setTimeout(() => location.reload(), 800);
        } else {
            const data = await res.json();
            alert(data.error || "Failed to add camera.");
            submitBtn.innerText = originalText;
            submitBtn.disabled = false;
        }
    } catch (err) {
        alert("Network error. Please try again.");
        submitBtn.innerText = originalText;
        submitBtn.disabled = false;
    }
}

// Global function to delete a camera
async function deleteCamera(id) {
    if (!confirm("Remove this camera?")) return;
    
    const card = document.getElementById(`card-${id}`);
    
    try {
        const res = await fetch(`/api/cameras/${id}`, { method: 'DELETE' });
        if (res.ok) {
            // Smooth fade-out animation before removing
            card.style.opacity = '0';
            card.style.transform = 'scale(0.9)';
            setTimeout(() => card.remove(), 300);
        } else {
            alert("Failed to delete camera.");
        }
    } catch (err) {
        alert("Network error.");
    }
}