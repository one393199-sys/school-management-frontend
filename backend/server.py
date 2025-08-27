from fastapi import FastAPI, APIRouter, HTTPException, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
import math


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class School(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    address: str
    latitude: float
    longitude: float
    created_at: datetime = Field(default_factory=lambda: datetime.now())

class SchoolCreate(BaseModel):
    name: str
    address: str
    latitude: float
    longitude: float

class SchoolWithDistance(BaseModel):
    id: str
    name: str
    address: str
    latitude: float
    longitude: float
    distance: float  # in kilometers
    created_at: datetime

# Utility function to calculate distance using Haversine formula
def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    Returns distance in kilometers
    """
    # Convert decimal degrees to radians
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    
    # Haversine formula
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    r = 6371  # Radius of earth in kilometers
    
    return c * r

# School Management APIs
@api_router.post("/addSchool", response_model=School)
async def add_school(school_data: SchoolCreate):
    """
    Add a new school to the database
    """
    try:
        # Validate input data
        if not school_data.name or not school_data.address:
            raise HTTPException(status_code=400, detail="Name and address are required")
        
        if not (-90 <= school_data.latitude <= 90):
            raise HTTPException(status_code=400, detail="Latitude must be between -90 and 90")
        
        if not (-180 <= school_data.longitude <= 180):
            raise HTTPException(status_code=400, detail="Longitude must be between -180 and 180")
        
        # Create school object
        school = School(**school_data.dict())
        
        # Insert into database
        school_dict = school.dict()
        # Convert datetime to ISO string for MongoDB storage
        if isinstance(school_dict.get('created_at'), datetime):
            school_dict['created_at'] = school_dict['created_at'].isoformat()
        
        result = await db.schools.insert_one(school_dict)
        
        if result.inserted_id:
            return school
        else:
            raise HTTPException(status_code=500, detail="Failed to add school")
            
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@api_router.get("/listSchools", response_model=List[SchoolWithDistance])
async def list_schools(lat: float = Query(..., description="User's latitude"), 
                      lng: float = Query(..., description="User's longitude")):
    """
    Get all schools sorted by proximity to user's location
    """
    try:
        # Validate coordinates
        if not (-90 <= lat <= 90):
            raise HTTPException(status_code=400, detail="Latitude must be between -90 and 90")
        
        if not (-180 <= lng <= 180):
            raise HTTPException(status_code=400, detail="Longitude must be between -180 and 180")
        
        # Fetch all schools from database
        schools = await db.schools.find().to_list(1000)
        
        if not schools:
            return []
        
        # Calculate distance for each school and create response objects
        schools_with_distance = []
        for school in schools:
            # Parse created_at if it's a string
            created_at = school.get('created_at')
            if isinstance(created_at, str):
                try:
                    created_at = datetime.fromisoformat(created_at)
                except:
                    created_at = datetime.now()
            elif not isinstance(created_at, datetime):
                created_at = datetime.now()
            
            distance = calculate_distance(lat, lng, school['latitude'], school['longitude'])
            
            school_with_distance = SchoolWithDistance(
                id=school['id'],
                name=school['name'],
                address=school['address'],
                latitude=school['latitude'],
                longitude=school['longitude'],
                distance=round(distance, 2),
                created_at=created_at
            )
            schools_with_distance.append(school_with_distance)
        
        # Sort by distance (closest first)
        schools_with_distance.sort(key=lambda x: x.distance)
        
        return schools_with_distance
        
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Health check endpoint
@api_router.get("/")
async def root():
    return {"message": "School Management API is running", "version": "1.0"}

# Get school by ID
@api_router.get("/schools/{school_id}", response_model=School)
async def get_school(school_id: str):
    """
    Get a specific school by ID
    """
    try:
        school = await db.schools.find_one({"id": school_id})
        if not school:
            raise HTTPException(status_code=404, detail="School not found")
        
        # Parse created_at if it's a string
        if isinstance(school.get('created_at'), str):
            try:
                school['created_at'] = datetime.fromisoformat(school['created_at'])
            except:
                school['created_at'] = datetime.now()
        
        return School(**school)
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()