from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from core.security import get_current_user
from services.auth_service import has_any_user

web_router = APIRouter()
templates = Jinja2Templates(directory="templates")

@web_router.get("/", response_class=HTMLResponse)
async def root(request: Request):
    if not has_any_user():
        return RedirectResponse("/register")
    return RedirectResponse("/dashboard" if get_current_user(request) else "/login")

@web_router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    if has_any_user():
        return RedirectResponse("/login")
    return templates.TemplateResponse(request=request, name="register.html")

@web_router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if not has_any_user():
        return RedirectResponse("/register")
    return templates.TemplateResponse(request=request, name="login.html")

@web_router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    if not has_any_user():
        return RedirectResponse("/register")
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login")
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"username": user, "active_page": "dashboard"},
    )

    
@web_router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    if not has_any_user():
        return RedirectResponse("/register")
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login")
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"username": user},
    )
    
@web_router.get("/dashboard/logs", response_class=HTMLResponse)
async def logs_page(request: Request):
    if not has_any_user():
        return RedirectResponse("/register")
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login")
    return templates.TemplateResponse(
        request=request,
        name="logs.html",
        context={"username": user, "active_page": "logs"},
    )