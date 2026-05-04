from __future__ import annotations

import traceback

from fastapi import FastAPI, Query, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import EmailStr

from .db import (
    Database,
    DatabaseConnectionError,
    DatabaseInsertError,
    DatabaseReadError,
    DatabaseUpdateError,
    PerevalRepository,
)
from .schemas import PerevalIn, PerevalOut, SubmitDataResponse, UpdatePerevalResponse


app = FastAPI(
    title="Pereval API",
    version="1.2.0",
    description=(
        "REST API для отправки, просмотра и редактирования данных о горных "
        "перевалах ФСТР. Swagger-документация доступна по адресу /docs."
    ),
)

database = Database()
repository = PerevalRepository(database)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    errors: list[str] = []
    for error in exc.errors():
        location = ".".join(str(item) for item in error["loc"] if item != "body")
        errors.append(f"{location}: {error['msg']}")

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "status": 400,
            "message": "; ".join(errors) or "Bad Request",
            "id": None,
        },
    )


@app.post("/submitData", response_model=SubmitDataResponse, tags=["submitData"])
def submit_data(payload: PerevalIn):
    try:
        inserted_id = repository.add_pereval(payload)
        return {"status": 200, "message": None, "id": inserted_id}
    except DatabaseConnectionError as exc:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": 500, "message": str(exc), "id": None},
        )
    except DatabaseInsertError as exc:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": 500, "message": str(exc), "id": None},
        )
    except Exception as exc:
        traceback.print_exc()
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "status": 500,
                "message": f"Внутренняя ошибка сервера: {exc}",
                "id": None,
            },
        )


@app.get("/submitData/{pereval_id}", response_model=PerevalOut, tags=["submitData"])
def get_submit_data_by_id(pereval_id: int):
    try:
        pereval = repository.get_pereval_by_id(pereval_id)
        if pereval is None:
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={"status": 404, "message": "Запись не найдена", "id": pereval_id},
            )
        return pereval
    except DatabaseConnectionError as exc:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": 500, "message": str(exc), "id": None},
        )
    except DatabaseReadError as exc:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": 500, "message": str(exc), "id": None},
        )


@app.patch("/submitData/{pereval_id}", response_model=UpdatePerevalResponse, tags=["submitData"])
def patch_submit_data(pereval_id: int, payload: PerevalIn):
    try:
        state, message = repository.update_pereval(pereval_id, payload)
        return {"state": state, "message": message}
    except DatabaseConnectionError as exc:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"state": 0, "message": str(exc)},
        )
    except DatabaseUpdateError as exc:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"state": 0, "message": str(exc)},
        )


@app.get("/submitData", response_model=list[PerevalOut], tags=["submitData"])
@app.get("/submitData/", response_model=list[PerevalOut], tags=["submitData"])
def get_submit_data_by_user_email(user__email: EmailStr = Query(...)):
    try:
        return repository.get_perevals_by_user_email(str(user__email))
    except DatabaseConnectionError as exc:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": 500, "message": str(exc), "id": None},
        )
    except DatabaseReadError as exc:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": 500, "message": str(exc), "id": None},
        )
