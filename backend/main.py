from fastapi import FastAPI, UploadFile, File, HTTPException, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

import uuid
import os
import logging
import time
import json
import asyncio
from datetime import datetime
from typing import AsyncGenerator

from backend.config import get_settings
from backend.models.schemas import (
    ChatRequest, ChatResponse, AgentType,
    ChatMessage, MessageRole, ResumeVersion
)
from backend.services.firebase_service import FirebaseService
from backend.services.parser_service import ParserService
from backend.services.vector_service import VectorService
from backend.orchestrator.crew_manager import CrewManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('app.log')
    ]
)
logger = logging.getLogger(__name__)

# Initialize
settings = get_settings()
app = FastAPI(title="Resume Optimization System", version="1.0.0")


# Add request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"{'=' * 80}")
    logger.info(f"Incoming Request: {request.method} {request.url.path}")

    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time

    logger.info(f"Response Status: {response.status_code} | Time: {process_time:.2f}s")
    logger.info(f"{'=' * 80}")

    return response


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Services - Initialize once
firebase_service = FirebaseService()
parser_service = ParserService()
vector_service = VectorService()
crew_manager = CrewManager()


# ========== API ROUTES ==========

@app.post("/api/upload-resume")
async def upload_resume(
        user_id: str = Form(...),
        conversation_id: str = Form(None),
        file: UploadFile = File(...)
):
    """Upload and parse resume"""
    try:
        logger.info(f"Upload request - User: {user_id}, File: {file.filename}")

        contents = await file.read()
        if len(contents) > settings.max_resume_size_mb * 1024 * 1024:
            raise HTTPException(400, "File too large")

        resume_text = parser_service.parse_resume(contents, file.filename)
        logger.info(f"Resume parsed, length: {len(resume_text)}")

        if not conversation_id:
            conversation_id = str(uuid.uuid4())
            firebase_service.create_conversation(user_id, conversation_id, resume_text)
            logger.info(f"New conversation created: {conversation_id}")
        else:
            version = ResumeVersion(
                version_id=str(uuid.uuid4()),
                content=resume_text,
                changes_summary="Initial upload"
            )
            firebase_service.add_resume_version(conversation_id, version)
            logger.info(f"Version added to conversation: {conversation_id}")

        vector_service.store_resume(conversation_id, resume_text, {
            "user_id": user_id,
            "filename": file.filename
        })
        logger.info(f"Resume stored in vector DB")

        return {
            "conversation_id": conversation_id,
            "message": "Resume uploaded successfully",
            "resume_preview": resume_text[:500] + "..."
        }

    except ValueError as e:
        logger.error(f"ValueError: {str(e)}")
        raise HTTPException(400, str(e))
    except Exception as e:
        logger.error(f"Error processing resume: {str(e)}", exc_info=True)
        raise HTTPException(500, f"Error processing resume: {str(e)}")


def format_sse(data: dict) -> str:
    """
    Format data as Server-Sent Event
    SSE format: data: {json}\n\n
    """
    return f"data: {json.dumps(data)}\n\n"


@app.post("/api/chat-stream")
async def chat_stream(request: ChatRequest):
    """
    Process chat message with real-time streaming updates

    Streams Server-Sent Events (SSE) to show progress:
    1. Routing step
    2. Agent selection
    3. Processing updates
    4. Final result
    """

    async def event_generator() -> AsyncGenerator[str, None]:
        """Generate SSE events as processing happens"""
        try:
            logger.info(f"Stream chat request - Conversation: {request.conversation_id}")

            # Step 1: Initialize
            yield format_sse({
                "step": "initializing",
                "message": "Initializing request...",
                "progress": 5
            })
            await asyncio.sleep(0.1)

            # Step 2: Get/create conversation
            conversation = firebase_service.get_conversation(request.conversation_id)
            if not conversation:
                if not request.resume_content:
                    yield format_sse({
                        "step": "error",
                        "error": "No conversation found. Please upload a resume first."
                    })
                    return

                conversation_id = str(uuid.uuid4())
                conversation = firebase_service.create_conversation(
                    request.user_id,
                    conversation_id,
                    request.resume_content
                )
                logger.info(f"New conversation created: {conversation_id}")
            else:
                conversation_id = conversation.conversation_id

            # Step 3: Save user message
            user_message = ChatMessage(
                role=MessageRole.USER,
                content=request.message
            )
            firebase_service.add_message(conversation_id, user_message)

            # Step 4: Routing phase
            yield format_sse({
                "step": "routing",
                "message": "🧠 Analyzing your request with Router Agent...",
                "progress": 15
            })
            await asyncio.sleep(0.5)

            # Step 5: Process with crew manager (with callback for progress)
            progress_updates = []

            def progress_callback(data: dict):
                """Capture progress updates from crew manager"""
                progress_updates.append(data)
                logger.info(f"Progress callback: {data}")

            # Execute crew manager
            result = crew_manager.process_message(
                request.message,
                conversation.current_resume,
                conversation.messages,
                callback=progress_callback
            )

            # Emit captured progress updates
            for update in progress_updates:
                if update.get('step') == 'routing_complete':
                    yield format_sse({
                        "step": "routing_complete",
                        "agent_type": update.get('agent_type'),
                        "confidence": update.get('confidence'),
                        "reasoning": update.get('reasoning'),
                        "message": f"✅ Selected: {update.get('agent_type')}",
                        "progress": 30
                    })
                    await asyncio.sleep(0.3)

                elif update.get('step') == 'agent_execution':
                    yield format_sse({
                        "step": "processing",
                        "agent_type": update.get('agent_type'),
                        "message": f"⚙️ Processing with {update.get('agent_type')}...",
                        "progress": 50
                    })
                    await asyncio.sleep(0.3)

            # Check if successful
            if not result.get("success"):
                logger.error(f"Crew manager failed: {result.get('error')}")
                yield format_sse({
                    "step": "error",
                    "error": result.get("error", "Failed to process message")
                })
                return

            # Step 6: Finalizing
            yield format_sse({
                "step": "finalizing",
                "message": "💾 Saving results...",
                "progress": 80
            })
            await asyncio.sleep(0.3)

            # Step 7: Update resume if changed
            updated_resume = result.get("updated_resume")
            version_id = None

            if updated_resume and updated_resume != conversation.current_resume:
                version_id = str(uuid.uuid4())
                version = ResumeVersion(
                    version_id=version_id,
                    content=updated_resume,
                    changes_summary=result.get("response", result.get("optimized_resume", "Resume updated")),
                    modified_by_agent=result.get("agent_used")
                )
                firebase_service.add_resume_version(conversation_id, version)
                logger.info(f"Resume version created: {version_id}")

            # Step 8: Save assistant message
            # Handle different response formats from agents
            response_text = (
                    result.get("response") or
                    result.get("optimized_resume") or
                    result.get("enhanced_section") or
                    result.get("translated_resume") or
                    "Resume has been optimized successfully."
            )

            assistant_message = ChatMessage(
                role=MessageRole.ASSISTANT,
                content=response_text,
                agent_used=result.get("agent_used"),
                metadata=result.get("details")
            )
            firebase_service.add_message(conversation_id, assistant_message)

            # Step 9: Send final result
            yield format_sse({
                "step": "complete",
                "message": "✅ Complete!",
                "progress": 100,
                "result": {
                    "conversation_id": conversation_id,
                    "message": response_text,
                    "agent_used": result.get("agent_used", AgentType.SECTION_ENHANCEMENT).value if result.get(
                        "agent_used") else AgentType.SECTION_ENHANCEMENT.value,
                    "reasoning": result.get("intent", {}).get("reasoning"),
                    "updated_resume": updated_resume,
                    "version_id": version_id,
                    "metadata": result.get("details")
                }
            })

            logger.info("Streaming complete")

        except Exception as e:
            logger.error(f"Error in chat stream: {str(e)}", exc_info=True)
            yield format_sse({
                "step": "error",
                "error": str(e)
            })

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Process chat message (synchronous version)"""
    try:
        logger.info(f"Chat request - Conversation: {request.conversation_id}")

        conversation = firebase_service.get_conversation(request.conversation_id)
        if not conversation:
            if not request.resume_content:
                raise HTTPException(400, "No conversation found. Please upload a resume first.")

            conversation_id = str(uuid.uuid4())
            conversation = firebase_service.create_conversation(
                request.user_id,
                conversation_id,
                request.resume_content
            )
            logger.info(f"New conversation created: {conversation_id}")
        else:
            conversation_id = conversation.conversation_id

        user_message = ChatMessage(
            role=MessageRole.USER,
            content=request.message
        )
        firebase_service.add_message(conversation_id, user_message)

        result = crew_manager.process_message(
            request.message,
            conversation.current_resume,
            conversation.messages
        )

        if not result["success"]:
            raise HTTPException(400, result.get("error", "Failed to process message"))

        updated_resume = result.get("updated_resume")
        version_id = None

        if updated_resume and updated_resume != conversation.current_resume:
            version_id = str(uuid.uuid4())
            version = ResumeVersion(
                version_id=version_id,
                content=updated_resume,
                changes_summary=result.get("response", "Resume updated"),
                modified_by_agent=result.get("agent_used")
            )
            firebase_service.add_resume_version(conversation_id, version)

        assistant_message = ChatMessage(
            role=MessageRole.ASSISTANT,
            content=result["response"],
            agent_used=result.get("agent_used"),
            metadata=result.get("details")
        )
        firebase_service.add_message(conversation_id, assistant_message)

        return ChatResponse(
            conversation_id=conversation_id,
            message=result["response"],
            agent_used=result.get("agent_used", AgentType.SECTION_ENHANCEMENT),
            reasoning=result.get("intent", {}).get("reasoning"),
            updated_resume=updated_resume,
            version_id=version_id,
            metadata=result.get("details")
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing chat: {str(e)}", exc_info=True)
        raise HTTPException(500, f"Error processing chat: {str(e)}")


@app.get("/api/conversation/{conversation_id}")
async def get_conversation(conversation_id: str):
    """Get conversation history"""
    logger.info(f"Fetching conversation: {conversation_id}")
    conversation = firebase_service.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(404, "Conversation not found")
    return conversation.model_dump()


@app.get("/api/resume-versions/{conversation_id}")
async def get_resume_versions(conversation_id: str):
    """Get all resume versions"""
    logger.info(f"Fetching resume versions for: {conversation_id}")
    versions = firebase_service.get_resume_versions(conversation_id)
    return {"versions": [v.model_dump() for v in versions]}


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    logger.info("Health check called")
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/api/test")
async def test_endpoint():
    """Simple test endpoint"""
    logger.info("TEST ENDPOINT CALLED!")
    return {"message": "Backend is working!", "timestamp": datetime.utcnow().isoformat()}


@app.post("/api/test-upload")
async def test_upload(file: UploadFile = File(...)):
    """Test file upload"""
    logger.info(f"TEST UPLOAD - File received: {file.filename}")
    contents = await file.read()
    logger.info(f"File size: {len(contents)} bytes")
    return {
        "filename": file.filename,
        "size": len(contents),
        "message": "File received successfully!"
    }


# ========== STATIC FILES ==========

FRONTEND_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "frontend"
)
logger.info(f"Frontend directory: {FRONTEND_DIR}")

if os.path.exists(FRONTEND_DIR):
    @app.get("/", response_class=FileResponse)
    async def serve_frontend():
        logger.info("Serving frontend index.html")
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


    try:
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")
        logger.info("Static files mounted at /assets")
    except Exception as e:
        logger.warning(f"Could not mount static files: {e}")
else:
    logger.warning(f"Frontend directory not found at {FRONTEND_DIR}")


    @app.get("/")
    async def root():
        return {"message": "Resume Optimization System API", "status": "running"}

if __name__ == "__main__":
    import uvicorn

    logger.info("Starting Resume Optimization System...")
    logger.info(f"Host: {settings.host}")
    logger.info(f"Port: {settings.port}")

    uvicorn.run(
        "backend.main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )