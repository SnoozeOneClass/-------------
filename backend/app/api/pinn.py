"""PINN analysis APIs."""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from pavement_system.pinn.pinn_interface import analyze_deflection_curve

router = APIRouter()


class PinnAnalyzeRequest(BaseModel):
    c: List[float] = Field(default_factory=lambda: [0.0, 10.0, 20.0, 30.0, 25.0, 15.0, 10.0])
    G: float = 50.0
    e2: float = 300.0
    h2: float = 0.2
    h1: float = 0.15


@router.get("/config")
async def get_pinn_config() -> Dict[str, Any]:
    return {
        "enabled": True,
        "defaults": {
            "c": [0.0, 10.0, 20.0, 30.0, 25.0, 15.0, 10.0],
            "G": 50.0,
            "e2": 300.0,
            "h2": 0.2,
            "h1": 0.15,
        },
    }


@router.post("/analyze")
async def analyze(request: PinnAnalyzeRequest) -> Dict[str, Any]:
    deflection = {"deflection": {"data": [[i * 20, v] for i, v in enumerate(request.c)]}}

    result = analyze_deflection_curve(
        deflection_data=deflection,
        G=request.G,
        e2=request.e2,
        h2=request.h2,
        h1=request.h1,
    )
    if result.get("status") == "error":
        raise HTTPException(status_code=400, detail=result.get("error", "PINN analysis failed"))
    return result

