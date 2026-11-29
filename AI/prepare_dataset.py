
import random
import shutil
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent
SOURCE_DIR = BASE_DIR / "source_images"
DATASET_DIR = BASE_DIR / "dataset"

random.seed(42)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}

HEALTHY_FOLDER = "Healthy Rice Leaf"

DAMAGED_FOLDERS = [
    "Bacterial Leaf Blight",
    "Brown Spot",
    "Leaf Blast",
    "Leaf Scald",
    "Narrow Brown Leaf Spot",
    "Rice Hispa",
    "Sheath Blight"
]


# Find images, including nested folders
def get_images(folder_name):

    folder_path = SOURCE_DIR / folder_name

    if not folder_path.exists():
        raise FileNotFoundError(
            f"Folder not found: {folder_path}"
        )

    images = [
        image for image in folder_path.rglob("*")
        if image.is_file()
        and image.suffix.lower() in IMAGE_EXTENSIONS
    ]

    print(f"{folder_name}: {len(images)} images found")

    return images


# Copy images into training and validation folders
def copy_images(images, class_name):

    random.shuffle(images)

    train_count = int(len(images) * 0.8)

    train_images = images[:train_count]
    validation_images = images[train_count:]

    for index, image in enumerate(train_images):

        destination = DATASET_DIR / "train" / class_name
        destination.mkdir(parents=True, exist_ok=True)

        new_name = (
            f"{class_name}_train_{index}"
            f"{image.suffix.lower()}"
        )

        shutil.copy2(image, destination / new_name)

    for index, image in enumerate(validation_images):

        destination = DATASET_DIR / "validation" / class_name
        destination.mkdir(parents=True, exist_ok=True)

        new_name = (
            f"{class_name}_val_{index}"
            f"{image.suffix.lower()}"
        )

        shutil.copy2(image, destination / new_name)

    return len(train_images), len(validation_images)


# Main dataset preparation
def main():

    print("\nSearching for Paddy images...\n")

    # Get healthy images
    healthy_images = get_images(HEALTHY_FOLDER)

    # Get damaged images
    damaged_images = []

    for folder in DAMAGED_FOLDERS:
        damaged_images.extend(get_images(folder))

    print("\nTotal healthy images:", len(healthy_images))
    print("Total damaged images:", len(damaged_images))

    if len(healthy_images) == 0 or len(damaged_images) == 0:
        print("\nERROR: Dataset folders are empty.")
        return

    # Select equal numbers from both classes
    sample_count = min(
        len(healthy_images),
        len(damaged_images)
    )

    healthy_images = random.sample(
        healthy_images, sample_count
    )

    damaged_images = random.sample(
        damaged_images, sample_count
    )

    print("\nSelected images per category:", sample_count)

    # Clear previous generated files
    for split in ["train", "validation"]:

        for category in ["healthy", "damaged"]:

            folder = DATASET_DIR / split / category

            folder.mkdir(parents=True, exist_ok=True)

            for old_file in folder.iterdir():

                if old_file.is_file():
                    old_file.unlink()

    # Copy images
    print("\nCopying images...\n")

    healthy_train, healthy_val = copy_images(
        healthy_images, "healthy"
    )

    damaged_train, damaged_val = copy_images(
        damaged_images, "damaged"
    )

    # Display final results
    print("\n================================")
    print("DATASET PREPARATION COMPLETED")
    print("================================")

    print("Healthy training:", healthy_train)
    print("Healthy validation:", healthy_val)

    print("Damaged training:", damaged_train)
    print("Damaged validation:", damaged_val)

    print("--------------------------------")
    print("Total images:", sample_count * 2)
    print("================================")


if __name__ == "__main__":
    main()
