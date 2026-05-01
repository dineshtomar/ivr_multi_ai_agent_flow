"""
Multi-Agent AI IVR Builder Platform - FastAPI Backend

This is the main FastAPI application that orchestrates the multi-agent
pipeline for IVR generation.
"""

import os
import sys
import traceback
import logging
import asyncio
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Import services and schemas
from schemas.ivr import (
    GenerateIVRRequest, GenerateIVRResponse, ProcessingStatus,
    PipelineState, IVRConfig
)
from services.pipeline import get_pipeline, run_ivr_pipeline
from utils.document_parser import DocumentParser
from utils.helpers import generate_session_id, sanitize_json_output


# Startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application lifespan events."""
    # Startup
    print("🚀 Starting Multi-Agent IVR Builder Platform")
    
    # Check OpenAI API key
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  WARNING: OPENAI_API_KEY not set. Please set it in .env file")
    else:
        print("✅ OpenAI API key configured")
    
    print(f"📁 Supported document formats: {DocumentParser.get_supported_formats()}")
    print("🤖 Agents initialized: RequirementAnalyzer, FlowDesigner, Validator, Optimizer, Exporter")
    
    yield
    
    # Shutdown
    print("👋 Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Multi-Agent AI IVR Builder",
    description="AI-powered IVR flow generation using multi-agent pipeline",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== Health Check ====================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "agents_ready": True
    }


# ==================== IVR Generation Endpoints ====================

async def _run_pipeline_background(session_id: str, text: str, filename: Optional[str]):
    """Run pipeline in background."""
    try:
        logger.info(f"[BG Task {session_id}] Starting background pipeline")
        await run_ivr_pipeline(text, filename, session_id)
        logger.info(f"[BG Task {session_id}] Background pipeline completed")
    except Exception as e:
        logger.error(f"[BG Task {session_id}] Background pipeline error: {str(e)}")
        logger.error(f"[BG Task {session_id}] Traceback: {traceback.format_exc()}")


@app.post("/api/generate", response_model=GenerateIVRResponse)
async def generate_ivr_text(request: GenerateIVRRequest, background_tasks: BackgroundTasks):
    """
    Generate IVR from text prompt.
    
    This endpoint initiates the multi-agent pipeline asynchronously:
    1. Returns immediately with session_id
    2. Poll /api/status/{session_id} for progress
    3. Pipeline runs in background
    
    Agents: Requirement Analyzer → Flow Designer → Validation → Optimization → Exporter
    """
    logger.info(f"API /api/generate called - text length: {len(request.text) if request.text else 0}")
    logger.info(f"API Request filename: {request.filename}")
    
    if not request.text:
        logger.warning("API /api/generate rejected - text prompt is required")
        raise HTTPException(status_code=400, detail="Text prompt is required")
    
    # Generate session ID and start background task
    session_id = generate_session_id()
    logger.info(f"API /api/generate - initiating async pipeline, session: {session_id}")
    
    # Start pipeline in background
    background_tasks.add_task(_run_pipeline_background, session_id, request.text, request.filename)
    
    # Return immediately with session ID
    return GenerateIVRResponse(
        session_id=session_id,
        status="running",
        config=None,
        steps=[]
    )


@app.post("/api/generate/upload", response_model=GenerateIVRResponse)
async def generate_ivr_upload(
    file: UploadFile = File(...),
    text: Optional[str] = Form(None),
    background_tasks: BackgroundTasks = None
):
    """
    Generate IVR from file upload (PDF, DOCX, TXT).
    Optionally combine with additional text prompt.
    
    Returns immediately with session_id. Poll /api/status/{session_id} for progress.
    """
    if not file:
        raise HTTPException(status_code=400, detail="File is required")
    
    # Validate file extension
    import os.path
    filename = file.filename
    extension = os.path.splitext(filename)[1].lower()
    supported = DocumentParser.get_supported_formats()
    
    if extension not in supported:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file format: {extension}. Supported: {supported}"
        )
    
    try:
        # Read and parse document
        content = await file.read()
        parsed_text = DocumentParser.parse(content, filename)
        
        # Combine with additional text if provided
        full_input = parsed_text
        if text:
            full_input = f"{text}\n\n{parsed_text}"
        
        # Generate session ID and start background task
        session_id = generate_session_id()
        logger.info(f"API /api/generate/upload - initiating async pipeline, session: {session_id}")
        
        # Start pipeline in background
        background_tasks.add_task(_run_pipeline_background, session_id, full_input, filename)
        
        # Return immediately with session ID
        return GenerateIVRResponse(
            session_id=session_id,
            status="running",
            config=None,
            steps=[]
        )
        
    except Exception as e:
        logger.error(f"Processing error in /api/generate/upload: {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


# ==================== Status & Session Endpoints ====================

@app.get("/api/status/{session_id}", response_model=ProcessingStatus)
async def get_status(session_id: str):
    """Get current status of a pipeline session."""
    pipeline = get_pipeline()
    status = pipeline.get_session_status(session_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return ProcessingStatus(**status)


@app.get("/api/session/{session_id}")
async def get_session(session_id: str):
    """Get full session state including all steps and output."""
    pipeline = get_pipeline()
    state = pipeline.get_session(session_id)

    if not state:
        raise HTTPException(status_code=404, detail="Session not found")

    # Sanitize output for JSON serialization
    sanitized = sanitize_json_output(state.model_dump())
    return sanitized


@app.post("/api/retry/{session_id}")
async def retry_step(session_id: str, step_name: str = "optimizer"):
    """
    Retry a failed step in the pipeline.

    Args:
        session_id: The session ID to retry
        step_name: The step to retry (default: optimizer)

    Returns:
        Updated session state after retry
    """
    logger.info(f"API /api/retry/{session_id} called for step: {step_name}")

    pipeline = get_pipeline()
    state = pipeline.get_session(session_id)

    if not state:
        raise HTTPException(status_code=404, detail="Session not found")

    # Check if retry is available
    status = pipeline.get_session_status(session_id)
    if not status or not status.get("retry_available"):
        raise HTTPException(status_code=400, detail="Retry not available for this session")

    # Run retry
    try:
        updated_state = await pipeline.retry_step(session_id, step_name)
        if not updated_state:
            raise HTTPException(status_code=500, detail="Retry failed")

        return sanitize_json_output(updated_state.model_dump())
    except Exception as e:
        logger.error(f"Retry failed: {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Retry failed: {str(e)}")


@app.get("/api/validation-issues/{session_id}")
async def get_validation_issues(session_id: str):
    """
    Get detailed validation issues for a session.

    Returns:
        List of validation issues with severity, node_id, message, and suggestion
    """
    logger.info(f"API /api/validation-issues/{session_id} called")

    pipeline = get_pipeline()
    state = pipeline.get_session(session_id)

    if not state:
        raise HTTPException(status_code=404, detail="Session not found")

    issues = pipeline.get_validation_issues(session_id)
    if issues is None:
        raise HTTPException(status_code=404, detail="Validation step not found")

    return {
        "session_id": session_id,
        "issues_count": len(issues),
        "issues": issues
    }


# ==================== Export Endpoints ====================

@app.get("/api/export/{session_id}")
async def export_config(session_id: str):
    """Export final IVR configuration."""
    pipeline = get_pipeline()
    state = pipeline.get_session(session_id)
    
    if not state:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if not state.final_output:
        raise HTTPException(status_code=400, detail="Pipeline not yet complete")
    
    return sanitize_json_output(state.final_output.model_dump())


@app.get("/api/export/{session_id}/download")
async def download_config(session_id: str):
    """Download IVR configuration as JSON file."""
    from fastapi.responses import StreamingResponse
    import json
    import io
    
    pipeline = get_pipeline()
    state = pipeline.get_session(session_id)
    
    if not state or not state.final_output:
        raise HTTPException(status_code=404, detail="Configuration not found")
    
    # Convert to JSON
    config_json = json.dumps(
        state.final_output.model_dump(), 
        indent=2,
        default=str
    )
    
    # Create file-like object
    file_obj = io.BytesIO(config_json.encode())
    
    # Generate filename
    flow_name = state.final_output.flow.name.replace(" ", "_").lower()
    filename = f"ivr_config_{flow_name}_{session_id}.json"
    
    return StreamingResponse(
        file_obj,
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# ==================== Demo/Test Endpoints ====================

@app.post("/api/demo/quick")
async def quick_demo():
    """Quick demo with sample input - returns pre-computed result for testing."""
    sample_input = """
    We are an e-commerce company that needs an IVR system. 
    Customers should be able to check order status, track shipments, 
    request returns, speak to customer support, and get product information.
    We want a professional and friendly tone.
    """
    
    state = await run_ivr_pipeline(sample_input, "demo")
    
    return {
        "demo": True,
        "session_id": state.session_id,
        "status": state.status,
        "summary": {
            "business_type": state.final_output.flow.metadata.get("business_type") if state.final_output else None,
            "total_nodes": len(state.final_output.flow.nodes) if state.final_output else 0,
            "steps_completed": len(state.steps)
        },
        "config": sanitize_json_output(state.final_output.model_dump()) if state.final_output else None
    }


# ==================== Error Handlers ====================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Global exception handler caught: {str(exc)}")
    logger.error(f"Traceback: {traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "traceback": traceback.format_exc() if os.getenv("DEBUG") else None
        }
    )


# ==================== Main ====================

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")
    
    print(f"\n🌐 Starting server at http://{host}:{port}")
    print("📚 API Documentation: http://{}:{}/docs\n".format(host, port))
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
