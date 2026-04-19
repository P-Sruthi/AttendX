"""
utils/face_utils.py  –  Face Recognition using DeepFace
=========================================================
DeepFace wraps multiple SOTA models (Facenet, VGG-Face, ArcFace).
We use Facenet512 — 512-dim embeddings, ~99.6% accuracy on LFW benchmark.

No cmake, no dlib, no compilation needed.
Install:  pip install deepface tf-keras

Pipeline:
  1. decode_image()       – base64 → saves temp file
  2. process_face_image() – DeepFace extracts 512-dim embedding
  3. match_face()         – cosine similarity vs stored embedding
"""

import numpy as np
import base64
import json
import os
import tempfile

# ── Try importing DeepFace ─────────────────────────────────────────────────
try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except ImportError:
    DEEPFACE_AVAILABLE = False
    print("[FaceUtils] WARNING: DeepFace not installed.")
    print("[FaceUtils] Run:  pip install deepface tf-keras")

# ── Config ─────────────────────────────────────────────────────────────────
MODEL_NAME         = "Facenet512"   # Options: Facenet512, ArcFace, VGG-Face
DETECTOR_BACKEND   = "opencv"       # Fast, works offline, uses Haar cascade
SIMILARITY_THRESHOLD = 0.70         # Cosine similarity — tune if needed
                                    # 0.70 = balanced, 0.80 = stricter


# ── Image helpers ──────────────────────────────────────────────────────────

def decode_image(b64_string: str) -> np.ndarray | None:
    """Convert base64 webcam image to BGR numpy array via OpenCV."""
    try:
        if ',' in b64_string:
            b64_string = b64_string.split(',', 1)[1]
        img_bytes = base64.b64decode(b64_string)
        arr = np.frombuffer(img_bytes, dtype=np.uint8)
        import cv2
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return img
    except Exception as e:
        print(f"[FaceUtils] decode_image error: {e}")
        return None


def _save_temp_image(b64_string: str) -> str | None:
    """
    DeepFace works best with file paths rather than numpy arrays.
    Saves base64 image to a temp file and returns the path.
    """
    img = decode_image(b64_string)
    if img is None:
        return None
    import cv2
    tmp = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
    cv2.imwrite(tmp.name, img)
    return tmp.name


# ── High-level API ─────────────────────────────────────────────────────────

def process_face_image(b64_image: str) -> dict:
    """
    Decode image → detect face → extract 512-dim Facenet embedding.

    Returns:
        { "success": bool, "embedding": list[float]|None, "error": str|None }
    """
    if not DEEPFACE_AVAILABLE:
        return {"success": False, "embedding": None,
                "error": "DeepFace not installed. Run: pip install deepface tf-keras"}

    img_path = _save_temp_image(b64_image)
    if not img_path:
        return {"success": False, "embedding": None, "error": "Could not decode image"}

    try:
        result = DeepFace.represent(
            img_path      = img_path,
            model_name    = MODEL_NAME,
            detector_backend = DETECTOR_BACKEND,
            enforce_detection = True   # raise error if no face found
        )
        # result is a list of dicts; take the first (largest) face
        embedding = result[0]["embedding"]
        return {"success": True, "embedding": embedding, "error": None}

    except ValueError as e:
        # DeepFace raises ValueError when no face is detected
        return {"success": False, "embedding": None,
                "error": "No face detected – ensure good lighting and face the camera directly"}
    except Exception as e:
        print(f"[FaceUtils] DeepFace error: {e}")
        return {"success": False, "embedding": None, "error": str(e)}
    finally:
        # Always clean up temp file
        try:
            os.unlink(img_path)
        except Exception:
            pass


def match_face(b64_image: str, stored_embedding_json: str) -> dict:
    """
    Compare live webcam image against a stored embedding.

    Returns:
        {
          "matched":    bool,
          "similarity": float,   # 0.0–1.0 (1.0 = identical)
          "error":      str|None
        }
    """
    if not DEEPFACE_AVAILABLE:
        return {"matched": False, "similarity": 0.0,
                "error": "DeepFace not installed"}

    # Extract live embedding
    result = process_face_image(b64_image)
    if not result["success"]:
        return {"matched": False, "similarity": 0.0, "error": result["error"]}

    # Load stored embedding
    try:
        stored_emb = np.array(json.loads(stored_embedding_json), dtype=float)
    except Exception:
        return {"matched": False, "similarity": 0.0,
                "error": "Stored embedding corrupted – please re-enroll face"}

    live_emb = np.array(result["embedding"], dtype=float)

    # Cosine similarity
    sim = cosine_similarity(live_emb.tolist(), stored_emb.tolist())
    matched = sim >= SIMILARITY_THRESHOLD

    print(f"[FaceUtils] Similarity: {sim:.4f}  "
          f"Threshold: {SIMILARITY_THRESHOLD}  Matched: {matched}")

    return {
        "matched":    matched,
        "similarity": round(sim, 4),
        "error":      None
    }


# ── Serialisation helpers ──────────────────────────────────────────────────

def embedding_to_json(embedding: list) -> str:
    return json.dumps(embedding)

def json_to_embedding(json_str: str) -> list:
    return json.loads(json_str)


# ── Math ───────────────────────────────────────────────────────────────────

def cosine_similarity(v1: list, v2: list) -> float:
    """Cosine similarity between two embedding vectors (0.0 – 1.0)."""
    a = np.array(v1, dtype=float)
    b = np.array(v2, dtype=float)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denom) if denom > 0 else 0.0
