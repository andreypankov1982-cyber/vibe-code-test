from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.db import init_db
from app.repository import (
    assign_request_to_master,
    complete_request,
    create_request,
    get_all_requests,
    get_masters,
    get_requests_for_master,
    get_user_by_id,
    take_request_in_progress,
    update_request_status,
)

app = FastAPI(title="Repair Service App")

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/", response_class=HTMLResponse)
def root(request: Request):
    masters = get_masters()
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "masters": masters,
        },
    )


@app.get("/requests/new", response_class=HTMLResponse)
def new_request_form(request: Request):
    return templates.TemplateResponse(
        "request_form.html",
        {
            "request": request,
        },
    )


@app.post("/requests/new")
def create_request_handler(
    client_name: str = Form(...),
    phone: str = Form(...),
    address: str = Form(...),
    problem_text: str = Form(...),
):
    create_request(
        client_name=client_name,
        phone=phone,
        address=address,
        problem_text=problem_text,
    )

    return RedirectResponse(url="/dispatcher", status_code=303)

@app.get("/dispatcher", response_class=HTMLResponse)
def dispatcher_page(
    request: Request,
    status: str | None = None,
    message: str | None = None,
    error: str | None = None,
):
    requests_data = get_all_requests(status=status)
    masters = get_masters()

    return templates.TemplateResponse(
        "dispatcher.html",
        {
            "request": request,
            "requests": requests_data,
            "masters": masters,
            "current_status": status or "",
            "statuses": ["new", "assigned", "in_progress", "done", "canceled"],
            "message": message or "",
            "error": error or "",
        },
    )

@app.post("/dispatcher/assign")
def assign_request_handler(
    request_id: int = Form(...),
    master_id: int = Form(...),
):
    updated = assign_request_to_master(request_id=request_id, master_id=master_id)

    if not updated:
        return RedirectResponse(
            url="/dispatcher?error=Не удалось назначить мастера: заявка уже не в статусе new",
            status_code=303,
        )

    return RedirectResponse(
        url="/dispatcher?message=Мастер успешно назначен",
        status_code=303,
    )

@app.post("/dispatcher/cancel")
def cancel_request_handler(
    request_id: int = Form(...),
):
    updated = update_request_status(request_id=request_id, new_status="canceled")

    if not updated:
        return RedirectResponse(
            url="/dispatcher?error=Не удалось отменить заявку в текущем статусе",
            status_code=303,
        )

    return RedirectResponse(
        url="/dispatcher?message=Заявка успешно отменена",
        status_code=303,
    )

@app.get("/master/{master_id}", response_class=HTMLResponse)
def master_page(
    request: Request,
    master_id: int,
    message: str | None = None,
    error: str | None = None,
):
    master = get_user_by_id(master_id)

    if not master or master["role"] != "master":
        raise HTTPException(status_code=404, detail="Мастер не найден")

    requests_data = get_requests_for_master(master_id)

    return templates.TemplateResponse(
        "master.html",
        {
            "request": request,
            "master": master,
            "requests": requests_data,
            "message": message or "",
            "error": error or "",
        },
    )

@app.post("/master/{master_id}/take")
def take_request_handler(
    master_id: int,
    request_id: int = Form(...),
):
    master = get_user_by_id(master_id)

    if not master or master["role"] != "master":
        raise HTTPException(status_code=404, detail="Мастер не найден")

    updated = take_request_in_progress(request_id=request_id, master_id=master_id)

    if not updated:
        raise HTTPException(
            status_code=409,
            detail="Заявка уже взята в работу или недоступна для этого мастера",
        )

    return RedirectResponse(url=f"/master/{master_id}", status_code=303)

@app.post("/master/{master_id}/complete")
def complete_request_handler(
    master_id: int,
    request_id: int = Form(...),
):
    master = get_user_by_id(master_id)

    if not master or master["role"] != "master":
        raise HTTPException(status_code=404, detail="Мастер не найден")

    updated = complete_request(request_id=request_id, master_id=master_id)

    if not updated:
        raise HTTPException(
            status_code=400,
            detail="Нельзя завершить заявку: она не в работе у этого мастера",
        )

    return RedirectResponse(
        url=f"/master/{master_id}?message=Заявка успешно завершена",
        status_code=303,
    )