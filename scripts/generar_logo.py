# Genera el logotipo y el isotipo de la demo "Odoo-Simulador".
# Uso: python3 scripts/generar_logo.py addons/ong_marca/static
# Requiere Pillow y las fuentes Noto Serif (licencia OFL).
import sys

from PIL import Image, ImageDraw, ImageFont

AZ, VE, NA, AM, LI, TX = (0, 115, 214), (0, 197, 154), (255, 82, 26), (255, 192, 0), (190, 125, 230), (27, 27, 31)
SERIF_B = "/usr/share/fonts/noto/NotoSerif-Bold.ttf"
SERIF_R = "/usr/share/fonts/noto/NotoSerif-Regular.ttf"
NOMBRE = ("Odoo-", "Simulador")  # fino + negrita
S = 4  # se dibuja a 4x y se reduce: bordes suaves


def isotipo(d, x, y, r):
    """Cuatro círculos que se tocan: las células que forman la red."""
    for i, c in enumerate([AZ, VE, NA, AM]):
        cx, cy = x + r + (i % 2) * 2 * r, y + r + (i // 2) * 2 * r
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)


def logo(destino, color_texto=TX):
    fr = ImageFont.truetype(SERIF_R, 62 * S)
    fb = ImageFont.truetype(SERIF_B, 62 * S)
    x = 130 * S
    ancho_nombre = fr.getlength(NOMBRE[0]) + fb.getlength(NOMBRE[1])
    W, H = round((x + ancho_nombre) / S + 10) * S, 120 * S
    im = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    isotipo(d, 6 * S, 8 * S, 26 * S)
    d.text((x, 6 * S), NOMBRE[0], font=fr, fill=color_texto)
    d.text((x + fr.getlength(NOMBRE[0]), 6 * S), NOMBRE[1], font=fb, fill=color_texto)
    # píldoras de color bajo el nombre: la firma de la marca
    px, py = 132 * S, 100 * S
    for c, w in [(AZ, 40), (VE, 18), (NA, 40), (AM, 18), (LI, 40)]:
        d.rounded_rectangle([px, py - 7 * S, px + w * S, py + 7 * S], radius=7 * S, fill=c)
        px += (w + 6) * S
    im.resize((W // S * 2, H // S * 2), Image.LANCZOS).save(destino)


def icono(destino):
    W = 256 * S
    im = Image.new("RGBA", (W, W), (255, 255, 255, 255))
    isotipo(ImageDraw.Draw(im), 40 * S, 40 * S, 44 * S)
    im.resize((256, 256), Image.LANCZOS).save(destino)


if __name__ == "__main__":
    base = sys.argv[1]
    logo(f"{base}/img/logo.png")
    logo(f"{base}/img/logo_blanco.png", color_texto=(255, 255, 255))
    icono(f"{base}/description/icon.png")
    icono(f"{base}/img/isotipo.png")
