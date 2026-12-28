# tools

Scripts de la producción semanal de La Terreta Games. Los de contenido (tarjetas y Reel) llevan
textos y rutas de una semana concreta: se copian, se adaptan y se ejecutan. Los de comprobación y
LinkedIn son parametrizables.

| Script | Para qué | Parámetros |
|---|---|---|
| `linkedin_schedule.py` | Programa en LinkedIn las filas del Excel | `--week --apply --login --repo --excel --company --network` |
| `check_media.py` | Comprueba tamaño, formato y audio de las piezas | carpetas (opcional) |
| `cards_with_bg_image.py` | Tarjetas 1600x900 sobre imagen de Leonardo (referencia semana 44) | editar textos y ruta `I` |
| `reel_with_bg_video.py` | Reel 1080x1920 sobre vídeo de Leonardo (referencia semana 44) | editar `scenes` y ruta `R` |
| `cards_w53_macos.py` | Igual que la anterior, versión semana 53 para este Mac (fuente Arial) | editar textos y ruta `I` |
| `reel_w53_macos.py` | Igual que la anterior, versión semana 53 para este Mac, con tinte azul | editar escenas y rutas `V`, `OUT` |

Requisitos de los de contenido: Python 3 con Pillow y numpy, y ffmpeg. Las versiones sin `_macos`
esperan las fuentes Inter en `/usr/share/fonts/opentype/inter/`; en este Mac Inter no está y se usa Arial.

## linkedin_schedule.py

Programa publicaciones en la página de empresa de LinkedIn, que no está en Metricool ni en Typefully.
Usa Playwright con tu Chrome instalado (`channel="chrome"`), sin descargar Chromium. Nunca pulsa
«Publicar», solo «Programar». Instagram y Facebook se programan con Metricool y X con Typefully.

**Qué lee**
- `calendario_publicaciones.xlsx`, pestaña «Semana NN» (NN sale de `--week`): filas con Red igual a
  `--network` y Estado «Borrador» o «Pendiente». Columnas: Día (A), Fecha (B), Hora (C), Red (D),
  Estado (H), Notas (I); la cabecera está en la fila 4.
- `inbox/<semana>/posts.md`: bloque de código bajo `## <dia>_li` (`tue_li`, `thu_li`...).
- `inbox/<semana>/<dia>.png`: imagen del día (`tue`, `wed`, `thu`, `sat`). Si falta, publica sin imagen.

**Qué escribe**: Estado «Programado» en el Excel solo si LinkedIn lo confirma (copia previa en
`calendario_publicaciones.bak.xlsx`). Si algo falla guarda una captura en `.linkedin-debug/` y no toca el Excel.

**Parámetros**

| Parámetro | Por defecto | Significado |
|---|---|---|
| `--week` | — | Semana, p. ej. `2026-w54`. Obligatorio salvo con `--login` |
| `--apply` | desactivado | Programa de verdad. Sin él es un dry-run: rellena todo y para antes de confirmar |
| `--login` | desactivado | Abre el navegador para iniciar sesión a mano y sale |
| `--repo` | carpeta del repo | Raíz donde están `inbox/` y el Excel |
| `--excel` | `calendario_publicaciones.xlsx` | Nombre del Excel |
| `--company` | `10352127` | Id de la página de empresa de LinkedIn |
| `--network` | `LinkedIn` | Valor de la columna Red a procesar |

**Cómo funciona, paso a paso**
1. Abre `linkedin.com/company/<id>/admin/page-posts/published/` con el perfil persistente
   `~/.cache/linkedin-scheduler-profile` (ahí se guarda la sesión).
2. Pulsa «Crear publicación» y comprueba que el autor es «La Terreta Games», nunca el perfil personal.
3. Pega el texto, quita la tarjeta de vista previa del enlace (botón «Eliminar contenido multimedia»,
   tarda unos segundos en cargar) y sube la imagen con «Añadir contenido».
4. Abre «Programar publicación», elige fecha y hora, y comprueba que la página los muestra.
5. En dry-run guarda `dryrun-AAAAMMDD.png` y `dryrun-AAAAMMDD-abajo.png` (con la imagen) y cierra sin
   programar. Con `--apply` confirma y marca «Programado».

**Uso**
```bash
python3 -m venv .venv && .venv/bin/pip install playwright openpyxl   # una vez
.venv/bin/python tools/linkedin_schedule.py --login                   # una vez: inicias sesión y pulsas Enter
.venv/bin/python tools/linkedin_schedule.py --week 2026-w54           # dry-run
.venv/bin/python tools/linkedin_schedule.py --week 2026-w54 --apply   # programa
```

**Problemas conocidos**
- Si el dry-run da `authwall`, la sesión ha caducado: repite `--login`.
- Si dice «Se está abriendo en una sesión de navegador existente», queda abierta la ventana del login:
  pulsa Enter en la terminal del `--login` para cerrarla.
- Los textos de los botones son los de LinkedIn en español (con alternativas en inglés). Si LinkedIn
  los cambia, el script se detiene con captura; hay que ajustar el nombre en `schedule_one`.
- Tras `--apply`, comprobar en «Ver publicaciones programadas» de la página.
- Para otro proyecto: `--repo`, `--excel`, `--company` y `--network`, con la misma estructura de Excel y `posts.md`.

## check_media.py

```bash
python3 tools/check_media.py [carpeta ...]      # sin argumentos: todas las carpetas 20??-w??
```
Ejecútalo desde `inbox/`. Necesita `ffprobe`. Sale con código 1 si hay problemas.
- PNG: debe ser 1600x900 y pesar menos de 10 MB (límite de X).
- MP4: 1080x1920, códec h264, con audio y entre 18 y 28 s.

## cards_with_bg_image.py y cards_w53_macos.py

Generan las tarjetas 1600x900 de martes y jueves: recortan la imagen de Leonardo (`tue-bg.png`,
`thu-bg.png`) a 16:9, oscurecen el lado izquierdo con un degradado y escriben titular, etiqueta y marca.
No tienen argumentos: se edita la ruta de la semana (`I`), los textos y la fuente. Las funciones `bg()`
(recorte y degradado; `leftdark` regula cuánto oscurece), `wrap()` (ajuste de línea) y `brand()` (marca)
se reutilizan. Salida: `tue.png` y `thu.png` en la carpeta de la semana.

## reel_with_bg_video.py y reel_w53_macos.py

Generan el Reel 1080x1920 de unos 22 s con 4 escenas de texto. Se editan `scenes`, la ruta del vídeo de
fondo (`R` o `V`) y la de salida (`OUT`). Parámetros internos: `SC` (segundos por escena), `N` (número de
escenas), `FPS` y colores. El fondo se reproduce en bucle de ida y vuelta y se oscurece; el audio (pad,
pulso, whooshes y ticks) se sintetiza. La versión `_macos` recorta el centro a 9:16 si el vídeo de
Leonardo es 16:9 (1280x720; el CLI de vídeo no admite formato vertical) y lo tiñe de azul, porque el
original salía rojizo. Salida: `sat.mp4`. Comprobar después con `check_media.py`.

## Flujo semanal resumido

1. Contenido en `inbox/<semana>/posts.md` y pestaña «Semana NN» del Excel.
2. Imágenes y vídeo de fondo con Leonardo; tarjetas y Reel con los scripts de arriba; `check_media.py`.
3. Subir a GitHub solo los `png`/`mp4` y `prompts.json` (nunca `posts.md`).
4. X con Typefully, Instagram y Facebook con Metricool, LinkedIn con `linkedin_schedule.py`.
