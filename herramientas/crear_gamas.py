"""Crea las 10 gamas de color (modo claro y oscuro) y comprueba el contraste WCAG AA.

Uso: python herramientas/crear_gamas.py   (escribe generador_php/plantillas/css/gamas/*.css)
Cada gama parte de dos colores (primario y acento) por modo; fondos, superficies,
bordes y textos se derivan mezclando con blanco o negro. Si un par no llega al
contraste mínimo, se oscurece o aclara hasta llegar, y se dice.
"""

from __future__ import annotations

from pathlib import Path

SALIDA = Path(__file__).resolve().parent.parent / "generador_php/plantillas/css/gamas"

# nombre: (descripción, claro(primario, acento), oscuro(primario, acento))
GAMAS = {
    "marino": ("Azul marino con acento naranja. Institucional, noticias.", ("#1e40af", "#c2410c"), ("#93c5fd", "#fdba74")),
    "esmeralda": ("Verde esmeralda con acento violeta. Salud, sostenibilidad.", ("#047857", "#7c3aed"), ("#6ee7b7", "#c4b5fd")),
    "terracota": ("Terracota con acento verde azulado. Gastronomía, artesanía.", ("#b4441f", "#0f766e"), ("#fdba8c", "#5eead4")),
    "lavanda": ("Violeta con acento frambuesa. Creatividad, cultura.", ("#6d28d9", "#be185d"), ("#c4b5fd", "#f9a8d4")),
    "coral": ("Rojo coral con acento azul. Eventos, ocio.", ("#be123c", "#1d4ed8"), ("#fda4af", "#93c5fd")),
    "oliva": ("Verde oliva con acento ocre. Campo, turismo rural.", ("#4d7c0f", "#a16207"), ("#bef264", "#fde68a")),
    "pizarra": ("Gris pizarra con acento celeste. Tecnología, paneles.", ("#334155", "#0369a1"), ("#cbd5e1", "#7dd3fc")),
    "oro": ("Dorado con acento azul noche. Lujo, inmobiliaria.", ("#8a5a00", "#1e3a8a"), ("#fcd34d", "#a5b4fc")),
    "ciruela": ("Ciruela con acento turquesa. Moda, belleza.", ("#86198f", "#0e7490"), ("#f0abfc", "#67e8f9")),
    "menta": ("Verde menta con acento mandarina. Educación, infancia.", ("#0f766e", "#c2410c"), ("#5eead4", "#fdba74")),
    "vibrante": ("Fucsia intenso con acento cian. Moda, ocio, público joven.", ("#c026d3", "#0891b2"), ("#f0abfc", "#67e8f9")),
    "citrico": ("Naranja vivo con acento verde lima. Comida, deporte, eventos.", ("#ea580c", "#4d7c0f"), ("#fdba74", "#bef264")),
}


def rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def hexa(c: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in c)


def mezclar(a: str, b: str, t: float) -> str:
    ca, cb = rgb(a), rgb(b)
    return hexa(tuple(ca[i] + (cb[i] - ca[i]) * t for i in range(3)))


def luminancia(h: str) -> float:
    def canal(v: int) -> float:
        s = v / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(v) for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def asegurar(color: str, fondo: str, minimo: float, hacia: str, avisos: list[str], que: str) -> str:
    original = color
    paso = 0
    while contraste(color, fondo) < minimo and paso < 40:
        color = mezclar(color, hacia, 0.08)
        paso += 1
    if color != original:
        avisos.append(f"{que}: {original} -> {color} para llegar a {minimo}:1")
    return color


def modo(primario: str, acento: str, oscuro: bool, avisos: list[str]) -> dict[str, str]:
    if oscuro:
        fondo = mezclar("#0b0d12", primario, 0.06)
        superficie = mezclar("#151821", primario, 0.08)
        superficie_alt = mezclar("#1c2030", primario, 0.10)
        texto = "#eef0f6"
        texto_suave = mezclar("#a8aec0", primario, 0.10)
        borde = mezclar("#2c3242", primario, 0.12)
        sobre = "#0b0d12"
        hacia = "#ffffff"
    else:
        fondo = mezclar("#ffffff", primario, 0.02)
        superficie = "#ffffff"
        superficie_alt = mezclar("#ffffff", primario, 0.06)
        texto = mezclar("#111318", primario, 0.08)
        texto_suave = mezclar("#545a68", primario, 0.10)
        borde = mezclar("#e3e5ea", primario, 0.10)
        sobre = "#ffffff"
        hacia = "#000000"
    primario = asegurar(primario, fondo, 4.5, hacia, avisos, "primario")
    primario = asegurar(primario, superficie_alt, 4.5, hacia, avisos, "primario/superficie")
    acento = asegurar(acento, fondo, 4.5, hacia, avisos, "acento")
    acento = asegurar(acento, superficie_alt, 4.5, hacia, avisos, "acento/superficie")
    for _ in range(2):  # también sobre los fondos suaves (secciones alternas, avisos, etiquetas)
        primario = asegurar(primario, mezclar(superficie, primario, 0.14), 4.5, hacia, avisos, "primario/suave")
        acento = asegurar(acento, mezclar(superficie, primario, 0.14), 4.5, hacia, avisos, "acento/primario-suave")
        acento = asegurar(acento, mezclar(superficie, acento, 0.14), 4.5, hacia, avisos, "acento/suave")
    texto_suave = asegurar(texto_suave, superficie_alt, 4.5, texto, avisos, "texto suave")
    hover = mezclar(primario, hacia, 0.15)
    for nombre, c in (("primario", primario), ("acento", acento)):
        if contraste(sobre, c) < 4.5:
            avisos.append(f"AVISO texto sobre {nombre} {c}: {contraste(sobre, c):.2f}:1")
    return {
        "--c-fondo": fondo,
        "--c-superficie": superficie,
        "--c-superficie-alt": superficie_alt,
        "--c-texto": texto,
        "--c-texto-suave": texto_suave,
        "--c-borde": borde,
        "--c-primario": primario,
        "--c-primario-hover": hover,
        "--c-primario-suave": mezclar(superficie, primario, 0.14),
        "--c-sobre-primario": sobre,
        "--c-acento": acento,
        "--c-acento-suave": mezclar(superficie, acento, 0.14),
        "--c-sobre-acento": sobre,
        "--c-portada-1": primario if not oscuro else mezclar(fondo, primario, 0.35),
        "--c-portada-2": acento if not oscuro else mezclar(fondo, acento, 0.25),
        "--c-sobre-portada": "#ffffff",
        "--c-sombra": "rgb(15 18 30 / 0.10)" if not oscuro else "rgb(0 0 0 / 0.45)",
        "--c-error": "#b91c1c" if not oscuro else "#fca5a5",
        "--c-ok": "#15803d" if not oscuro else "#86efac",
    }


def bloque(selector: str, tokens: dict[str, str], esquema: str) -> str:
    cuerpo = "\n".join(f"  {k}: {v};" for k, v in tokens.items())
    return f"{selector} {{\n  color-scheme: {esquema};\n{cuerpo}\n}}"


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    for nombre, (desc, claro, oscuro) in GAMAS.items():
        avisos: list[str] = []
        tc = modo(*claro, oscuro=False, avisos=avisos)
        to = modo(*oscuro, oscuro=True, avisos=avisos)
        # La portada clara lleva texto blanco sobre el degradado: compruébalo.
        for c in (tc["--c-portada-1"], tc["--c-portada-2"], to["--c-portada-1"], to["--c-portada-2"]):
            if contraste("#ffffff", c) < 4.5:
                avisos.append(f"AVISO portada {c}: {contraste('#ffffff', c):.2f}:1")
        css = "\n\n".join([
            f"/* Gama «{nombre}»: {desc}\n   Generada por herramientas/crear_gamas.py. Solo colores; los componentes están en base.css.\n   Modo: sigue al sistema; se fija con <html data-modo=\"claro\"> o <html data-modo=\"oscuro\">. */",
            bloque(":root", tc, "light"),
            "@media (prefers-color-scheme: dark) {\n" + "\n".join("  " + l for l in bloque(":root:not([data-modo=\"claro\"])", to, "dark").splitlines()) + "\n}",
            bloque(":root[data-modo=\"oscuro\"]", to, "dark"),
        ]) + "\n"
        (SALIDA / f"{nombre}.css").write_text(css, encoding="utf-8")
        print(f"{nombre}: ok" + ("" if not avisos else "\n  " + "\n  ".join(avisos)))


if __name__ == "__main__":
    main()
