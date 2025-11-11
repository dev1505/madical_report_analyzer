import hashlib
from typing import Any, Callable, Dict

from fastapi import BackgroundTasks, File, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from app.services.llm_services import LlmService
from app.services.parsers import *


async def safe_supabase_database_action(action: Callable[[], Any]) -> Dict[str, Any]:
    try:
        response = await action()
        data = getattr(response, "data", None)
        error = getattr(response, "error", None)
        if not data and hasattr(response, "__dict__"):
            data = response.__dict__.get("data")
        if error:
            raise HTTPException(
                status_code=500,
                detail=error,
            )
        if data is None:
            raise HTTPException(
                status_code=500,
                detail="No data returned from Supabase",
            )
        return {
            "success": True,
            "data": data,
            "error": None,
        }
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )


async def safe_supabase_storage_action(action: Callable[[], Any]) -> Dict[str, Any]:
    try:
        response = await action()
        if hasattr(response, "error") and response.error:
            raise HTTPException(
                status_code=500,
                detail=response.error,
            )
        if hasattr(response, "__dict__"):
            data = response.__dict__
        elif isinstance(response, dict):
            data = response
        else:
            data = {
                "result": str(response),
            }
        return {
            "success": True,
            "data": data,
            "error": None,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )


class File_Services:
    @staticmethod
    def create_file_hash(file_content):
        return hashlib.sha256(file_content).hexdigest()

    @staticmethod
    async def give_file_contents(
        file: UploadFile = File(...),
    ):
        try:
            return await file.read()
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=str(e),
            )

    @staticmethod
    def parse_uploaded_docs(mime_type, file_content):
        if mime_type == "application/pdf":
            return {
                "data": Parsers.parse_pdf(file_content=file_content),
                "success": True,
            }
        elif (
            mime_type
            == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ):
            return {
                "data": Parsers.parse_docx(file_content=file_content),
                "success": True,
            }
        else:
            return {
                "data": "File of this type is not supported",
                "success": False,
            }

    @staticmethod
    async def check_user_docs(mime_type, file_hash, db, user_id):
        db_response = await safe_supabase_database_action(
            lambda: db.table("user_docs")
            .select("*")
            .eq("file_hash", file_hash)
            .eq("user_id", user_id)
            .eq("mime_type", mime_type)
            .execute()
        )
        return db_response

    @staticmethod
    async def insert_user_docs_in_db(
        mime_type,
        file_name,
        file_content,
        file_hash,
        db,
        user_id,
    ):
        db_response = await safe_supabase_database_action(
            lambda: db.table("user_docs")
            .insert(
                {
                    "file_name": file_name,
                    "file_hash": file_hash,
                    "mime_type": mime_type,
                    "user_id": user_id,
                    "file_size": round(len(file_content) / 1024, 2),
                }
            )
            .execute()
        )
        return db_response

    @staticmethod
    async def insert_user_docs_in_storage(
        file_content,
        file_hash,
        mime_type,
        storage,
    ):
        storage_response = await safe_supabase_storage_action(
            lambda: storage.storage.from_("user_docs").upload(
                path=file_hash,
                file=file_content,
                file_options={
                    "cache-control": "3600",
                    "upsert": "false",
                    "content-type": mime_type,
                },
            )
        )
        return storage_response

    @staticmethod
    async def delete_user_docs_from_db(
        file_hash,
        db,
        user_id,
    ):
        db_response = await safe_supabase_database_action(
            lambda: db.table("user_docs")
            .delete()
            .eq("file_hash", [file_hash])
            .eq("user_id", user_id)
            .execute()
        )
        return db_response

    @staticmethod
    async def delete_user_docs_from_storage(
        file_hash,
        storage,
    ):
        storage_response = await safe_supabase_storage_action(
            lambda: storage.from_("user_docs").remove([str(file_hash)])
        )
        return storage_response

    @staticmethod
    async def manage_parsing_and_summary(
        mime_type,
        file_content,
        file_hash,
        db,
    ):
        parsed_doc = File_Services.parse_uploaded_docs(mime_type, file_content)
        summary_prompt = f"Generate a detailed summary of the given medical report. Report - {parsed_doc['data']}"
        generate_report_summary = LlmService.generate_report(prompt=summary_prompt)
        db_response = await safe_supabase_database_action(
            lambda: db.table("user_docs")
            .update(
                {
                    "file_summary": generate_report_summary,
                }
            )
            .eq("file_hash", file_hash)
            .execute()
        )
        return db_response

    @staticmethod
    async def manage_report_analytics(
        parsed_doc,
        file_hash,
        db,
    ):
        summary_prompt = f"Generate a anaytics of this report in json format where key is the name of mineral and value is its mineral value, manage deficiency and other give every important information from the report, do not give summary, and if report has no analytics, give empty json, report is given hereby, Report - {parsed_doc['data']}"
        generate_report_analytics = LlmService.generate_report_analytics(
            prompt=summary_prompt
        )
        print(generate_report_analytics)
        db_response = await safe_supabase_database_action(
            lambda: db.table("user_docs")
            .update(
                {
                    "file_analytics": generate_report_analytics,
                }
            )
            .eq("file_hash", file_hash)
            .execute()
        )
        return db_response

    @staticmethod
    async def upload_report(
        storage,
        db,
        user_id,
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
    ):
        file_content = await File_Services.give_file_contents(file=file)
        file_name = file.filename
        file_hash = File_Services.create_file_hash(file_content=file_content)
        print(file_hash)
        mime_type = file.content_type
        check_hash = await File_Services.check_user_docs(
            db=db,
            file_hash=file_hash,
            mime_type=mime_type,
            user_id=user_id,
        )
        if check_hash["data"]:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "data": "Document already exists, please check your uploaded documents.",
                },
            )
        else:
            parsed_doc = File_Services.parse_uploaded_docs(mime_type, file_content)
            await File_Services.insert_user_docs_in_storage(
                storage=storage,
                file_content=file_content,
                file_hash=file_hash,
                mime_type=mime_type,
            )
            await File_Services.insert_user_docs_in_db(
                db=db,
                file_content=file_content,
                file_hash=file_hash,
                file_name=file_name,
                mime_type=mime_type,
                user_id=user_id,
            )
            background_tasks.add_task(
                File_Services.manage_parsing_and_summary,
                mime_type=mime_type,
                parsed_doc=parsed_doc,
                file_content=file_content,
                file_hash=file_hash,
                db=db,
            )
            background_tasks.add_task(
                File_Services.manage_report_analytics,
                parsed_doc=parsed_doc,
                file_hash=file_hash,
                db=db,
            )
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={
                    "data": "Document uploaded successfully.",
                },
            )

    @staticmethod
    async def get_user_doc_hash(db, user_id, file_name):
        db_response = await safe_supabase_database_action(
            lambda: db.table("user_docs")
            .select("*")
            .eq("user_id", user_id)
            .eq("file_name", file_name)
            .execute()
        )
        return db_response["data"][0]["file_hash"]

    @staticmethod
    async def get_user_doc_from_storage(db, user_id, file_name):
        db_response = await safe_supabase_database_action(
            lambda: db.table("user_docs")
            .select("*")
            .eq("user_id", user_id)
            .eq("file_name", file_name)
            .execute()
        )
        return db_response["data"][0]

    @staticmethod
    async def get_user_doc(db, user_id, file_name):
        db_response = await safe_supabase_database_action(
            lambda: db.table("user_docs")
            .select("*")
            .eq("user_id", user_id)
            .eq("file_name", file_name)
            .execute()
        )
        return db_response["data"][0]

    @staticmethod
    async def get_user_single_doc_public_path(db, file_hash, storage):
        database_response = await safe_supabase_database_action(
            lambda: db.table("user_docs")
            .select("*")
            .eq("file_hash", file_hash)
            .execute()
        )
        storage_response = await safe_supabase_storage_action(
            lambda: storage.storage.from_("user_docs").create_signed_url(
                str(database_response["data"][0]["id"]),
                3600,
            )
        )
        return storage_response

    @staticmethod
    async def get_user_docs(db, user_id):
        db_response = await safe_supabase_database_action(
            lambda: db.table("user_docs").select("*").eq("user_id", user_id).execute()
        )
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content=db_response["data"],
        )

    @staticmethod
    async def remove_user_docs(user_id, db, storage, file_name):
        file_hash = await File_Services.get_user_doc_hash(
            db=db, file_name=file_name, user_id=user_id
        )
        await File_Services.delete_user_docs_from_db(
            file_hash=file_hash,
            db=db,
            user_id=user_id,
        )
        await File_Services.delete_user_docs_from_storage(
            file_hash=file_hash,
            storage=storage,
        )

    @staticmethod
    async def get_report_summary(db, file_hash, user_id):
        db_response = await safe_supabase_database_action(
            lambda: db.table("user_docs")
            .select("*")
            .eq("file_hash", file_hash)
            .eq("user_id", user_id)
            .execute()
        )
        return db_response
