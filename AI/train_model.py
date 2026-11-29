
import numpy as np
import joblib

from pathlib import Path
from PIL import Image
from skimage.feature import hog

from sklearn.svm import SVC
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"
MODEL_PATH = BASE_DIR / "crop_damage_model.pkl"

IMAGE_SIZE = (128, 128)

CLASSES = ["healthy", "damaged"]


def extract_features(image_path):

    image = Image.open(image_path).convert("RGB")
    image = image.resize(IMAGE_SIZE)

    pixels = np.asarray(image)

    features = []

    # Extract HOG features from each colour channel
    for channel in range(3):

        hog_features = hog(
            pixels[:, :, channel],
            orientations=9,
            pixels_per_cell=(8, 8),
            cells_per_block=(2, 2),
            block_norm="L2-Hys"
        )

        features.extend(hog_features)

    return np.array(features, dtype=np.float32)


def load_dataset(folder):

    features = []
    labels = []

    for class_name in CLASSES:

        class_folder = folder / class_name

        if not class_folder.exists():
            raise FileNotFoundError(
                f"Folder not found: {class_folder}"
            )

        images = [
            image for image in class_folder.iterdir()
            if image.is_file()
            and image.suffix.lower() in
            [".jpg", ".jpeg", ".png"]
        ]

        for image_path in images:

            try:
                feature = extract_features(image_path)

                features.append(feature)
                labels.append(class_name)

            except Exception as error:
                print("Skipping:", image_path.name, error)

    return np.array(features), np.array(labels)


def main():

    print("\nLoading training images...")

    X_train, y_train = load_dataset(
        DATASET_DIR / "train"
    )

    print("Loading validation images...")

    X_val, y_val = load_dataset(
        DATASET_DIR / "validation"
    )

    print("\nTraining images:", len(X_train))
    print("Validation images:", len(X_val))

    if len(X_train) == 0 or len(X_val) == 0:
        print("ERROR: Dataset is empty.")
        return

    model = make_pipeline(
        StandardScaler(),
        SVC(
            kernel="rbf",
            C=10,
            gamma="scale",
            probability=True,
            random_state=42
        )
    )

    print("\nTraining HOG + SVM model...")

    model.fit(X_train, y_train)

    predictions = model.predict(X_val)

    accuracy = accuracy_score(y_val, predictions)

    print("\n================================")
    print("MODEL EVALUATION")
    print("================================")

    print(
        "Validation Accuracy:",
        round(accuracy * 100, 2),
        "%"
    )

    print("\nClassification Report:")

    print(classification_report(
        y_val,
        predictions,
        labels=CLASSES,
        zero_division=0
    ))

    print("Confusion Matrix:")

    print(confusion_matrix(
        y_val,
        predictions,
        labels=CLASSES
    ))

    joblib.dump(model, MODEL_PATH)

    print("\nNew HOG + SVM model saved successfully!")
    print("Location:", MODEL_PATH)


if __name__ == "__main__":
    main()
