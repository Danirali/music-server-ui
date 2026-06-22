import os
import urllib.parse
import requests
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

app = Flask(__name__)

# Apply strict CORS preflight handling to bypass browser security policies
CORS(app, resources={r"/api/*": {
    "origins": "*",
    "methods": ["GET", "POST", "OPTIONS"],
    "allow_headers": ["Content-Type", "Authorization"]
}})

# Load the HTTP password for the host machine's VLC Web Interface
try:
    with open('/host/password.txt', 'r') as options_file:
        password = options_file.read().strip()
except FileNotFoundError:
    password = ""
    print("Warning: /host/password.txt not found. VLC authentication may fail.")

# CRITICAL UPDATE: Changed from '127.0.0.1' to 'host.docker.internal'
# This allows the container to talk directly to your host's network ports.
VLC_HOST = "host.docker.internal"
VLC_PORT = "8080"
VLC_PASSWORD = password
VLC_AUTH = ("", VLC_PASSWORD)
VLC_BASE_URL = f"http://{VLC_HOST}:{VLC_PORT}/requests/status.json"

@app.route('/', methods=['GET'])
def dashboard():
    return render_template('index.html')

@app.route('/api/status', methods=['GET'])
def get_status():
    """Polls the host's VLC HTTP server to verify connection, active states, and volume."""
    try:
        response = requests.get(VLC_BASE_URL, auth=VLC_AUTH, timeout=2)
        if response.status_code == 200:
            vlc_data = response.json()
            return jsonify({
                "vlc_connected": True,
                "vlc_state": vlc_data.get("state", "stopped").capitalize(),
                "vlc_volume": int(vlc_data.get("volume", 256) * 100 / 256) # Scale VLC 0-512 into 0-100%
            })
    except Exception:
        pass
    
    return jsonify({"vlc_connected": False, "vlc_state": "Offline", "vlc_volume": 0})

@app.route('/api/files', methods=['GET'])
def get_files():
    """Scans the /host directory mount for actual media assets."""
    container_mount = '/host'
    valid_extensions = ('.mp3', '.m4a', '.wav', '.flac', '.ogg')
    
    if not os.path.exists(container_mount):
        return jsonify([])
        
    try:
        files = [
            f for f in os.listdir(container_mount) 
            if os.path.isfile(os.path.join(container_mount, f)) and f.lower().endswith(valid_extensions)
        ]
        return jsonify(sorted(files))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/play-track', methods=['POST'])
def play_track():
    data = request.get_json() or {}
    filename = data.get('filename')
    
    if not filename:
        return jsonify({"error": "No filename provided"}), 400
    
    # 1. Container validation via mapped volume path
    container_path = f"/host/{filename}"
    if not os.path.exists(container_path):
        return jsonify({"error": "File not found in storage volume"}), 404
        
    # 2. Map file path context to host target directory structure 
    host_path = f"/music/{filename}"
    
    try:
        # Replaced JavaScript encodeURIComponent with Python's urllib parser
        encoded_path = urllib.parse.quote(host_path)
        url = f"{VLC_BASE_URL}?command=in_play&input={encoded_path}"
        
        requests.get(url, auth=VLC_AUTH, timeout=3)
        return jsonify({"status": "playing_on_host", "file": filename})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/pause-track', methods=['POST'])
def pause_track():
    """Toggles play/pause state in the host VLC instance."""
    try:
        url = f"{VLC_BASE_URL}?command=pl_pause"
        requests.get(url, auth=VLC_AUTH, timeout=3)
        return jsonify({"status": "command_sent"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Bind to 0.0.0.0 to ensure the container exposes port 80 to your docker port mapping
    app.run(host='0.0.0.0', port=80, debug=True)
