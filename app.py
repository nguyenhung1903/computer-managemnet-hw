from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.staticfiles import StaticFiles
from routers.api.v1.router import router
from routers.web import web_router, http_exception_handler
from core.database import init_db
from starlette.exceptions import HTTPException as StarletteHTTPException
from configs import envParams, verParams
from services.socket_service import start_socket_server, stop_socket_server

@asynccontextmanager
async def lifespan(app: FastAPI):
    await start_socket_server()
    yield
    await stop_socket_server()

init_db()
app = FastAPI(
    title=verParams.TITLE, 
    version=verParams.VERSION,
    docs_url=None if envParams.ENV == "production" else "/docs",
    redoc_url=None if envParams.ENV == "production" else "/redoc",
    openapi_url=None if envParams.ENV == "production" else "/openapi.json",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=envParams.APP.STATIC_DIR), name="static")
app.include_router(router, prefix="/api/v1")
app.include_router(web_router)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host=envParams.APP.HOST, 
        port=envParams.APP.PORT,
        proxy_headers=True,
        reload=envParams.APP.DEBUG,
    )