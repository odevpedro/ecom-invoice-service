import os
import jwt
from fastapi import Request
from fastapi.responses import JSONResponse

JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = "HS256"

async def verify_token(request: Request, call_next):
    if request.url.path in ("/docs", "/redoc", "/openapi.json", "/health", "/live", "/ready"):
        return await call_next(request)

    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return JSONResponse(status_code=401, content={
            "data": None,
            "error": {"code": "UNAUTHORIZED", "message": "Missing or invalid Authorization header", "details": {}},
            "meta": {"requestId": request.headers.get("x-request-id", "unknown")}
        })

    token = auth.split(" ", 1)[1]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        request.state.user_id = payload.get("sub")
    except jwt.ExpiredSignatureError:
        return JSONResponse(status_code=401, content={
            "data": None,
            "error": {"code": "TOKEN_EXPIRED", "message": "Token has expired", "details": {}},
            "meta": {"requestId": request.headers.get("x-request-id", "unknown")}
        })
    except jwt.InvalidTokenError:
        return JSONResponse(status_code=401, content={
            "data": None,
            "error": {"code": "INVALID_TOKEN", "message": "Invalid token", "details": {}},
            "meta": {"requestId": request.headers.get("x-request-id", "unknown")}
        })

    return await call_next(request)
