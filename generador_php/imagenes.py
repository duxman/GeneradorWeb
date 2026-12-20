"""Imágenes de ejemplo en SVG, con los colores de la gama y un motivo acorde al sitio.

Sirven para ver la página antes de tener fotos reales. Cada motivo tiene varias versiones
(n = 1..N) que cambian el tono y la composición para que no salgan todas iguales.
"""

from __future__ import annotations

import colorsys
import re
from pathlib import Path

MOTIVOS = ("paisaje", "producto", "ciudad", "comida", "interior", "personas", "casa")
N_POR_MOTIVO = 6


def _tono_gama(css: str) -> tuple[float, float]:
    """Tono (0-360) del primario y del acento en modo claro."""
    def tono(var: str) -> float:
        m = re.search(rf"--c-{var}:\s*#([0-9a-f]{{6}})", css)
        r, g, b = (int(m.group(1)[i:i + 2], 16) / 255 for i in (0, 2, 4)) if m else (0.2, 0.3, 0.6)
        return colorsys.rgb_to_hls(r, g, b)[0] * 360
    return tono("primario"), tono("acento")


def _c(h: float, s: int, l: int) -> str:
    return f"hsl({round(h) % 360} {s}% {l}%)"


def svg(motivo: str, n: int, css_gama: str) -> str:
    p, a = _tono_gama(css_gama)
    h = p + (n - 1) * 22 * (1 if n % 2 else -1)   # variación de tono alrededor del primario
    ha = a + (n - 1) * 12
    cab = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 900" role="img" aria-label="Imagen de ejemplo">'
    defs = (f'<defs><linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{_c(h, 55, 86)}"/>'
            f'<stop offset="1" stop-color="{_c(ha, 60, 74)}"/></linearGradient>'
            f'<linearGradient id="m" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{_c(h, 40, 52)}"/>'
            f'<stop offset="1" stop-color="{_c(h, 45, 30)}"/></linearGradient></defs>')
    fondo = '<rect width="1200" height="900" fill="url(#f)"/>'
    x = 150 + (n * 137) % 600
    if motivo == "producto":
        formas = [
            f'<rect x="510" y="250" width="180" height="380" rx="60" fill="{_c(ha, 55, 48)}"/><rect x="560" y="190" width="80" height="80" rx="12" fill="{_c(ha, 40, 30)}"/><rect x="530" y="290" width="30" height="300" rx="15" fill="#fff" opacity=".25"/>',
            f'<path d="M430 330h340l-30 330H460z" fill="{_c(ha, 55, 50)}"/><path d="M510 330c0-110 180-110 180 0" fill="none" stroke="{_c(ha, 40, 30)}" stroke-width="22"/><rect x="455" y="350" width="40" height="280" fill="#fff" opacity=".2"/>',
            f'<path d="M450 360h260v200a130 130 0 0 1-260 0z" fill="{_c(ha, 50, 52)}"/><path d="M710 410c90 0 90 120 0 120" fill="none" stroke="{_c(ha, 50, 40)}" stroke-width="26"/><ellipse cx="580" cy="360" rx="130" ry="22" fill="{_c(ha, 40, 30)}"/>',
            f'<rect x="440" y="300" width="320" height="320" rx="20" fill="{_c(ha, 50, 50)}"/><path d="M440 400h320" stroke="{_c(ha, 40, 34)}" stroke-width="24"/><path d="M600 300v320" stroke="{_c(ha, 40, 34)}" stroke-width="24"/>',
        ][n % 4]
        cuerpo = (f'<ellipse cx="600" cy="700" rx="330" ry="60" fill="{_c(h, 30, 60)}" opacity=".55"/>'
                  f'<ellipse cx="600" cy="660" rx="230" ry="26" fill="{_c(h, 30, 30)}" opacity=".25"/>{formas}')
    elif motivo == "ciudad":
        edificios = "".join(
            f'<rect x="{i * 120 + (n * 17) % 40 - 20}" y="{300 + ((i * 97 + n * 53) % 260)}" width="{100 + (i * 13) % 30}" height="900" fill="{_c(h, 30, 26 + (i % 3) * 8)}"/>'
            for i in range(11))
        ventanas = "".join(
            f'<rect x="{i * 120 + 18 + (j % 2) * 40}" y="{560 + (j // 2) * 60}" width="22" height="30" fill="{_c(ha, 90, 78)}" opacity=".8"/>'
            for i in range(0, 11, 2) for j in range(4))
        cuerpo = f'<circle cx="{x + 200}" cy="200" r="80" fill="{_c(ha, 90, 90)}"/>{edificios}{ventanas}'
    elif motivo == "comida":
        cuerpo = (f'<rect width="1200" height="900" fill="{_c(ha, 35, 80)}"/>'
                  f'<circle cx="600" cy="450" r="300" fill="#fff" opacity=".95"/><circle cx="600" cy="450" r="230" fill="{_c(h, 25, 94)}"/>'
                  f'<circle cx="540" cy="420" r="90" fill="{_c(ha, 65, 50)}"/><circle cx="670" cy="400" r="70" fill="{_c(h + 120, 45, 45)}"/>'
                  f'<circle cx="620" cy="530" r="60" fill="{_c(h + 40, 70, 60)}"/><path d="M180 150v600M150 150v180M210 150v180" stroke="{_c(h, 15, 70)}" stroke-width="16" stroke-linecap="round"/>'
                  f'<path d="M1020 150c50 0 50 250 0 260v340" stroke="{_c(h, 15, 70)}" stroke-width="18" fill="none" stroke-linecap="round"/>')
    elif motivo == "interior":
        cuerpo = (f'<rect y="620" width="1200" height="280" fill="{_c(h, 30, 62)}"/>'
                  f'<rect x="{150 + n * 40}" y="140" width="300" height="360" fill="{_c(h, 60, 92)}" stroke="{_c(h, 25, 55)}" stroke-width="16"/>'
                  f'<path d="M{300 + n * 40} 140v360M{150 + n * 40} 320h300" stroke="{_c(h, 25, 55)}" stroke-width="10"/>'
                  f'<rect x="560" y="470" width="480" height="170" rx="40" fill="{_c(ha, 50, 48)}"/><rect x="590" y="400" width="420" height="120" rx="40" fill="{_c(ha, 50, 56)}"/>'
                  f'<path d="M1080 640V300" stroke="{_c(h, 20, 30)}" stroke-width="10"/><path d="M1020 300h120l-30-90h-60z" fill="{_c(ha, 80, 75)}"/>')
    elif motivo == "personas":
        gente = "".join(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{_c(h + k * 30, 35, 40 + k * 8)}"/>'
            f'<path d="M{cx - r * 1.9} 900c0-{r * 3.2} {r * 3.8}-{r * 3.2} {r * 3.8} 0" fill="{_c(ha + k * 25, 50, 45 + k * 6)}"/>'
            for k, (cx, cy, r) in enumerate([(380, 420, 95), (820, 380, 105), (600, 470, 110)]))
        cuerpo = gente
    elif motivo == "casa":
        cuerpo = (f'<rect y="680" width="1200" height="220" fill="{_c(h + 60, 35, 50)}"/>'
                  f'<path d="M300 420 600 200l300 220v300H300z" fill="{_c(ha, 45, 88)}"/><path d="M250 450 600 180l350 270" fill="none" stroke="{_c(ha, 55, 40)}" stroke-width="40" stroke-linejoin="round"/>'
                  f'<rect x="540" y="530" width="120" height="190" fill="{_c(h, 40, 35)}"/><rect x="370" y="470" width="110" height="100" fill="{_c(h, 60, 80)}" stroke="{_c(h, 30, 40)}" stroke-width="10"/>'
                  f'<rect x="720" y="470" width="110" height="100" fill="{_c(h, 60, 80)}" stroke="{_c(h, 30, 40)}" stroke-width="10"/><circle cx="{x}" cy="150" r="60" fill="{_c(ha, 90, 85)}"/>')
    else:  # paisaje
        cuerpo = (f'<circle cx="{x + 100}" cy="230" r="90" fill="{_c(ha, 90, 90)}" opacity=".9"/>'
                  f'<path d="M0 600 300 330 520 540 780 280 1200 660V900H0z" fill="url(#m)"/>'
                  f'<path d="M0 720 360 540 640 700 920 520 1200 680V900H0z" fill="{_c(h, 40, 22)}"/>')
    return cab + defs + fondo + cuerpo + "</svg>\n"


def escribir(destino: Path, gama: str, motivos: set[str], css_gama: str) -> list[str]:
    escritos = []
    for m in sorted(motivos):
        for n in range(1, N_POR_MOTIVO + 1):
            f = destino / f"ejemplo-{gama}-{m}-{n}.svg"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(svg(m, n, css_gama), encoding="utf-8")
            escritos.append(f.name)
    return escritos
