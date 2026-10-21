
from fastapi import FastAPI

from app.routers.users import router as users_router
from app.routers.auth import router as auth_router
from app.routers.investigations import router as investigations_router

app = FastAPI()
app.include_router(users_router)
app.include_router(auth_router)
app.include_router(investigations_router)


@app.get("/health") #health adresine gelen HTTP GET isteklerini bu fonksiyona yönlendir
def health_check():
    return {"status": "ok"}
