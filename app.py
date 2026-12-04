from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from pathlib import Path
import os
from music_engine import list_midi_files, preprocess_dataset, train_lstm, generate_midi

ROOT = Path(__file__).resolve().parent
UPLOADS = ROOT / "uploads"
OUTPUTS = ROOT / "generated"
UPLOADS.mkdir(exist_ok=True)
OUTPUTS.mkdir(exist_ok=True)
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/status")
def status():
    return jsonify({"dataset_count": len(list_midi_files(UPLOADS)),
                    "generated_count": len(list(OUTPUTS.glob("*.mid"))),
                    "model_ready": (ROOT / "model.keras").exists()})

@app.post("/api/upload")
def upload():
    files = request.files.getlist("files")
    saved = 0
    for f in files:
        if f and f.filename.lower().endswith((".mid", ".midi")):
            name = secure_filename(f.filename)
            f.save(UPLOADS / name)
            saved += 1
    return jsonify({"message": f"Uploaded {saved} MIDI file(s).", "dataset_count": len(list_midi_files(UPLOADS))})

@app.post("/api/train")
def train():
    midi_files = list_midi_files(UPLOADS)
    if not midi_files:
        return jsonify({"error": "Upload at least one MIDI file before training."}), 400
    try:
        sequences = preprocess_dataset(UPLOADS)
        if len(sequences) < 2:
            return jsonify({"error": "Not enough note events found. Try a larger MIDI dataset."}), 400
        result = train_lstm(sequences, ROOT / "model.keras")
        return jsonify({"message": "Model training completed.", **result})
    except ImportError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Training failed: {e}"}), 500

@app.post("/api/generate")
def generate():
    payload = request.get_json(silent=True) or {}
    try:
        name = secure_filename(payload.get("name", "green-dream")) or "green-dream"
        steps = max(16, min(int(payload.get("steps", 64)), 256))
        tempo = max(50, min(int(payload.get("tempo", 110)), 200))
        genre = payload.get("genre", "Ambient")
        out = OUTPUTS / f"{name}.mid"
        generate_midi(ROOT / "model.keras", UPLOADS, out, steps=steps, tempo=tempo, genre=genre)
        return jsonify({"message": "Your track is ready.", "file": out.name})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.get("/generated/<path:filename>")
def download(filename):
    return send_from_directory(OUTPUTS, filename, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
