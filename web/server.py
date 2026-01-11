"""Web server with authentication and UI."""
from fastapi import FastAPI, Request, Form, HTTPException, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from agents.coordinator import coordinator
from web.auth import auth_manager
from core.mongodb import mongodb_manager
from typing import Optional
from contextlib import asynccontextmanager
import uvicorn
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/web_ui.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Templates
templates = Jinja2Templates(directory="web/templates")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for startup and shutdown."""
    # Startup
    from config.settings import settings
    
    # Check if MongoDB URI is configured (not placeholder)
    if settings.mongodb_uri and settings.mongodb_uri != "" and "username:password" not in settings.mongodb_uri:
        try:
            await mongodb_manager.connect()
            await auth_manager.ensure_indexes()
            print("✅ MongoDB connected")
        except Exception as e:
            print(f"⚠️  MongoDB connection failed: {e}")
            print("⚠️  Please check your MONGODB_URI in .env file")
    else:
        print("⚠️  MongoDB URI not configured - using placeholder")
        print("⚠️  Please set MONGODB_URI in .env file for full functionality")
    
    # Start coordinator (it will handle its own errors)
    try:
        await coordinator.start()
        print("✅ Coordinator started")
    except Exception as e:
        print(f"⚠️  Coordinator startup failed: {e}")
        print("⚠️  Some features may not work")
    
    yield
    
    # Shutdown
    await coordinator.stop()
    await mongodb_manager.close()


app = FastAPI(
    title="AI Onboarding Agent - Web UI",
    lifespan=lifespan
)

# Static files (if needed)
# app.mount("/static", StaticFiles(directory="web/static"), name="static")


async def get_session(request: Request) -> Optional[dict]:
    """Get session from cookie."""
    session_id = request.cookies.get("session_id")
    if not session_id:
        return None
    return await auth_manager.get_session(session_id)


async def require_auth(request: Request) -> dict:
    """Require authentication, redirect if not logged in."""
    session = await get_session(request)
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return session


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Root - redirect to login or dashboard."""
    session = await get_session(request)
    if session:
        return RedirectResponse(url="/dashboard")
    return RedirectResponse(url="/login")


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Login page."""
    session = await get_session(request)
    if session:
        return RedirectResponse(url="/dashboard")
    return templates.TemplateResponse("login.html", {"request": request})


@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    """Handle login."""
    try:
        user = await auth_manager.verify_user(username, password)
        if not user:
            return templates.TemplateResponse(
                "login.html",
                {"request": request, "error": "Invalid username or password"}
            )
        
        session_id = await auth_manager.create_session(user["user_id"], user["username"])
        
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(key="session_id", value=session_id, httponly=True, max_age=86400)
        return response
    except Exception as e:
        error_msg = str(e)
        if "MongoDB not connected" in error_msg:
            error_msg = "MongoDB not configured. Please set MONGODB_URI in .env file. See CREDENTIALS_SIMPLE.md for setup."
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": error_msg}
        )


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """Registration page."""
    session = await get_session(request)
    if session:
        return RedirectResponse(url="/dashboard")
    return templates.TemplateResponse("register.html", {"request": request})


@app.post("/register")
async def register(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    """Handle registration."""
    try:
        success = await auth_manager.create_user(username, email, password)
        if not success:
            return templates.TemplateResponse(
                "register.html",
                {"request": request, "error": "Username or email already exists"}
            )
        
        # Auto-login after registration
        user = await auth_manager.verify_user(username, password)
        session_id = await auth_manager.create_session(user["user_id"], user["username"])
        
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(key="session_id", value=session_id, httponly=True, max_age=86400)
        return response
    except Exception as e:
        error_msg = str(e)
        if "MongoDB not connected" in error_msg:
            error_msg = "MongoDB not configured. Please set MONGODB_URI in .env file. See CREDENTIALS_SIMPLE.md for setup."
        return templates.TemplateResponse(
            "register.html",
            {"request": request, "error": error_msg}
        )


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, session: dict = Depends(require_auth)):
    """Dashboard page."""
    session_id = request.cookies.get("session_id")
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "user": {"username": session["username"], "user_id": session["user_id"]},
            "session_id": session_id
        }
    )


@app.post("/api/answer")
async def api_answer(request: Request, session: dict = Depends(require_auth)):
    """API endpoint to answer questions (user-specific)."""
    from fastapi.responses import StreamingResponse
    import json
    
    # Handle both JSON (from axios) and form data
    content_type = request.headers.get("content-type", "")
    
    if "application/json" in content_type:
        data = await request.json()
        question_text = data.get("question")
        stream = data.get("stream", False)
    else:
        form_data = await request.form()
        question_text = form_data.get("question")
        stream = False
    
    if not question_text:
        return JSONResponse({"error": "Question is required"}, status_code=400)
    
    user_id = session["user_id"]
    
    # If streaming requested, use SSE
    if stream:
        async def generate():
            status_updates = []
            
            def status_callback(text: str):
                status_updates.append(text)
                yield f"data: {json.dumps({'type': 'status', 'text': text})}\n\n"
            
            try:
                # Execute workflow with status callbacks
                result = await coordinator.execute_workflow(
                    "answer_question",
                    {
                        "question": question_text,
                        "user_id": user_id,
                        "status_callback": status_callback
                    }
                )
                
                # Send final result
                yield f"data: {json.dumps({'type': 'result', 'data': result})}\n\n"
            except Exception as e:
                yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
        
        return StreamingResponse(generate(), media_type="text/event-stream")
    
    # Non-streaming: collect status updates and return all at once
    status_updates = []
    
    def status_callback(text: str):
        status_updates.append(text)
    
    try:
        # Execute workflow with user context
        result = await coordinator.execute_workflow(
            "answer_question",
            {
                "question": question_text,
                "user_id": user_id,
                "status_callback": status_callback
            }
        )
        
        # Add status updates to result
        result["status_updates"] = status_updates
        
        return JSONResponse(result)
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"Error in api_answer: {e}")
        print(error_trace)
        return JSONResponse({
            "status": "error",
            "error": str(e),
            "status_updates": status_updates
        }, status_code=500)


@app.get("/api/logs")
async def get_logs(request: Request, session: dict = Depends(require_auth), lines: int = 100):
    """Get recent logs for debugging."""
    try:
        with open("/tmp/web_ui.log", "r") as f:
            all_lines = f.readlines()
            recent_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
            return JSONResponse({
                "logs": "".join(recent_lines),
                "total_lines": len(all_lines)
            })
    except FileNotFoundError:
        return JSONResponse({"logs": "Log file not found", "total_lines": 0})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/logs", response_class=HTMLResponse)
async def logs_page(request: Request, session: dict = Depends(require_auth)):
    """Logs viewer page."""
    return templates.TemplateResponse("logs.html", {
        "request": request,
        "user": {"username": session.get("username")}
    })


@app.get("/logout")
async def logout(request: Request):
    """Handle logout."""
    session_id = request.cookies.get("session_id")
    if session_id:
        await auth_manager.delete_session(session_id)
    
    response = RedirectResponse(url="/login")
    response.delete_cookie("session_id")
    return response


if __name__ == "__main__":
    uvicorn.run("web.server:app", host="0.0.0.0", port=8000, reload=True)

