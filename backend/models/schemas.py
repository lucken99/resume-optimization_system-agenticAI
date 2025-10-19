from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class AgentType(str, Enum):
    COMPANY_RESEARCH = "company_research"
    JOB_MATCHING = "job_matching"
    SECTION_ENHANCEMENT = "section_enhancement"
    ROUTER = "router"
    TRANSLATION_LOCALIZATION = "translation_localization"

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

class ChatMessage(BaseModel):
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    agent_used: Optional[AgentType] = None
    metadata: Optional[Dict[str, Any]] = None

class ResumeVersion(BaseModel):
    version_id: str
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    changes_summary: Optional[str] = None
    modified_by_agent: Optional[AgentType] = None

class ConversationState(BaseModel):
    conversation_id: str
    user_id: str
    messages: List[ChatMessage] = []
    current_resume: Optional[str] = None
    resume_versions: List[ResumeVersion] = []
    context: Dict[str, Any] = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    user_id: str
    message: str
    resume_content: Optional[str] = None

class ChatResponse(BaseModel):
    conversation_id: str
    message: str
    agent_used: AgentType
    reasoning: Optional[str] = None
    updated_resume: Optional[str] = None
    version_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class UploadResumeRequest(BaseModel):
    user_id: str
    conversation_id: Optional[str] = None

class IntentClassification(BaseModel):
    agent_type: AgentType
    confidence: float
    reasoning: str
    extracted_entities: Dict[str, Any] = {}