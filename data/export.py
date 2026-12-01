from getpass import getpass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import NAMESPACE_URL, uuid5
import json

from openpyxl import load_workbook


# Ajusta estos valores para tu entorno.
SEND = True
ORIGIN = "http://localhost:3001"
BASE_PATH = ""  # Usa "/eventos" si tu servidor local está configurado con ese basePath.
EXCEL_FILE = Path(__file__).with_name("2510230224_reporte.xlsm")
STUDENT_TYPE = "ESTUDIANTE"
OBSERVATION = "Registro importado desde el Excel de asistencia"


EVENT_ID = "7f47a63d-8243-4e6d-bfba-700e1da07001"
METHOD = "MANUAL"
OBSERVATION = "Firma manual"


def api_request(method, path, cookie=None, payload=None):
    url = f"{ORIGIN}{BASE_PATH}{path}"
    headers = {"Accept": "application/json"}

    if cookie:
        headers["Cookie"] = f"session={cookie}"

    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        headers["Origin"] = ORIGIN
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    request = Request(url, data=data, headers=headers, method=method)

    try:
        with urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
            return response.status, json.loads(body) if body else {}
    except HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            detail = json.loads(body)
        except json.JSONDecodeError:
            detail = {"error": body or str(error)}
        return error.code, detail
    except URLError as error:
        raise RuntimeError(f"No se pudo conectar con {url}: {error.reason}") from error


def text(value):
    return "" if value is None else str(value).strip()


def student_code(value):
    if value is None:
        return ""
    if isinstance(value, int):
        return str(value).zfill(10)
    if isinstance(value, float) and value.is_integer():
        return str(int(value)).zfill(10)
    return str(value).strip()


def main():
    if not EXCEL_FILE.exists():
        raise SystemExit(f"No se encontró el Excel: {EXCEL_FILE}")

    workbook = load_workbook(EXCEL_FILE, read_only=True, data_only=True, keep_vba=True)
    sheet = workbook.active

    marked = []
    errors = []

    # A: identificación, B: apellidos, C: nombres, D: correo, L: marca X.
    for row_number in range(2, sheet.max_row + 1):
        marker = text(sheet.cell(row=row_number, column=7).value).upper()
        if marker != "X":
            continue

        code = student_code(sheet.cell(row=row_number, column=1).value)
        surnames = text(sheet.cell(row=row_number, column=2).value)
        names = text(sheet.cell(row=row_number, column=3).value)
        email = text(sheet.cell(row=row_number, column=5).value).lower()

        student_name = f"{surnames} {names}".strip()

        missing = [
            label
            for label, value in (
                ("identificación", code),
                ("apellidos/nombres", student_name),
                ("correo", email),
            )
            if not value
        ]

        if missing:
            errors.append((row_number, "Faltan " + ", ".join(missing)))
            continue

        marked.append({
            "row": row_number,
            "student": {
                "code": code,
                "name": student_name,
                "email": email,
                "type": STUDENT_TYPE,
            },
        })

    workbook.close()

    print(f"Filas con X en columna L: {len(marked) + len(errors)}")
    print(f"Registros listos: {len(marked)}")
    print(f"Filas con datos incompletos: {len(errors)}")

    marked_count = len(marked) + len(errors)

    for row_number, message in errors:
        print(f"ERROR fila {row_number}: {message}")

    if not SEND:
        print("\nSIMULACIÓN: no se enviaron registros.")
        for record in marked:
            student = record["student"]
            print(
                f"Fila {record['row']}: {student['code']} | "
                f"{student['name']} | {student['email']} | {student['type']}"
            )
        print(f"\nResumen: seleccionados={len(marked)}, enviados=0, errores={len(errors)}")
        return

    if len(OBSERVATION.strip()) < 5:
        raise SystemExit("OBSERVATION debe tener al menos 5 caracteres.")

    if METHOD != "MANUAL":
        raise SystemExit("Este script de importación requiere METHOD='MANUAL'.")

    if not EVENT_ID:
        raise SystemExit("Configura EVENT_ID antes de continuar.")

    cookie = getpass("Cookie de sesión 'session' del usuario autorizado: ").strip()
    if not cookie:
        raise SystemExit("No se ingresó la cookie de sesión.")

    status, me = api_request("GET", "/api/me", cookie=cookie)
    if status != 200:
        raise SystemExit(f"Sesión no válida. HTTP {status}: {me}")

    sent = 0
    cont= 0 
    for record in marked:
        if cont == 100000:
            break

        row_number = record["row"]
        student = record["student"]

        request_id = str(uuid5(
            NAMESPACE_URL,
            f"{EXCEL_FILE.name}:{sheet.title}:{row_number}:{EVENT_ID}",
        ))

        payload = {
            "event_id": EVENT_ID,
            "request_id": request_id,
            "method": METHOD,
            "student": student,
            "observation": OBSERVATION,
        }

        try:
            status, result = api_request(
                "POST",
                "/api/deliver",
                cookie=cookie,
                payload=payload,
            )

            if status == 200 and result.get("id"):
                sent += 1
                print(f"OK fila {row_number}: {student['code']} — entrega {result['id']}")
            else:
                message = result.get("error", str(result))
                errors.append((row_number, f"HTTP {status}: {message}"))
                print(f"ERROR fila {row_number}: HTTP {status}: {message}")

        except Exception as error:
            errors.append((row_number, str(error)))
            print(f"ERROR fila {row_number}: {error}")
        cont +=1
    print("\nResumen final")
    print(f"Filas marcadas con X: {marked_count}")
    print(f"Envíos confirmados: {sent}")
    print(f"Errores: {len(errors)}")


if __name__ == "__main__":
    main()