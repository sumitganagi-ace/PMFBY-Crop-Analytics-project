
from PIL import Image, ImageStat, ImageFilter
import os


def analyze_image(image_path):

    # Check whether image exists
    if not os.path.exists(image_path):
        return {
            "status": "error",
            "message": "Image file not found"
        }

    try:
        # Open image using Pillow
        image = Image.open(image_path).convert("RGB")

        # Get image dimensions
        width, height = image.size

        # Calculate brightness
        grayscale = image.convert("L")
        brightness = ImageStat.Stat(grayscale).mean[0]

        # Calculate sharpness
        edges = grayscale.filter(ImageFilter.FIND_EDGES)
        sharpness = ImageStat.Stat(edges).mean[0]

        # Check image quality
        quality_issues = []

        if width < 300 or height < 300:
            quality_issues.append("Image resolution is too low")

        if brightness < 40:
            quality_issues.append("Image is too dark")

        elif brightness > 220:
            quality_issues.append("Image is too bright")

        if sharpness < 5:
            quality_issues.append("Image may be blurry")

        # Return analysis
        if quality_issues:
            return {
                "status": "warning",
                "message": "Image quality needs improvement",
                "width": width,
                "height": height,
                "brightness": round(brightness, 2),
                "sharpness": round(sharpness, 2),
                "issues": quality_issues
            }

        return {
            "status": "success",
            "message": "Image quality is acceptable",
            "width": width,
            "height": height,
            "brightness": round(brightness, 2),
            "sharpness": round(sharpness, 2),
            "issues": []
        }

    except Exception:
        return {
            "status": "error",
            "message": "Could not process this image"
        }
