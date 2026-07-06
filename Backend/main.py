from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import Settings, settings
from app.auth.domain.entities import User
from app.events.domain.entities import Event, EventZone, PricingTier
from app.tickets.domain.entities import Ticket
from app.payments.domain.entities import PaymentIntent
from app.payments.presentation.routes import router as payments_router
from shared.database.connection import Base, engine
from shared.security.rate_limit import limiter


def create_app(app_settings: Settings) -> FastAPI:
    app = FastAPI(
        title="SafeTicket Enterprise API",
        description="API Gateway y Core Services para la plataforma SafeTicket",
        version="1.0.0",
        docs_url=None if app_settings.is_production else "/docs",
        redoc_url=None if app_settings.is_production else "/redoc",
        openapi_url=None if app_settings.is_production else "/openapi.json"
    )

    app.state.limiter = limiter
    app.add_exception_handler(
        RateLimitExceeded,
        _rate_limit_exceeded_handler
    )

    @app.on_event("startup")
    def startup_event():
        Base.metadata.create_all(bind=engine)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=True,
        allow_methods=[
            "GET",
            "POST",
            "PUT",
            "PATCH",
            "DELETE",
            "OPTIONS"
        ],
        allow_headers=[
            "Authorization",
            "Content-Type"
        ],
        max_age=600
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=()"
        )

        if app_settings.is_production:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )

        return response

    @app.get("/health", tags=["Health Check"])
    def health_check():
        return {
            "status": "OK",
            "message": "El motor de SafeTicket está en línea."
        }

    from app.auth.presentation.routes import router as auth_router
    app.include_router(
        auth_router,
        prefix="/api/v1/auth",
        tags=["Autenticación"]
    )

    from app.events.presentation.routes import router as events_router
    app.include_router(
        events_router,
        prefix="/api/v1/events",
        tags=["Eventos"]
    )

    from app.tickets.presentation.routes import router as tickets_router
    app.include_router(
        tickets_router,
        prefix="/api/v1/tickets",
        tags=["Tickets"]
    )

    app.include_router(
        payments_router,
        prefix="/api/v1/payments",
        tags=["SafeTicket Pay"]
    )

    from app.admin.presentation.routes import router as admin_router
    app.include_router(
        admin_router,
        prefix="/api/v1/admin",
        tags=["Administración"]
    )

    return app


app = create_app(settings)