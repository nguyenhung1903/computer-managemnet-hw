from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from core.security import get_current_user

web_router = APIRouter()
templates = Jinja2Templates(directory="templates")

@web_router.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return RedirectResponse("/dashboard" if get_current_user(request) else "/login")

@web_router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if get_current_user(request): return RedirectResponse("/dashboard")
    return templates.TemplateResponse(request=request,name="login.html",context={"error": "Invalid credentials"})

@web_router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    user = get_current_user(request)
    if not user: return RedirectResponse("/login")
    return templates.TemplateResponse(request=request, name="dashboard.html", context={"username": user})