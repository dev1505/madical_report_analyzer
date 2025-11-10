from pydantic import BaseModel


class User_Docs(BaseModel):
    file_name: str

class User_Doc_Hash(BaseModel):
    file_hash: str
