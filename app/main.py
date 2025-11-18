from contextlib import asynccontextmanager
from typing import List

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    UploadFile,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.dependencies import *
from app.schema import *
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


# private path
@router.post("/upload/single/file")
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    storage=Depends(storage),
    db=Depends(database),
    user=Depends(verify_token),
):
    await File_Services.upload_report(
        file=file,
        storage=storage,
        db=db,
        user_id=user["id"],
        background_tasks=background_tasks,
    )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "data": "Document uploaded successfully.",
        },
    )


# private path
@router.get("/get/user")
def get_user_info(user=Depends(verify_token)):
    return user


# private path
@router.post("/get/user/doc")
async def get_user_doc(
    data: User_Doc_Hash, db=Depends(database), user=Depends(verify_token)
):
    return await File_Services.get_user_doc(
        db=db,
        file_hash=data.file_hash,
        user_id=user["id"],
    )


# private path
@router.post("/get/user/doc/path")
async def get_user_single_doc_public_path(
    data: User_Doc_Hash,
    storage=Depends(storage),
    db=Depends(database),
    user=Depends(verify_token),
):
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content=await File_Services.get_user_single_doc_public_path(
            file_hash=data.file_hash,
            storage=storage,
            db=db,
        ),
    )


# private path
@router.get("/get/user/docs")
async def get_user_docs(
    db=Depends(database),
    user=Depends(verify_token),
):
    return await File_Services.get_user_docs(
        db=db,
        user_id=user["id"],
    )


# private path
@router.post("/delete/user/doc")
async def delete_user_docs(
    data: User_Doc_Hash,
    storage=Depends(storage),
    db=Depends(database),
    user=Depends(verify_token),
):
    await File_Services.remove_user_docs(
        db=db,
        file_hash=data.file_hash,
        user_id=user["id"],
        storage=storage,
    )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content="Report deleted successfully",
    )


# private path
@router.post("/get/report/summary")
async def get_report_summary(
    db=Depends(database),
    data=User_Doc_Hash,
    user=Depends(verify_token),
):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=await File_Services.get_report_summary(
            db=db,
            file_hash=data.file_hash,
            user_id=user["id"],
        ),
    )


app.include_router(router)
