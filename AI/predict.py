
import joblib
import numpy as np

from pathlib import Path
from PIL import Image
from skimage.feature import hog


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "crop_damage_model.pkl"

IMAGE_SIZE = (128, 128)


def extract_features(image_path):

    image = Image.open(image_path).convert("RGB")
    image = image.resize(IMAGE_SIZE)

    pixels = np.asarray(image)

    features = []

    for channel in range(3):

        hog_features = hog(
            pixels[:, :, channel],
            orientations=9,
            pixels_per_cell=(8, 8),
            cells_per_block=(2, 2),
            block_norm="L2-Hys"
        )

        features.extend(hog_features)

    return np.array(
        features,
        dtype=np.float32
    ).reshape(1, -1)


def predict_crop(image_path):

    if not MODEL_PATH.exists():
        raise FileNotFoundError("Trained AI model not found")

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError("Crop image not found")

    model = joblib.load(MODEL_PATH)

    features = extract_features(image_path)

    prediction = model.predict(features)[0]

    probabilities = model.predict_proba(features)[0]

    confidence = max(probabilities) * 100

    return {
        "prediction": prediction.upper(),
        "confidence": round(float(confidence), 2)
    }


if __name__ == "__main__":

    image_path = Path(
        input("\nEnter the complete crop image path: ")
        .strip()
        .strip('"')
    )

    result = predict_crop(image_path)

    print("\n================================")
    print("PADDY CROP ANALYSIS")
    print("================================")
    print("Image:", image_path.name)
    print("Prediction:", result["prediction"])
    print("Model confidence:", result["confidence"], "%")
    print("================================")
