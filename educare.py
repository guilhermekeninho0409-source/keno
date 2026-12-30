from __future__ import annotations

import threading
from playwright.sync_api import sync_playwright
import keyring

SERVICE = "KENO_AUTOMATION_EDUCARE"
URL = "https://acad.unoesc.edu.br/academico/portal/index.jspa"
_status = {"state": "idle", "message": "Automação ainda não iniciada."}
_lock = threading.Lock()


def save_credentials(username: str, password: str) -> None:
    if not username.strip() or not password:
        raise ValueError("Informe usuário e senha.")
    keyring.set_password(SERVICE, "username", username.strip())
    keyring.set_password(SERVICE, "password", password)


def get_status() -> dict:
    with _lock:
        return dict(_status)


def set_status(state: str, message: str) -> None:
    with _lock:
        _status.update(state=state, message=message)


def run() -> None:
    username = keyring.get_password(SERVICE, "username")
    password = keyring.get_password(SERVICE, "password")
    if not username or not password:
        set_status("error", "Cadastre as credenciais do EduCare no KENO.")
        return
    try:
        set_status("running", "Abrindo o EduCare...")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            page = browser.new_page()
            page.goto(URL, wait_until="domcontentloaded", timeout=60000)
            password_field = page.locator('input[type="password"]').first
            password_field.wait_for(state="visible", timeout=30000)
            user_fields = page.locator('input:not([type="password"]):not([type="hidden"]):visible')
            if user_fields.count() < 1:
                raise RuntimeError("Campo Código ou CPF não localizado.")
            user_fields.first.fill(username)
            password_field.fill(password)
            page.get_by_text("ENTRAR", exact=True).first.click()
            page.wait_for_load_state("domcontentloaded", timeout=30000)
            page.wait_for_timeout(1500)
            set_status("running", "Selecionando Sistema Acadêmico...")
            page.get_by_text("Sistema acadêmico", exact=False).first.click()
            page.wait_for_load_state("domcontentloaded", timeout=30000)
            page.wait_for_timeout(1000)
            set_status("running", "Abrindo Cadastro → Segurança...")
            page.get_by_text("Cadastro", exact=True).first.hover()
            page.wait_for_timeout(500)
            page.get_by_text("Segurança", exact=True).first.hover()
            page.wait_for_timeout(500)
            page.get_by_text("Acesso usuário", exact=False).first.click()
            page.wait_for_load_state("domcontentloaded", timeout=30000)
            set_status("success", "Tela Acesso usuário aberta. O navegador ficará disponível para você.")
            while not page.is_closed():
                page.wait_for_timeout(1000)
    except Exception as exc:
        set_status("error", f"Falha na automação: {exc}")


def start() -> None:
    if _status["state"] == "running":
        return
    threading.Thread(target=run, daemon=True, name="KENO-EduCare").start()
