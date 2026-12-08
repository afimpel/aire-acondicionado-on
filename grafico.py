"""Historial de temperaturas y su gráfico."""
import math
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, Gtk, Pango, PangoCairo  # noqa: E402

ARCHIVO = Path.home() / ".local/share/aire/historial.csv"
DIAS = 7
RANGOS = {"3": "Últimas 3 horas", "24": "Últimas 24 horas", "168": "Últimos 7 días"}
# Nombre, color sobre fondo claro y sobre fondo oscuro (validados para daltonismo)
SERIES = (("Interior", "257de0", "338ced"), ("Exterior", "f47230", "e76624"), ("Elegida", "00b894", "00a888"))


def grados(n):
    return "--" if n is None else f"{n:.1f}".removesuffix(".0").replace(".", ",") + "°"


class Historial:
    """Una fila por minuto: hora, interior, exterior y elegida (vacía con el aire apagado)."""

    def __init__(self, archivo=ARCHIVO):
        self.archivo, self.filas = archivo, []
        if archivo and archivo.exists():
            lineas = archivo.read_text().splitlines()
            for linea in lineas:
                try:
                    t, *v = linea.split(",")
                    if len(v) == 3 and float(t) > time.time() - DIAS * 86400:
                        self.filas.append((float(t), *(float(x) if x else None for x in v)))
                except ValueError:
                    pass  # línea cortada por un apagón
            if len(lineas) != len(self.filas):
                tmp = archivo.with_suffix(".tmp")
                tmp.write_text("".join(map(self.linea, self.filas)))
                tmp.replace(archivo)

    @staticmethod
    def linea(f):
        return ",".join("" if x is None else f"{x:g}" if i else f"{x:.0f}" for i, x in enumerate(f)) + "\n"

    def agregar(self, e):
        fila = (time.time(), e["interior"], e["exterior"], e["temp"] if e["prendido"] else None)
        if self.filas and fila[0] - self.filas[-1][0] < 55 and fila[3] == self.filas[-1][3]:
            return False
        self.filas.append(fila)
        while self.filas[0][0] < fila[0] - DIAS * 86400:
            self.filas.pop(0)
        if self.archivo:
            self.archivo.parent.mkdir(parents=True, exist_ok=True)
            with self.archivo.open("a") as f:
                f.write(self.linea(fila))
        return True


class Grafico(Gtk.Box):
    IZQ, ARRIBA, DER, ABAJO = 30, 48, 8, 22

    def __init__(self, historial, nota=""):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10, border_width=14)
        self.historial, self.nota, self.mouse, self.horas = historial, nota, None, 3
        self.escala = 1
        rango = Gtk.ComboBoxText()
        for k, v in RANGOS.items():
            rango.append(k, v)
        rango.set_active_id("3")
        rango.connect("changed", self.elegir)
        self.add(rango)
        self.lienzo = Gtk.DrawingArea(height_request=270)
        self.lienzo.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.lienzo.connect("draw", self.dibujar)
        self.lienzo.connect("motion-notify-event", lambda _, ev: self.apuntar(ev.x))
        self.lienzo.connect("leave-notify-event", lambda *_: self.apuntar(None))
        self.pack_start(self.lienzo, True, True, 0)

    def elegir(self, combo):
        self.horas = int(combo.get_active_id())
        self.lienzo.queue_draw()

    def apuntar(self, x):
        self.mouse = None if x is None else x / self.escala
        self.lienzo.queue_draw()

    def puntos(self, desde, ancho):
        """Filas del rango; si hay más que píxeles, el promedio de cada píxel."""
        paso = max(1, self.horas * 3600 / ancho)
        grupos = {}
        for f in self.historial.filas:
            if f[0] >= desde:
                grupos.setdefault(int(f[0] / paso), []).append(f)

        def media(xs):
            xs = [x for x in xs if x is not None]
            return sum(xs) / len(xs) if xs else None
        # La elegida no se promedia: vale la última del grupo
        return [(media(c[0]), media(c[1]), media(c[2]), c[3][-1]) for c in (list(zip(*g)) for g in grupos.values())], paso

    def texto(self, c, s, x, y, color, lado=0, negrita=False, chico=True):
        capa = self.lienzo.create_pango_layout(s)
        f = self.lienzo.get_style_context().get_font(Gtk.StateFlags.NORMAL).copy()
        f.set_size(int(f.get_size() / self.escala * (0.85 if chico else 1.1)))
        f.set_weight(Pango.Weight.BOLD if negrita else Pango.Weight.NORMAL)
        capa.set_font_description(f)
        PangoCairo.update_layout(c, capa)
        w, h = capa.get_pixel_size()
        c.set_source_rgba(*color)
        c.move_to(x - w * lado, y - h / 2)
        PangoCairo.show_layout(c, capa)

    def dibujar(self, w, c):
        tinta = w.get_style_context().get_color(Gtk.StateFlags.NORMAL)
        oscuro = tinta.red + tinta.green + tinta.blue > 1.5
        fuerte, suave, grilla = ((tinta.red, tinta.green, tinta.blue, a) for a in (1, 0.65, 0.14))
        colores = [[int(s[2 if oscuro else 1][i:i + 2], 16) / 255 for i in (0, 2, 4)] for s in SERIES]
        c.scale(self.escala, self.escala)
        an, al = w.get_allocated_width() / self.escala, w.get_allocated_height() / self.escala
        x0, x1, y0, y1 = self.IZQ, an - self.DER, self.ARRIBA, al - self.ABAJO
        ahora = time.time()
        desde = ahora - self.horas * 3600
        pts, paso = self.puntos(desde, x1 - x0)
        valores = [v for p in pts for v in p[1:] if v is not None]
        if len(pts) < 2 or not valores:
            return self.texto(c, "Juntando datos…", an / 2, al / 2, suave, 0.5)

        lo, hi = math.floor(min(valores)), math.ceil(max(valores))
        salto = next(s for s in (1, 2, 5, 10, 20, 50) if (hi - lo) / s <= 6)
        lo, hi = math.floor(lo / salto) * salto, max(math.ceil(hi / salto), math.floor(lo / salto) + 1) * salto

        def px(t):
            return x0 + (t - desde) / (ahora - desde) * (x1 - x0)

        def py(v):
            return y1 - (v - lo) / (hi - lo) * (y1 - y0)

        c.set_line_width(1)
        for v in range(lo, hi + 1, salto):
            y = round(py(v)) + 0.5
            c.set_source_rgba(*grilla)
            c.move_to(x0, y)
            c.line_to(x1, y)
            c.stroke()
            self.texto(c, f"{v}°", x0 - 6, y, suave, 1)
        self.eje_horas(c, desde, ahora, px, x0, x1, y1, suave)

        c.set_line_width(2)
        c.set_line_cap(1)
        c.set_line_join(1)
        corte = max(300, paso * 3)  # sin lecturas en este tiempo: la línea se interrumpe
        for i, color in reversed(list(enumerate(colores, 1))):
            c.set_source_rgb(*color)
            antes = None
            for p in pts:
                if p[i] is None:
                    antes = None
                    continue
                if antes is None or p[0] - antes[0] > corte:
                    c.move_to(px(p[0]), py(p[i]))
                else:
                    if i == 3:  # la elegida cambia de golpe, no de a poco
                        c.line_to(px(p[0]), py(antes[i]))
                    c.line_to(px(p[0]), py(p[i]))
                antes = p
            c.stroke()

        p = pts[-1]
        if self.mouse is not None:
            p = min(pts, key=lambda q: abs(px(q[0]) - self.mouse))
            x = round(px(p[0])) + 0.5
            c.set_line_width(1)
            c.set_source_rgba(*suave)
            c.move_to(x, y0)
            c.line_to(x, y1)
            c.stroke()
            fondo = (0.125, 0.137, 0.149) if oscuro else (1, 1, 1)
            for i, color in enumerate(colores, 1):
                if p[i] is not None:
                    for radio, rgb in ((6, fondo), (4, color)):
                        c.set_source_rgb(*rgb)
                        c.arc(x, py(p[i]), radio, 0, 7)
                        c.fill()

        # Leyenda con los valores de ahora, o los del momento que señala el mouse
        col = an / 3
        for i, (s, color) in enumerate(zip(SERIES, colores)):
            c.set_source_rgb(*color)
            c.set_line_width(2)
            c.move_to(i * col + 2, 9)
            c.line_to(i * col + 14, 9)
            c.stroke()
            self.texto(c, grados(p[i + 1]), i * col + 20, 9, fuerte, negrita=True, chico=False)
            self.texto(c, s[0], i * col + 20, 26, suave)
        if self.mouse is not None:
            formato = "%H:%M" if self.horas <= 24 else "%d/%m %H:%M"
            x = min(max(px(p[0]), x0 + 35), x1 - 35)
            self.texto(c, time.strftime(formato, time.localtime(p[0])), x, y0 - 7, fuerte, 0.5)
        elif self.nota:
            self.texto(c, self.nota, x1, y0 - 7, suave, 1)

    def eje_horas(self, c, desde, ahora, px, x0, x1, y1, color):
        cada, formato = {3: (1, "%H:%M"), 24: (6, "%H:%M"), 168: (24, "%d/%m")}[self.horas]
        h = time.localtime(desde)
        t = time.mktime((h.tm_year, h.tm_mon, h.tm_mday, 0, 0, 0, 0, 0, -1))
        while t <= ahora:
            if t >= desde and x0 + 14 < px(t) < x1 - 12:
                self.texto(c, time.strftime(formato, time.localtime(t)), px(t), y1 + 12, color, 0.5)
            t += cada * 3600
