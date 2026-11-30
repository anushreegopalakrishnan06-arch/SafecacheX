from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class ModelCategory(str, Enum):
    CHEAP = "cheap"
    POWERFUL = "powerful"
    LOCAL = "local"


class ModelInfo(BaseModel):
    id: Optional[str] = None
    model_name: str
    provider: str
    category: ModelCategory
    cost_per_1k_input_tokens: float = 0.0
    cost_per_1k_output_tokens: float = 0.0
    max_tokens: int = 4096
    is_available: bool = True
    is_active: bool = True
    priority: int = 1
    capabilities: List[str] = Field(default_factory=list)


class RoutingDecision(BaseModel):
    selected_model: str
    category: ModelCategory
    provider: str
    reason: str
    complexity_score: float
    estimated_cost: float
    fallback_models: List[str] = Field(default_factory=list)


class ModelCreateRequest(BaseModel):
    model_name: str
    provider: str
    category: ModelCategory
    cost_per_1k_input_tokens: float = 0.0
    cost_per_1k_output_tokens: float = 0.0
    max_tokens: int = 4096
    priority: int = 1
    capabilities: List[str] = Field(default_factory=list)


class ModelUpdateRequest(BaseModel):
    is_available: Optional[bool] = None
    is_active: Optional[bool] = None
    priority: Optional[int] = None
    cost_per_1k_input_tokens: Optional[float] = None
    cost_per_1k_output_tokens: Optional[float] = None
