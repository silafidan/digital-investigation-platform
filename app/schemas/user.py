
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class UserCreate(BaseModel):
    
    email:EmailStr
    password:str #istek sırasında alınnanparola,dataya kaydedilmeyecek.
    role: str = "investigator" #İstek sırasında rol verilmezse varsayılan olarak investigator kullanılır.
   

class UserResponse(BaseModel):
    id:int
    email:str
    role:str
    created_at:datetime

    model_config = ConfigDict(from_attributes= True)
