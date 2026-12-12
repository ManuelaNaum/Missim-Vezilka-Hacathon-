from pydantic import BaseModel, Field
from typing import Optional, Literal

class SimulationRequest(BaseModel):
    source_start_hour: int = Field(ge=0, le=23)
    target_start_hour: int = Field(ge=0, le=23)
    energy_kwh: float = Field(gt=0)
    source_price_eur_mwh: float = Field(ge=0)
    target_price_eur_mwh: float = Field(ge=0)
    days: int = Field(default=1, ge=1, le=366)

class AgentQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=2000)

class ValueLabel(BaseModel):
    value: float
    type: Literal["measured", "calculated", "estimated"]
