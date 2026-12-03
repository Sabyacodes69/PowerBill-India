
"""
=========================================================
POWERBILL INDIA
Main FastAPI Application

File: backend/main.py

Purpose:
- Central API application
- Health check
- API routing
- CORS configuration
- Global error handling
- Application lifecycle
- API documentation

IMPORTANT:
This is the backend application entry point.
Live BBPS bill fetching and Razorpay payment processing
must be implemented in their respective service modules.
=========================================================
"""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
import logging
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException


# ========================================================
# 1. APPLICATION CONFIGURATION
# ========================================================

APP_NAME = "PowerBill India"

APP_VERSION = "1.0.0"

APP_DESCRIPTION = """
PowerBill India is an electricity billing platform
designed to support electricity bill calculation,
DISCOM management, tariff management, bill fetching
and secure online payments.

Initial development focus:
- Odisha electricity consumers
- Tata Power Odisha DISCOMs
- National expansion across India
"""

ENVIRONMENT = os.getenv("APP_ENV", "development")

DEBUG = ENVIRONMENT == "development"


# ========================================================
# 2. LOGGING
# ========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

logger = logging.getLogger("powerbill-india")


# ========================================================
# 3. APPLICATION LIFECYCLE
# ========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting PowerBill India API")

    # Database connectivity and migrations will be
    # configured after database.py is implemented.

    app.state.started_at = datetime.now(timezone.utc)

    yield

    logger.info("Shutting down PowerBill India API")


# ========================================================
# 4. CREATE FASTAPI APPLICATION
# ========================================================

app = FastAPI(
    title=APP_NAME,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    debug=DEBUG,
    lifespan=lifespan,
    docs_url="/docs" if DEBUG else None,
    redoc_url="/redoc" if DEBUG else None,
    openapi_url="/openapi.json" if DEBUG else None,
)


# ========================================================
# 5. CORS CONFIGURATION
# ========================================================

# Configure exact frontend origins in .env.
# Never use wildcard origins with credentialed requests
# in a production deployment.

frontend_origins = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5500,http://127.0.0.1:5500"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


# ========================================================
# 6. API ROOT
# ========================================================

@app.get("/", tags=["General"])
async def root():

    return {
        "success": True,
        "application": APP_NAME,
        "version": APP_VERSION,
        "message": "Welcome to PowerBill India API",
        "environment": ENVIRONMENT,
        "documentation": "/docs" if DEBUG else None,
    }


# ========================================================
# 7. HEALTH CHECK
# ========================================================

@app.get("/health", tags=["System"])
async def health_check():

    return {
        "success": True,
        "status": "healthy",
        "application": APP_NAME,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ========================================================
# 8. API STATUS
# ========================================================

@app.get("/api/status", tags=["System"])
async def api_status():

    return {
        "success": True,
        "api": "online",
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "services": {
            "calculator": "not_connected",
            "database": "not_configured",
            "bbps": "not_configured",
            "razorpay": "not_configured",
        }
    }


# ========================================================
# 9. GLOBAL HTTP EXCEPTION HANDLER
# ========================================================

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException
):

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": str(exc.detail),
        },
        headers=exc.headers,
    )


# ========================================================
# 10. VALIDATION EXCEPTION HANDLER
# ========================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": "Request validation failed.",
            "errors": exc.errors(),
        },
    )


# ========================================================
# 11. GENERAL EXCEPTION HANDLER
# ========================================================

@app.exception_handler(Exception)
async def general_exception_handler(
    request: Request,
    exc: Exception
):

    logger.exception(
        "Unexpected error while processing %s",
        request.url.path
    )

    message = (
        str(exc)
        if DEBUG
        else "An unexpected server error occurred."
    )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": message,
        },
    )


# ========================================================
# 12. ROUTER REGISTRATION
# ========================================================

# Import routers only after their respective files
# have been created.
#
# Expected structure:
#
# backend/
#   routers/
#       states.py
#       discoms.py
#       tariffs.py
#       calculator.py
#       bills.py
#       payments.py
#       admin.py
#
# Example:
#
# from routers.states import router as states_router
# app.include_router(states_router, prefix="/api/states")
#
# from routers.discoms import router as discoms_router
# app.include_router(discoms_router, prefix="/api/discoms")
#
# from routers.tariffs import router as tariffs_router
# app.include_router(tariffs_router, prefix="/api/tariffs")
#
# from routers.calculator import router as calculator_router
# app.include_router(calculator_router, prefix="/api/calculator")
#
# from routers.bills import router as bills_router
# app.include_router(bills_router, prefix="/api/bills")
#
# from routers.payments import router as payments_router
# app.include_router(payments_router, prefix="/api/payments")
#
# from routers.admin import router as admin_router
# app.include_router(admin_router, prefix="/api/admin")
#
# Do not uncomment imports until the corresponding
# router modules and their dependencies exist.


# ========================================================
# 13. APPLICATION STARTUP MESSAGE
# ========================================================

@app.on_event("startup")
async def startup_message():

    logger.info("---------------------------------------")
    logger.info("POWERBILL INDIA API STARTED")
    logger.info("Environment: %s", ENVIRONMENT)
    logger.info("Version: %s", APP_VERSION)
    logger.info("---------------------------------------")


# ========================================================
# 14. APPLICATION ENTRY POINT
# ========================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
        reload=DEBUG,
    )
