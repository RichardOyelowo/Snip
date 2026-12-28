from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware
from starlette.middleware.sessions import SessionMiddleware
from sqladmin.authentication import AuthenticationBackend
from fastapi import FastAPI, Depends, Request
from app.routers import router, admin_router
from fastapi.staticfiles import StaticFiles
from app.templates_config import templates
from sqladmin import Admin, ModelView
from app.utils import verify_header
from app.models import Link, Click
from app.database import engine
import os
import secrets


app = FastAPI()
app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SECRET_KEY"))

app.mount("/assets", StaticFiles(directory="app/static"), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.scheme == "https":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


# Admin Dashboard
class LinkAdmin(ModelView, model=Link):
    column_list = [Link.id, Link.original_url, Link.short_code, Link.click_count, Link.created_at]

class ClickAdmin(ModelView, model=Click):
    column_list = [Click.id, Click.link_id, Click.created_at]

class AdminAuth(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        username = form.get("username")
        password = form.get("password")

        admin_password = os.getenv("ADMIN_PASSWORD")

        if not admin_password or not isinstance(password, str):
            return False
        if username == "admin" and secrets.compare_digest(password.encode(), admin_password.encode()):
            request.session["token"] = "authenticated"
            return True
        return False


    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True


    async def authenticate(self, request: Request) -> bool:
        return request.session.get("token") == "authenticated"


authentication_backend = AdminAuth(secret_key=os.getenv("SECRET_KEY"))
admin = Admin(app, engine, authentication_backend=authentication_backend)

admin.add_view(LinkAdmin)
admin.add_view(ClickAdmin)


# Routes
app.include_router(admin_router, dependencies=[Depends(verify_header)])
app.include_router(router)

@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")
