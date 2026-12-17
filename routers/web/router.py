from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from core.security import get_current_user
from services.auth_service import has_any_user
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.responses import JSONResponse
from configs import verParams

web_router = APIRouter()
templates = Jinja2Templates(directory="templates")
templates.env.globals["ver"] = verParams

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
    
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    path = request.url.path
    is_non_html = path == "/api" or path.startswith(
        ("/api/", "/static/", "/docs", "/redoc", "/openapi.json")
    )

    if exc.status_code == 404 and not is_non_html:
        return templates.TemplateResponse(
            request=request,
            name="404.html",
            context={"path": path, "username": get_current_user(request)},
            status_code=404,
        )

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=getattr(exc, "headers", None),
    )
    
    
### LOAD
@web_router.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return RedirectResponse("/static/favicon.png?v=20261217", status_code=302)