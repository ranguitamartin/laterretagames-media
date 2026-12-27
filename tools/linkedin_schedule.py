#!/usr/bin/env python3
"""Programa en LinkedIn (página de empresa) las filas del Excel, sin gastar tokens.

Metricool y Typefully no cubren LinkedIn, así que se hace con el navegador
(Playwright + tu Chrome con la sesión ya iniciada). Metricool/Typefully siguen
usándose aparte para IG, FB y X.

Lee:
  - calendario_publicaciones.xlsx, pestaña "Semana NN": filas con Red = LinkedIn
    y Estado = Borrador/Pendiente (Día, Fecha, Hora, Estado, Notas)
  - inbox/<semana>/posts.md: bloques ``` bajo "## tue_li", "## thu_li", ...
  - inbox/<semana>/<tue|wed|thu|sat>.png: imagen de cada día
Escribe Estado "Programado" en el Excel cuando LinkedIn lo confirma.
NUNCA pulsa "Publicar": solo "Programar".

Preparación (una vez):
  python3 -m venv .venv && .venv/bin/pip install playwright openpyxl
  (usa tu Chrome instalado; no hace falta descargar Chromium)
  .venv/bin/python tools/linkedin_schedule.py --login      # inicias sesión tú, a mano
Uso:
  .venv/bin/python tools/linkedin_schedule.py --week 2026-w53            # DRY-RUN: rellena y para antes de "Programar"
  .venv/bin/python tools/linkedin_schedule.py --week 2026-w53 --apply    # programa de verdad
Para otro proyecto: --company <id> --repo <carpeta> --excel <archivo> --posts-key-suffix li.

AVISO: los selectores de la interfaz de LinkedIn (ES/EN) no se han probado contra
la web real; si LinkedIn cambia algo, el script se detiene, guarda una captura en
.linkedin-debug/ y lo marca en el resumen sin tocar el Excel.
"""
import argparse, re, sys
from datetime import datetime
from pathlib import Path
import openpyxl
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

DAYS = {"martes": "tue", "miércoles": "wed", "miercoles": "wed", "jueves": "thu", "sábado": "sat", "sabado": "sat"}
H = 4  # fila de cabecera del Excel
C = {"dia": 1, "fecha": 2, "hora": 3, "red": 4, "estado": 8, "notas": 9}
PROFILE = Path.home() / ".cache" / "linkedin-scheduler-profile"
MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def posts_of(path):
    t = Path(path).read_text(encoding="utf-8")
    return {m.group(1): m.group(2).strip("\n") for m in re.finditer(r"^## (\w+)\n```\n(.*?)\n```", t, re.S | re.M)}


def rx(*words):  # coincide con ES o EN, sin distinguir mayúsculas
    return re.compile("|".join(words), re.I)


def schedule_one(page, text, image, when, apply, debug):
    page.get_by_role("button", name=rx("Crear publicaci", "Start a post", "Create a post")).first.click()
    editor = page.get_by_role("textbox").first
    editor.wait_for(timeout=15000)
    # comprobar autor: debe ser la página, nunca el perfil personal
    if not page.get_by_text(rx("La Terreta Games")).first.is_visible():
        raise RuntimeError("el autor no parece ser 'La Terreta Games'; se cancela")
    editor.click()
    page.keyboard.insert_text(text)  # insert_text evita pulsaciones una a una
    # la vista previa del enlace oculta la barra de medios: quitarla si aparece
    # (la tarjeta se carga a los pocos segundos; su botón se llama "Eliminar contenido multimedia")
    try:
        page.get_by_text(rx("Eliminar contenido multimedia", "Remove media")).first.click(timeout=8000)
        page.wait_for_timeout(1000)
    except PWTimeout:
        pass
    if image:
        page.get_by_role("button", name=rx(r"^Añadir contenido$", r"^Add content$", "Añadir contenido multimedia", "Add media", "Photo")).first.click()
        page.locator("input[type=file]").first.set_input_files(str(image))
        page.get_by_role("button", name=rx(r"^Siguiente$", r"^Next$", r"^Listo$", r"^Done$")).first.click()
    page.get_by_role("button", name=rx("Programar publicaci", "Schedule post", "Schedule")).first.click()
    # fecha: abrir calendario, navegar al mes y pulsar el día; hora: desplegable de 15 min
    page.get_by_label(rx("Fecha", "Date")).first.click()
    target = f"{MONTHS_ES[when.month - 1]} de {when.year}"
    for _ in range(14):
        if page.get_by_text(rx(target, when.strftime("%B %Y"))).first.is_visible():
            break
        page.get_by_role("button", name=rx("Siguiente mes", "Next month")).first.click()
    page.get_by_role("button", name=re.compile(rf"\b{when.day}\b")).first.click()
    page.get_by_label(rx("Hora", "Time")).first.click()
    page.get_by_role("option", name=rx(when.strftime("%H:%M"), when.strftime("%-I:%M %p"))).first.click()
    page.get_by_role("button", name=rx(r"^Siguiente$", r"^Next$")).first.click()
    # la cabecera debe mostrar día y hora antes de confirmar
    body = page.locator("body").inner_text()
    if f"{when.day}" not in body or when.strftime("%H:%M") not in body and when.strftime("%-I:%M") not in body:
        raise RuntimeError("la cabecera no muestra día/hora esperados; no se confirma")
    if not apply:
        page.screenshot(path=str(debug / f"dryrun-{when:%Y%m%d}.png"))
        page.mouse.move(640, 400); page.mouse.wheel(0, 2000); page.wait_for_timeout(800)  # ver la imagen al final
        page.screenshot(path=str(debug / f"dryrun-{when:%Y%m%d}-abajo.png"))
        page.keyboard.press("Escape")
        return False
    page.get_by_role("button", name=rx(r"^Programar$", r"^Schedule$")).first.click()
    page.wait_for_timeout(2500)
    return True


def main():
    global debug
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--week", help="ej. 2026-w53")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--excel", default="calendario_publicaciones.xlsx")
    ap.add_argument("--company", default="10352127", help="id de la página de empresa de LinkedIn")
    ap.add_argument("--network", default="LinkedIn", help="valor de la columna Red a procesar")
    ap.add_argument("--apply", action="store_true", help="programar de verdad (sin esto, dry-run)")
    ap.add_argument("--login", action="store_true", help="abre el navegador para iniciar sesión a mano y sale")
    a = ap.parse_args()
    repo = Path(a.repo)
    debug = repo / ".linkedin-debug"; debug.mkdir(exist_ok=True)
    url = f"https://www.linkedin.com/company/{a.company}/admin/page-posts/published/"

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(str(PROFILE), channel="chrome", headless=False, viewport={"width": 1280, "height": 900})
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        if a.login:
            page.goto("https://www.linkedin.com/login")
            input("Inicia sesión en la ventana (con tu verificación) y pulsa Enter aquí...")
            ctx.close(); return
        if not a.week:
            sys.exit("Falta --week")
        wk = int(a.week.split("-w")[1])
        wb = openpyxl.load_workbook(repo / a.excel); ws = wb[f"Semana {wk}"]
        posts = posts_of(repo / "inbox" / a.week / "posts.md")
        page.goto(url)
        if "login" in page.url or "authwall" in page.url:
            sys.exit("Sin sesión: ejecuta primero con --login")
        done, problems = 0, []
        for r in range(H + 1, ws.max_row + 1):
            g = lambda k: ws.cell(r, C[k]).value
            if str(g("red")).lower() != a.network.lower() or g("estado") not in ("Borrador", "Pendiente"):
                continue
            day = DAYS[str(g("dia")).lower()]
            when = datetime.strptime(f"{g('fecha')} {g('hora')}", "%Y-%m-%d %H:%M")
            label = f"{g('dia')} {g('fecha')} {g('hora')}"
            text = posts.get(f"{day}_li")
            img = next((x for x in (repo / "inbox" / a.week).glob(f"{day}.*") if x.suffix.lower() in (".png", ".jpg", ".jpeg")), None)
            if not text:
                problems.append(f"{label}: no hay bloque {day}_li"); continue
            if when <= datetime.now():
                problems.append(f"{label}: la hora ya pasó"); continue
            try:
                page.goto(url)
                ok = schedule_one(page, text, img, when, a.apply, debug)
                print(("PROGRAMADO " if ok else "DRY-RUN OK ") + label)
                if ok:
                    ws.cell(r, C["estado"]).value = "Programado"
                    ws.cell(r, C["notas"]).value = "LinkedIn (página de empresa), script"
                    done += 1
            except Exception as e:
                page.screenshot(path=str(debug / f"error-{when:%Y%m%d}.png"))
                problems.append(f"{label}: {e} (captura en {debug})")
        if a.apply and done:
            (repo / a.excel).with_suffix(".bak.xlsx").write_bytes((repo / a.excel).read_bytes())
            wb.save(repo / a.excel)
        print(f"\nProgramadas: {done}")
        print("Verifica en 'Ver publicaciones programadas' de la página.")
        for pr in problems: print(" -", pr)
        ctx.close()
        sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
