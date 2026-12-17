from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from routers.api.v1.router import router
from routers.web import web_router
from core.database import init_db
from configs import envParams, verParams

init_db()
app = FastAPI(
    title=verParams.TITLE, 
    version=verParams.VERSION,
    docs_url=None if envParams.ENV == "production" else "/docs",
    redoc_url=None if envParams.ENV == "production" else "/redoc",
    openapi_url=None if envParams.ENV == "production" else "/openapi.json",
)

app.mount("/static", StaticFiles(directory=envParams.APP.STATIC_DIR), name="static")
app.include_router(router, prefix="/api/v1")
app.include_router(web_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host=envParams.APP.HOST, 
        port=envParams.APP.PORT,
        proxy_headers=True,
        reload=envParams.APP.DEBUG,
    )