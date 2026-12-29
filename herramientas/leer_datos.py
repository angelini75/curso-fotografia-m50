#!/usr/bin/env python3
"""Lee los datos de toma (EXIF) de las fotos JPG de una carpeta y los muestra en una tabla.

Uso:
    python herramientas/leer_datos.py fotos/ejercicio-01
    python herramientas/leer_datos.py fotos/ejercicio-01 --csv

Necesita Pillow:  pip install pillow
No modifica ni mueve ninguna foto.
"""
import sys
from pathlib import Path

try:
    from PIL import Image, ExifTags
except ImportError:
    sys.exit("Falta Pillow. Instalalo con:  pip install pillow")

MODOS = {0: "sin dato", 1: "M", 2: "P", 3: "Av", 4: "Tv", 5: "creativo", 6: "accion", 7: "retrato", 8: "paisaje"}
MEDICION = {1: "promedio", 2: "ponderada al centro", 3: "puntual", 5: "evaluativa", 6: "parcial"}
BLANCOS = {0: "auto", 1: "manual"}


def decimal(valor):
    if isinstance(valor, tuple) and len(valor) == 2:
        return valor[0] / valor[1]
    return float(valor)


def velocidad(valor):
    if valor is None:
        return ""
    v = decimal(valor)
    if v <= 0:
        return ""
    if v >= 1:
        return f"{v:g} s"
    return f"1/{round(1 / v)} s"


def numero(valor, formato="{:g}"):
    try:
        return formato.format(decimal(valor))
    except (TypeError, ValueError, ZeroDivisionError):
        return ""


def leer(ruta):
    with Image.open(ruta) as imagen:
        exif = imagen.getexif()
        detalle = exif.get_ifd(ExifTags.IFD.Exif)
        ancho, alto = imagen.size
    comp = detalle.get(ExifTags.Base.ExposureBiasValue)
    return {
        "archivo": ruta.name,
        "fecha": str(detalle.get(ExifTags.Base.DateTimeOriginal, "")),
        "lente": str(detalle.get(ExifTags.Base.LensModel, "")).strip(),
        "focal_mm": numero(detalle.get(ExifTags.Base.FocalLength)),
        "apertura": ("f/" + numero(detalle.get(ExifTags.Base.FNumber))) if detalle.get(ExifTags.Base.FNumber) else "",
        "velocidad": velocidad(detalle.get(ExifTags.Base.ExposureTime)),
        "iso": str(detalle.get(ExifTags.Base.ISOSpeedRatings, "")),
        "modo": MODOS.get(detalle.get(ExifTags.Base.ExposureProgram), ""),
        "compensacion": (numero(comp, "{:+.2g}") + " EV") if comp is not None else "",
        "medicion": MEDICION.get(detalle.get(ExifTags.Base.MeteringMode), ""),
        "blancos": BLANCOS.get(detalle.get(ExifTags.Base.WhiteBalance), ""),
        "flash": "si" if (detalle.get(ExifTags.Base.Flash) or 0) & 1 else "no",
        "tamano": f"{ancho}x{alto}",
        "camara": str(exif.get(ExifTags.Base.Model, "")).strip(),
    }


def main():
    argumentos = [a for a in sys.argv[1:] if not a.startswith("--")]
    en_csv = "--csv" in sys.argv
    if not argumentos:
        sys.exit(__doc__)
    carpeta = Path(argumentos[0])
    if not carpeta.is_dir():
        sys.exit(f"No encuentro la carpeta {carpeta}")
    fotos = sorted(p for p in carpeta.iterdir() if p.suffix.lower() in (".jpg", ".jpeg"))
    crudos = [p.name for p in carpeta.iterdir() if p.suffix.lower() in (".cr3", ".cr2")]
    if not fotos:
        aviso = " Hay archivos RAW (CR3): hace falta la copia en JPG." if crudos else ""
        print(f"No hay fotos JPG en {carpeta}.{aviso}")
        sys.exit(0)
    filas = []
    for foto in fotos:
        try:
            filas.append(leer(foto))
        except Exception as error:  # una foto rota no frena al resto
            filas.append({"archivo": foto.name, "fecha": f"no se pudo leer: {error}"})
    columnas = ["archivo", "fecha", "lente", "focal_mm", "apertura", "velocidad", "iso", "modo",
                "compensacion", "medicion", "blancos", "flash", "tamano", "camara"]
    if en_csv:
        print(",".join(columnas))
        for fila in filas:
            print(",".join(str(fila.get(c, "")).replace(",", " ") for c in columnas))
        return
    anchos = {c: max(len(c), *(len(str(f.get(c, ""))) for f in filas)) for c in columnas}
    print("  ".join(c.ljust(anchos[c]) for c in columnas))
    print("  ".join("-" * anchos[c] for c in columnas))
    for fila in filas:
        print("  ".join(str(fila.get(c, "")).ljust(anchos[c]) for c in columnas))
    print(f"\n{len(filas)} fotos.")


if __name__ == "__main__":
    main()
