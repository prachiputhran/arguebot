"""FastAPI adapter for the existing ArgueBot DDOE pipeline."""
from __future__ import annotations
import logging, os
from typing import Any
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("arguebot.api")
app = FastAPI(title="ArgueBot API", version="1.0.0", description="Evidence-aware argument analysis.")
origins = [x.strip() for x in os.getenv("FRONTEND_ORIGIN", "http://localhost:3000").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

class AnalyzeRequest(BaseModel):
    argument: str = Field(min_length=8, max_length=5000)

@app.get("/")
async def root() -> dict[str, str]:
    return {"name": "ArgueBot API", "status": "ok", "docs": "/docs"}

@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy"}

@app.post("/analyze")
async def analyze(request: AnalyzeRequest) -> Any:
    argument = request.argument.strip()
    if len(argument) < 8:
        raise HTTPException(status_code=422, detail="Please enter an argument with at least 8 characters.")
    try:
        from orchestration.ddoe.graph import run_ddoe
        result = await run_in_threadpool(run_ddoe, argument)
        return jsonable_encoder(result)
    except Exception as exc:
        logger.exception("ArgueBot analysis failed")
        raise HTTPException(status_code=500, detail=f"Analysis could not be completed ({type(exc).__name__}). Check backend logs and API quota/configuration.") from exc
