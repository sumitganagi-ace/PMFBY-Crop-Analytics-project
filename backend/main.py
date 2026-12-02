
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from pathlib import Path
import shutil
import uuid

from backend.database import get_connection, create_tables
from backend.image_processing import analyze_image
from backend.weather import get_weather
from backend.report_generator import generate_crop_report

from AI.predict import predict_crop
from AI.damage_estimator import estimate_damage


app = FastAPI(
    title="PMFBY AI Crop Analytics",
    description="AI Based Crop Damage Assessment System",
    version="1.0"
)


# Farmer Registration Model
class Farmer(BaseModel):
    name: str
    mobile: str
    state: str
    district: str
    village: str


# Farm Details Model
class Farm(BaseModel):
    farmer_mobile: str
    farm_name: str
    crop: str
    area: float
    village: str
    latitude: float
    longitude: float


# PDF Report Request Model
class ReportRequest(BaseModel):
    farmer_mobile: str
    farm_id: int
    analyses: list[dict]
    weather: dict = {}


# Frontend Communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Project folders
BASE_DIR = Path(__file__).resolve().parent.parent

UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

FRONTEND_DIR = BASE_DIR / "frontend"

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}


# Create Database Tables
create_tables()


# Farmer Registration API
@app.post("/api/register")
def register_farmer(farmer: Farmer):

    if not farmer.mobile.isdigit() or len(farmer.mobile) != 10:
        raise HTTPException(
            status_code=400,
            detail="Enter a valid 10-digit mobile number"
        )

    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO farmers
            (name, mobile, state, district, village)
            VALUES (?, ?, ?, ?, ?)
        """, (
            farmer.name,
            farmer.mobile,
            farmer.state,
            farmer.district,
            farmer.village
        ))

        connection.commit()

        return {
            "status": "success",
            "message": "Farmer registered successfully!"
        }

    except Exception as error:

        if "UNIQUE constraint failed" in str(error):
            raise HTTPException(
                status_code=409,
                detail="This mobile number is already registered"
            )

        raise HTTPException(
            status_code=500,
            detail="Registration failed"
        )

    finally:
        connection.close()


# Farm Details API
@app.post("/api/farms")
def save_farm(farm: Farm):

    connection = get_connection()

    try:
        farmer = connection.execute(
            "SELECT id FROM farmers WHERE mobile = ?",
            (farm.farmer_mobile,)
        ).fetchone()

        if not farmer:
            raise HTTPException(
                status_code=404,
                detail="Farmer not registered. Register first."
            )

        if farm.crop not in ["Paddy", "Wheat", "Maize"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid crop selection"
            )

        if farm.area <= 0:
            raise HTTPException(
                status_code=400,
                detail="Land area must be greater than zero"
            )

        cursor = connection.execute("""
            INSERT INTO farms
            (farmer_mobile, farm_name, crop, area,
             village, latitude, longitude)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            farm.farmer_mobile,
            farm.farm_name,
            farm.crop,
            farm.area,
            farm.village,
            farm.latitude,
            farm.longitude
        ))

        farm_id = cursor.lastrowid

        connection.commit()

        return {
            "status": "success",
            "message": "Farm details saved successfully!",
            "farm_id": farm_id
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not save farm details"
        )

    finally:
        connection.close()


# Health Check API
@app.get("/api/health")
def health_check():

    return {
        "status": "success",
        "message": "PMFBY Backend Running Successfully"
    }


# Weather Information API
@app.get("/api/weather")
def weather_information(
    latitude: float,
    longitude: float
):

    if not -90 <= latitude <= 90:
        raise HTTPException(
            status_code=400,
            detail="Invalid latitude"
        )

    if not -180 <= longitude <= 180:
        raise HTTPException(
            status_code=400,
            detail="Invalid longitude"
        )

    weather_data = get_weather(latitude, longitude)

    return weather_data


# Crop Image Upload API with AI Analysis
@app.post("/api/upload")
async def upload_crop_image(
    file: UploadFile = File(...),
    farm_id: int = Form(...),
    farmer_mobile: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...)
):

    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, JPEG and PNG images allowed"
        )

    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise HTTPException(
            status_code=400,
            detail="Invalid GPS coordinates"
        )

    connection = get_connection()
    file_path = None

    try:
        # Verify farm belongs to the farmer
        farm = connection.execute("""
            SELECT id FROM farms
            WHERE id = ? AND farmer_mobile = ?
        """, (
            farm_id,
            farmer_mobile
        )).fetchone()

        if not farm:
            raise HTTPException(
                status_code=404,
                detail="Farm not found for this farmer"
            )

        # Generate unique filename
        filename = f"{uuid.uuid4().hex}{extension}"
        file_path = UPLOAD_DIR / filename

        # Save image
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Image Quality Analysis
        image_quality = analyze_image(str(file_path))

        if image_quality["status"] == "error":
            raise HTTPException(
                status_code=400,
                detail=image_quality["message"]
            )

        # AI Crop Prediction
        try:
            crop_prediction = predict_crop(file_path)

        except Exception as error:
            print("AI prediction error:", error)

            raise HTTPException(
                status_code=500,
                detail="AI crop prediction failed"
            )

        # Crop Damage Estimation
        try:
            damage_analysis = estimate_damage(file_path)

        except Exception as error:
            print("Damage estimation error:", error)

            damage_analysis = {
                "status": "error",
                "message": "Damage percentage estimation failed",
                "damage_percentage": None
            }

        # Save image information in database
        connection.execute("""
            INSERT INTO crop_images
            (farm_id, farmer_mobile, filename, latitude, longitude)
            VALUES (?, ?, ?, ?, ?)
        """, (
            farm_id,
            farmer_mobile,
            filename,
            latitude,
            longitude
        ))

        connection.commit()

        return {
            "status": "success",
            "message": "Crop image uploaded and analyzed successfully!",
            "farm_id": farm_id,
            "filename": filename,
            "latitude": latitude,
            "longitude": longitude,
            "image_quality": image_quality,
            "ai_analysis": crop_prediction,
            "damage_analysis": damage_analysis
        }

    except HTTPException:

        if file_path and file_path.exists():
            file_path.unlink()

        raise

    except Exception as error:

        print("Upload error:", error)

        if file_path and file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail="Could not upload and analyze image"
        )

    finally:
        connection.close()
        await file.close()


# Generate PDF Crop Inspection Report
@app.post("/api/generate-report")
def generate_report(request: ReportRequest):

    connection = get_connection()

    try:
        # Get farmer details
        farmer = connection.execute(
            "SELECT * FROM farmers WHERE mobile = ?",
            (request.farmer_mobile,)
        ).fetchone()

        if not farmer:
            raise HTTPException(
                status_code=404,
                detail="Farmer not found"
            )

        # Get farm details
        farm = connection.execute("""
            SELECT * FROM farms
            WHERE id = ? AND farmer_mobile = ?
        """, (
            request.farm_id,
            request.farmer_mobile
        )).fetchone()

        if not farm:
            raise HTTPException(
                status_code=404,
                detail="Farm not found"
            )

        if not request.analyses:
            raise HTTPException(
                status_code=400,
                detail="No crop image analysis results provided"
            )

        # Get images actually stored for this farm and farmer
        stored_images = connection.execute("""
            SELECT filename FROM crop_images
            WHERE farm_id = ? AND farmer_mobile = ?
        """, (
            request.farm_id,
            request.farmer_mobile
        )).fetchall()

        valid_filenames = {
            row["filename"] for row in stored_images
        }

        if not valid_filenames:
            raise HTTPException(
                status_code=400,
                detail="No uploaded crop images found for this farm"
            )

        # Verify image filenames and paths
        verified_analyses = []
        upload_root = UPLOAD_DIR.resolve()

        for analysis in request.analyses:

            if not isinstance(analysis, dict):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid image analysis data"
                )

            filename = Path(
                str(analysis.get("filename", ""))
            ).name

            if not filename or filename not in valid_filenames:
                raise HTTPException(
                    status_code=400,
                    detail="An image does not belong to this farm"
                )

            image_path = (UPLOAD_DIR / filename).resolve()

            if image_path.parent != upload_root or not image_path.is_file():
                raise HTTPException(
                    status_code=400,
                    detail=f"Uploaded image not found: {filename}"
                )

            updated_analysis = dict(analysis)
            updated_analysis["filename"] = filename
            updated_analysis["image_path"] = str(image_path)

            verified_analyses.append(updated_analysis)

        # Generate unique report ID
        report_id = f"PMFBY-{uuid.uuid4().hex[:10].upper()}"

        # Farm map link
        latitude = farm["latitude"]
        longitude = farm["longitude"]

        map_url = (
            f"https://www.openstreetmap.org/"
            f"?mlat={latitude}&mlon={longitude}"
            f"#map=16/{latitude}/{longitude}"
        )

        # Prepare report information
        report_data = {
            "report_id": report_id,
            "farmer": dict(farmer),
            "farm": dict(farm),
            "weather": request.weather,
            "analyses": verified_analyses,
            "map_url": map_url
        }

        # Generate unique PDF filename
        report_filename = f"{report_id}.pdf"
        report_path = REPORT_DIR / report_filename

        # Generate PDF
        generate_crop_report(
            report_data,
            report_path
        )

        # Return PDF for download
        return FileResponse(
            path=str(report_path),
            media_type="application/pdf",
            filename=report_filename
        )

    except HTTPException:
        raise

    except Exception as error:

        print("PDF report generation error:", error)

        raise HTTPException(
            status_code=500,
            detail="Could not generate PDF report"
        )

    finally:
        connection.close()


# Serve Frontend
app.mount(
    "/",
    StaticFiles(directory=str(FRONTEND_DIR), html=True),
    name="frontend"
)
