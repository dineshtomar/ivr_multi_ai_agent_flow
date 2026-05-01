from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal
from enum import Enum


class NodeType(str, Enum):
    MENU = "menu"
    ACTION = "action"
    TRANSFER = "transfer"
    EXIT = "exit"
    RETRY = "retry"
    FALLBACK = "fallback"


class Tone(str, Enum):
    PROFESSIONAL = "professional"
    FRIENDLY = "friendly"
    CASUAL = "casual"
    FORMAL = "formal"


class BusinessType(str, Enum):
    ECOMMERCE = "e-commerce"
    HEALTHCARE = "healthcare"
    BANKING = "banking"
    TELECOM = "telecom"
    EDUCATION = "education"
    TRAVEL = "travel"
    SUPPORT = "support"
    GENERAL = "general"


class Language(str, Enum):
    English = "en"
    Spanish = "es"
    French = "fr"
    German = "de"
    Hindi = "hi"
    Mandarin = "zh"
    Japanese = "ja"


# ==================== Agent 1: Requirement Analyzer Output ====================

class RequirementAnalysis(BaseModel):
    business_type: BusinessType = Field(..., description="Type of business")
    intents: List[str] = Field(..., description="User intents identified")
    tone: Tone = Field(..., description="Recommended voice tone")
    language: Language = Field(..., description="Primary language")
    key_entities: List[str] = Field(..., description="Key business entities")
    additional_notes: Optional[str] = Field(None, description="Additional context")
    is_valid_input: bool = Field(True, description="Whether input is valid business/IVR related content")
    validation_message: Optional[str] = Field(None, description="Validation message if input is not business-related")


# ==================== Agent 2: Flow Designer Output ====================

class IVRNode(BaseModel):
    id: str = Field(..., description="Unique node identifier")
    type: NodeType = Field(..., description="Type of node")
    message: str = Field(..., description="Voice message to play")
    options: Optional[List[Dict[str, Any]]] = Field(None, description="Menu options (for menu nodes)")
    action: Optional[str] = Field(None, description="Action to perform (for action nodes)")
    destination: Optional[str] = Field(None, description="Transfer destination (for transfer nodes)")
    next_node: Optional[str] = Field(None, description="Next node ID (for non-menu flows)")
    retry_count: Optional[int] = Field(0, description="Number of retries allowed")


class IVRFlow(BaseModel):
    name: str = Field(..., description="IVR flow name")
    description: str = Field(..., description="Flow description")
    start_node: str = Field(..., description="Starting node ID")
    nodes: List[IVRNode] = Field(..., description="All nodes in the flow")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


# ==================== Agent 3: Validation Output ====================

class ValidationIssue(BaseModel):
    severity: Literal["error", "warning", "info"] = Field(..., description="Issue severity")
    node_id: Optional[str] = Field(None, description="Affected node ID")
    message: str = Field(..., description="Issue description")
    suggestion: Optional[str] = Field(None, description="Suggested fix")


class ValidationResult(BaseModel):
    validation_status: Literal["passed", "failed", "needs_fixes"] = Field(..., description="Overall validation status")
    issues_found: List[ValidationIssue] = Field(default_factory=list, description="List of issues")
    corrected_flow: Optional[IVRFlow] = Field(None, description="Corrected flow if needed")


# ==================== Agent 4: Optimization Output ====================

class OptimizationChange(BaseModel):
    change_type: str = Field(..., description="Type of optimization made")
    node_id: Optional[str] = Field(None, description="Affected node")
    original: Optional[str] = Field(None, description="Original state")
    optimized: str = Field(..., description="Optimized state")
    reason: str = Field(..., description="Why this change was made")


class OptimizationResult(BaseModel):
    optimized_flow: IVRFlow = Field(..., description="Optimized IVR flow")
    changes_made: List[OptimizationChange] = Field(default_factory=list, description="List of changes")
    voice_improvements: List[str] = Field(default_factory=list, description="Voice clarity improvements")


# ==================== Agent 5: Exporter Output ====================

class IVRConfig(BaseModel):
    version: str = Field(default="1.0", description="Config version")
    flow: IVRFlow = Field(..., description="Final IVR flow")
    config: Dict[str, Any] = Field(..., description="Twilio-like configuration")
    business_rules_applied: List[str] = Field(default_factory=list, description="Applied business rules")
    export_timestamp: str = Field(..., description="Export timestamp")


# ==================== Pipeline State ====================

class AgentStep(BaseModel):
    agent_name: str = Field(..., description="Agent name")
    status: Literal["running", "completed", "error"] = Field(..., description="Step status")
    output: Optional[Dict[str, Any]] = Field(None, description="Agent output")
    logs: List[str] = Field(default_factory=list, description="Step logs")
    timestamp: str = Field(..., description="Timestamp")


class PipelineState(BaseModel):
    session_id: str = Field(..., description="Unique session ID")
    input_text: Optional[str] = Field(None, description="Original input text")
    steps: List[AgentStep] = Field(default_factory=list, description="Pipeline steps")
    final_output: Optional[IVRConfig] = Field(None, description="Final IVR config")
    current_step: int = Field(default=0, description="Current step index")
    status: Literal["idle", "running", "completed", "error"] = Field(default="idle")


# ==================== API Request/Response ====================

class GenerateIVRRequest(BaseModel):
    text: Optional[str] = Field(None, description="Plain text prompt")
    filename: Optional[str] = Field(None, description="Uploaded filename")


class GenerateIVRResponse(BaseModel):
    session_id: str = Field(..., description="Session ID")
    status: str = Field(..., description="Processing status")
    config: Optional[IVRConfig] = Field(None, description="Final IVR config")
    steps: List[AgentStep] = Field(default_factory=list, description="Pipeline steps")


class ProcessingStatus(BaseModel):
    session_id: str = Field(..., description="Session ID")
    status: str = Field(..., description="Current status")
    current_step: str = Field(..., description="Current agent step")
    progress: float = Field(..., description="Progress percentage")
    logs: List[str] = Field(default_factory=list, description="Recent logs")
