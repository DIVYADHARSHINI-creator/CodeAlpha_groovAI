from pathlib import Path
import numpy as np

def _music21():
    try:
        import music21
        return music21
    except ImportError:
        raise ImportError("music21 is not installed. Run: pip install -r requirements.txt")

def list_midi_files(folder):
    folder = Path(folder)
    return sorted(list(folder.glob("*.mid")) + list(folder.glob("*.midi")))

def preprocess_dataset(folder):
    m21 = _music21()
    notes = []
    for path in list_midi_files(folder):
        score = m21.converter.parse(str(path))
        parts = score.parts.stream() if hasattr(score, "parts") else [score]
        for part in parts:
            for element in part.recurse().notes:
                if element.isChord:
                    notes.append(".".join(str(n) for n in element.normalOrder))
                else:
                    notes.append(str(element.pitch))
    return notes

def train_lstm(notes, model_path):
    try:
        from tensorflow.keras.models import Sequential
        from tensorflow.keras.layers import LSTM, Dense, Dropout
        from tensorflow.keras.utils import to_categorical
    except ImportError:
        raise ImportError("TensorFlow is not installed. Install dependencies from requirements.txt.")
    from sklearn.preprocessing import LabelEncoder
    seq_len = min(32, max(4, len(notes) // 3))
    encoder = LabelEncoder()
    encoded = encoder.fit_transform(notes)
    X, y = [], []
    for i in range(len(encoded) - seq_len):
        X.append(encoded[i:i + seq_len])
        y.append(encoded[i + seq_len])
    X = np.asarray(X, dtype=np.float32) / max(1, len(encoder.classes_) - 1)
    X = X.reshape((X.shape[0], X.shape[1], 1))
    y = to_categorical(y, num_classes=len(encoder.classes_))
    model = Sequential([LSTM(128, input_shape=(seq_len, 1), return_sequences=True),
                        Dropout(0.2), LSTM(128), Dropout(0.2),
                        Dense(len(encoder.classes_), activation="softmax")])
    model.compile(loss="categorical_crossentropy", optimizer="adam")
    model.fit(X, y, epochs=20, batch_size=32, verbose=0)
    model.save(model_path)
    np.savez(Path(model_path).with_suffix(".encoder.npz"), classes=encoder.classes_, seq_len=seq_len)
    return {"epochs": 20, "training_sequences": int(len(X)), "unique_events": int(len(encoder.classes_))}

def generate_midi(model_path, dataset_folder, output_path, steps=64, tempo=110, genre="Ambient"):
    m21 = _music21()
    if not Path(model_path).exists():
        raise ValueError("Train the AI model first. Upload MIDI files and select Train model.")
    try:
        from tensorflow.keras.models import load_model
        from sklearn.preprocessing import LabelEncoder
    except ImportError:
        raise ImportError("Install TensorFlow and scikit-learn from requirements.txt.")
    encfile = Path(model_path).with_suffix(".encoder.npz")
    if not encfile.exists():
        raise ValueError("Model vocabulary file is missing. Please train the model again.")
    data = np.load(encfile, allow_pickle=True)
    classes = data["classes"]
    seq_len = int(data["seq_len"])
    model = load_model(model_path)
    # Start from a random training phrase, then autoregressively predict events.
    source = preprocess_dataset(dataset_folder)
    if len(source) < seq_len:
        raise ValueError("Dataset is too small to seed generation.")
    mapping = {str(v): i for i, v in enumerate(classes)}
    seed_events = [mapping.get(x, 0) for x in source[-seq_len:]]
    seed = np.asarray(seed_events, dtype=np.float32) / max(1, len(classes) - 1)
    generated = []
    for _ in range(steps):
        pred = model.predict(seed.reshape(1, seq_len, 1), verbose=0)[0]
        # Temperature sampling gives variation while retaining learned probabilities.
        temperature = 0.9 if genre.lower() in ("jazz", "experimental") else 0.7
        logits = np.log(np.maximum(pred, 1e-8)) / temperature
        probs = np.exp(logits - np.max(logits)); probs /= probs.sum()
        idx = int(np.random.choice(len(probs), p=probs))
        generated.append(str(classes[idx]))
        seed = np.append(seed[1:], idx / max(1, len(classes) - 1))
    stream = m21.stream.Stream()
    stream.append(m21.tempo.MetronomeMark(number=tempo))
    offset = 0.0
    for event in generated:
        try:
            if "." in event and all(p.isdigit() for p in event.split(".")):
                obj = m21.chord.Chord([m21.pitch.Pitch(p) for p in event.split(".")])
            else:
                obj = m21.note.Note(event)
            obj.quarterLength = 0.5
            stream.insert(offset, obj)
            offset += 0.5
        except Exception:
            continue
    stream.write("midi", fp=str(output_path))
