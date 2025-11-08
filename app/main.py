from contextlib import asynccontextmanager
from typing import List

from fastapi import APIRouter, Depends, FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.dependencies import *
from app.services.file_services import *

my_resources = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Application starting up...")
    my_resources["database_connection"] = "connected_to_database"
    print("Database connection established.")
    yield
    print("Application shutting down...")
    if "database_connection" in my_resources:
        print("Closing database connection.")
        del my_resources["database_connection"]


app = FastAPI(lifespan=lifespan)
router = APIRouter()

origins = [
    "*",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@router.post("/upload/single/file")
async def upload_file(
    file: UploadFile = File(...),
    storage=Depends(storage),
    db=Depends(database),
    user=Depends(verify_token),
):
    return await File_Services.upload_report(
        file=file, storage=storage, db=db, user_id=user["id"]
    )


app.include_router(router)
