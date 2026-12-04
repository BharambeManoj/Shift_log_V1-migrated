"""FastAPI Application Entry Point

Implements application factory, CORS policies, global error handling,
security headers, and health status endpoint.
"""
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from .config import BASE_DIR, settings
from .database.connection import get_db_connection
from .database.init_db import init_database
from .api.routes_auth import router as auth_router
from .api.routes_departments import router as departments_router
from .api.routes_shifts import router as shifts_router
from .api.routes_shift_logs import router as shift_logs_router
from .api.routes_admin import router as admin_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for application startup and shutdown."""
    # Ensure database schema is initialized and migrations applied
    try:
        init_database()
    except Exception as e:
        print(f"[STARTUP WARNING] Database initialization: {e}")
    yield


app = FastAPI(
    title="Secure Shift Logbook Management API",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)

# Mount Routers
app.include_router(auth_router)
app.include_router(departments_router)
app.include_router(shifts_router)
app.include_router(shift_logs_router)
app.include_router(admin_router)

# CORS Middleware (Explicit origins with credentials support)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Requested-With"],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    """Attaches standard security headers to all HTTP responses."""
    start_time = time.perf_counter()
    response = await call_next(request)
    process_time = time.perf_counter() - start_time
    
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Process-Time-Sec"] = f"{process_time:.4f}"
    return response


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handles validation errors with clean HTTP 400 responses and descriptive messages."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Prevents leaking raw database exceptions or internal stack traces to clients."""
    # Log securely on the server
    print(f"[SERVER ERROR] {request.method} {request.url.path}: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": "An internal server error occurred. Please contact the administrator.",
            "code": "INTERNAL_SERVER_ERROR",
        },
    )


@app.get("/api/health", tags=["System"])
async def health_check():
    """System health check endpoint verifying database reachability."""
    db_status = "healthy"
    try:
        with get_db_connection() as conn:
            conn.execute("SELECT 1;")
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    return {
        "status": "online" if "unhealthy" not in db_status else "degraded",
        "service": "shift-logbook-api",
        "version": "1.0.0",
        "database": db_status,
        "environment": settings.ENVIRONMENT,
    }


# ==============================================================================
# Production SPA Frontend Static Files & Client-Side Route Fallback
# ==============================================================================
FRONTEND_DIST_DIR = BASE_DIR / "frontend" / "dist"
FRONTEND_ASSETS_DIR = FRONTEND_DIST_DIR / "assets"

if FRONTEND_DIST_DIR.exists():
    if FRONTEND_ASSETS_DIR.exists():
        app.mount("/assets", StaticFiles(directory=str(FRONTEND_ASSETS_DIR)), name="assets")

    @app.get("/bosch-logo.svg", include_in_schema=False)
    async def serve_bosch_logo():
        logo_path = FRONTEND_DIST_DIR / "bosch-logo.svg"
        if logo_path.is_file():
            return FileResponse(str(logo_path), media_type="image/svg+xml")
        return JSONResponse(status_code=404, content={"detail": "Logo not found"})

    @app.get("/bosch-supergraphic.png", include_in_schema=False)
    async def serve_bosch_supergraphic():
        img_path = FRONTEND_DIST_DIR / "bosch-supergraphic.png"
        if img_path.is_file():
            return FileResponse(str(img_path), media_type="image/png")
        return JSONResponse(status_code=404, content={"detail": "Image not found"})

    @app.get("/manifest.webmanifest", include_in_schema=False)
    async def serve_pwa_manifest():
        manifest_path = FRONTEND_DIST_DIR / "manifest.webmanifest"
        if manifest_path.is_file():
            return FileResponse(
                str(manifest_path),
                media_type="application/manifest+json",
                headers={"Cache-Control": "no-cache"},
            )
        return JSONResponse(status_code=404, content={"detail": "Manifest not found"})

    @app.get("/pwa-192x192.png", include_in_schema=False)
    async def serve_pwa_icon_192():
        icon_path = FRONTEND_DIST_DIR / "pwa-192x192.png"
        if icon_path.is_file():
            return FileResponse(str(icon_path), media_type="image/png", headers={"Cache-Control": "no-cache"})
        return JSONResponse(status_code=404, content={"detail": "PWA icon not found"})

    @app.get("/pwa-512x512.png", include_in_schema=False)
    async def serve_pwa_icon_512():
        icon_path = FRONTEND_DIST_DIR / "pwa-512x512.png"
        if icon_path.is_file():
            return FileResponse(str(icon_path), media_type="image/png", headers={"Cache-Control": "no-cache"})
        return JSONResponse(status_code=404, content={"detail": "PWA icon not found"})

    @app.get("/sw.js", include_in_schema=False)
    async def serve_service_worker():
        sw_path = FRONTEND_DIST_DIR / "sw.js"
        if sw_path.is_file():
            return FileResponse(
                str(sw_path),
                media_type="application/javascript",
                headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"},
            )
        return JSONResponse(status_code=404, content={"detail": "Service worker not found"})

    @app.get("/boschtab_logo.png", include_in_schema=False)
    @app.get("/favicon.svg", include_in_schema=False)
    @app.get("/favicon.ico", include_in_schema=False)
    async def serve_favicon():
        tab_logo_path = FRONTEND_DIST_DIR / "boschtab_logo.png"
        if tab_logo_path.is_file():
            return FileResponse(str(tab_logo_path), media_type="image/png")
        favicon_path = FRONTEND_DIST_DIR / "favicon.svg"
        if favicon_path.is_file():
            return FileResponse(str(favicon_path), media_type="image/svg+xml")
        logo_path = FRONTEND_DIST_DIR / "bosch-logo.svg"
        if logo_path.is_file():
            return FileResponse(str(logo_path), media_type="image/svg+xml")
        return JSONResponse(status_code=404, content={"detail": "Favicon not found"})

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa_frontend(full_path: str):
        """Single-Page Application (SPA) catch-all fallback route.
        
        Serves specific static assets if present, otherwise returns index.html
        for client-side routing (/login, /supervisor, /admin, etc.).
        Does not intercept API routes (/api/*) or API docs (/docs, /redoc).
        """
        # Never route /api requests to index.html
        if full_path.startswith("api/") or full_path == "api":
            return JSONResponse(status_code=404, content={"detail": f"API endpoint /{full_path} not found"})

        # Check if the requested path is an existing static file in dist
        file_path = FRONTEND_DIST_DIR / full_path
        if full_path and file_path.is_file():
            return FileResponse(str(file_path))

        # SPA fallback: return index.html for React Router
        index_html = FRONTEND_DIST_DIR / "index.html"
        if index_html.is_file():
            return FileResponse(
                str(index_html),
                media_type="text/html",
                headers={"Cache-Control": "no-cache"},
            )

        return JSONResponse(
            status_code=404,
            content={"detail": "Frontend distribution files not found. Please build frontend first."},
        )

