import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    ConflictError,
    DomainError,
    ForbiddenError,
    NotFoundError,
    ValidationRuleError,
)
from app.schemas.common import ErrorDetail, ErrorResponse

logger = logging.getLogger("proofloop.api")

STATUS_MAP: dict[type[DomainError], int] = {
    ValidationRuleError: status.HTTP_400_BAD_REQUEST,
    ForbiddenError: status.HTTP_403_FORBIDDEN,
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
        status_code = STATUS_MAP.get(type(exc), status.HTTP_400_BAD_REQUEST)
        logger.warning(
            "Domain error | method=%s path=%s status=%s code=%s message=%s",
            request.method,
            request.url.path,
            status_code,
            exc.code,
            exc.message,
        )
        payload = ErrorResponse(code=exc.code, message=exc.message)
        return JSONResponse(status_code=status_code, content=payload.model_dump())

    @app.exception_handler(HTTPException)
    async def handle_http_exception(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        if isinstance(exc.detail, dict):
            code = str(exc.detail.get("code", f"http_{exc.status_code}"))
            message = str(exc.detail.get("message", "Request failed."))
        else:
            code = f"http_{exc.status_code}"
            message = str(exc.detail)
        logger.warning(
            "HTTP error | method=%s path=%s status=%s code=%s",
            request.method,
            request.url.path,
            exc.status_code,
            code,
        )
        payload = ErrorResponse(code=code, message=message)
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            ErrorDetail(
                field=".".join(str(part) for part in err.get("loc", [])),
                message=err.get("msg", "Invalid value"),
            )
            for err in exc.errors()
        ]
        logger.info(
            "Validation error | method=%s path=%s field_count=%s",
            request.method,
            request.url.path,
            len(details),
        )
        payload = ErrorResponse(
            code="validation_error",
            message="Request validation failed.",
            details=details,
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=payload.model_dump(),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "Unhandled server error | method=%s path=%s error_type=%s",
            request.method,
            request.url.path,
            type(exc).__name__,
        )
        payload = ErrorResponse(
            code="internal_error",
            message="An unexpected internal error occurred.",
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=payload.model_dump(),
        )
