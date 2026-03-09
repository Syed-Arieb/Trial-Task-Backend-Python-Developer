from fastapi import FastAPI
from app.routers import outline, chapters, compile

# Application instance
app = FastAPI(title="Automated Book Generation System", version="1.0")

# Register API endpoints
app.include_router(outline.router)
app.include_router(chapters.router)
app.include_router(compile.router)


# Basic health check to verify the server is running
@app.get("/")
def read_root():
    return {"message": "Online"}
