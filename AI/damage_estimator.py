
import numpy as np

from PIL import Image
from scipy import ndimage
from pathlib import Path


def estimate_damage(image_path):

    try:

        image_path = Path(image_path)

        if not image_path.exists():
            return {
                "status": "error",
                "message": "Image file not found",
                "damage_percentage": None
            }

        # Step 1: Load image
        image = Image.open(image_path).convert("RGB")
        image = image.resize((512, 512))

        # Step 2: Convert image to HSV
        hsv = np.asarray(image.convert("HSV"))

        hue = hsv[:, :, 0]
        saturation = hsv[:, :, 1]
        brightness = hsv[:, :, 2]

        # Step 3: Detect green leaf regions
        green_leaf = (
            (hue >= 35) &
            (hue <= 105) &
            (saturation >= 35) &
            (brightness >= 35)
        )

        # Step 4: Detect possible yellow and brown leaf regions
        yellow_region = (
            (hue >= 12) &
            (hue < 35) &
            (saturation >= 45) &
            (brightness >= 40)
        )

        brown_region = (
            (hue < 12) &
            (saturation >= 40) &
            (brightness >= 25)
        )

        # Step 5: Create leaf mask
        leaf_mask = (
            green_leaf |
            yellow_region |
            brown_region
        )

        leaf_mask = ndimage.binary_opening(
            leaf_mask,
            structure=np.ones((3, 3))
        )

        leaf_mask = ndimage.binary_closing(
            leaf_mask,
            structure=np.ones((5, 5))
        )

        # Step 6: Detect darker yellow-green spots
        brown_spot_mask = (
            (hue >= 35) &
            (hue <= 60) &
            (saturation >= 50) &
            (brightness <= 80)
        )

        # Step 7: Combine potential damaged regions
        damaged_mask = (
            (
                yellow_region |
                brown_region |
                brown_spot_mask
            ) &
            leaf_mask
        )

        damaged_mask = ndimage.binary_opening(
            damaged_mask,
            structure=np.ones((3, 3))
        )

        # Step 8: Count pixels
        detected_leaf_pixels = int(
            np.count_nonzero(leaf_mask)
        )

        detected_damaged_pixels = int(
            np.count_nonzero(damaged_mask)
        )

        if detected_leaf_pixels == 0:
            return {
                "status": "error",
                "message": "No leaf regions detected",
                "damage_percentage": None
            }

        # Step 9: Calculate visible discoloration
        damage_percentage = (
            detected_damaged_pixels /
            detected_leaf_pixels
        ) * 100

        damage_percentage = min(
            100,
            max(0, damage_percentage)
        )

        return {
            "status": "success",
            "damage_percentage": round(
                float(damage_percentage), 2
            ),
            "detected_leaf_pixels": detected_leaf_pixels,
            "detected_damaged_pixels": detected_damaged_pixels,
            "method": "HSV-based experimental discoloration detection",
            "note": "Not a verified crop-loss or insurance damage percentage"
        }

    except Exception as error:

        print("Damage estimation error:", error)

        return {
            "status": "error",
            "message": "Could not estimate visible crop damage",
            "damage_percentage": None
        }
