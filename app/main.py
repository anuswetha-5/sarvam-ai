"""
Main FastAPI entry point for the Sarvam AI Skill-Learning Platform.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from app.routes import router

app = FastAPI(
    title="Sarvam AI Skill-Learning Platform",
    description="Adaptive Skill-Learning & Consistency Platform for Sarvam Year-End Hackathon",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include API routes
app.include_router(router)


@app.get("/", include_in_schema=False)
async def root():
    """Serve the main frontend UI."""
    return FileResponse("templates/index.html")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)