
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.routers.users import router as users_router
from app.routers.auth import router as auth_router
from app.routers.investigations import router as investigations_router
from app.routers import evidences


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173","http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dosya boyutu: 50 MiB
MAX_FILE_SIZE = 50 * 1024 * 1024

# Multipart form verileri için ek pay
MAX_REQUEST_SIZE = MAX_FILE_SIZE + (2 * 1024 * 1024)


@app.middleware("http")
async def limit_upload_request_size(request: Request, call_next):

    if (
        request.method == "POST"
        and request.url.path.startswith("/evidences/upload/")
    ):
        content_length = request.headers.get("content-length")

        if content_length:
            try:
                request_size = int(content_length)
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Invalid Content-Length header."},
                )

            if request_size > MAX_REQUEST_SIZE:
                return JSONResponse(
                    status_code=413,
                    content={
                        "detail": "Upload request exceeds the allowed size."
                    },
                )

    return await call_next(request)


app.include_router(users_router)
app.include_router(auth_router)
app.include_router(investigations_router)
app.include_router(evidences.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
