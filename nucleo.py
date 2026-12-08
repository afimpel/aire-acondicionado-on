"""Lógica común del comando `aire` y de la ventana."""
import asyncio
import contextlib
import fcntl
import json
from pathlib import Path

from msmart.device import AirConditioner as AC
from msmart.device.AC.command import PropertyId, ToggleDisplayCommand
from msmart.lan import AuthenticationError

CONF = Path.home() / ".config/aire/config.json"
FAVORITOS = CONF.with_name("favoritos.json")
SILENCIO = CONF.with_name("silencio")  # si el archivo existe, el aire no pita
MODOS = {"frio": AC.OperationalMode.COOL, "calor": AC.OperationalMode.HEAT,
         "auto": AC.OperationalMode.AUTO, "seco": AC.OperationalMode.DRY,
         "ventilar": AC.OperationalMode.FAN_ONLY}
FAN = {"auto": AC.FanSpeed.AUTO, "max": AC.FanSpeed.MAX, "alto": AC.FanSpeed.HIGH,
       "medio": AC.FanSpeed.MEDIUM, "bajo": AC.FanSpeed.LOW, "silencio": AC.FanSpeed.SILENT}
CAMPOS = {"prendido": "power_state", "modo": "operational_mode", "temp": "target_temperature", "fan": "fan_speed",
          "turbo": "turbo", "eco": "eco", "dormir": "sleep", "helada": "freeze_protection", "ionizador": "purifier"}
# Funciones especiales: de a una por vez y solo en estos modos
ESPECIALES = {"turbo": ("frio", "calor"), "eco": ("frio",), "dormir": ("frio", "calor", "auto"), "helada": ("calor",)}
ALETAS = {"vertical": AC.SwingMode.VERTICAL, "horizontal": AC.SwingMode.HORIZONTAL}
ANGULOS = [0, 1, 25, 50, 75, 100]  # 0 = sin posición fija, 1 a 5 = posición
LIMITES = (100, 75, 50)
# Lo que va como propiedad aparte: campo -> (atributo, propiedad, a valor del equipo, desde valor del equipo)
PROPS = {
    "pos_vertical": ("_vertical_swing_angle", PropertyId.SWING_UD_ANGLE, ANGULOS.__getitem__, ANGULOS.index),
    "pos_horizontal": ("_horizontal_swing_angle", PropertyId.SWING_LR_ANGLE, ANGULOS.__getitem__, ANGULOS.index),
    "limite": ("_rate_select", PropertyId.RATE_SELECT, int, int),
    "sin_viento": ("_breeze_mode", PropertyId.BREEZE_AWAY, bool, lambda v: v == AC.BreezeMode.BREEZE_AWAY),
    "limpieza": ("_self_clean_active", PropertyId.SELF_CLEAN, bool, bool),
}
BOOLEANOS = {"prendido", "ionizador", "display", "sin_viento", *ESPECIALES, *ALETAS}
# Lecturas del equipo: texto, atributo, unidad
DATOS = (("Temperatura interior", "indoor_temperature", "°"), ("Temperatura exterior", "outdoor_temperature", "°"),
         ("Serpentina interior", "indoor_coil_temperature", "°"), ("Serpentina exterior", "outdoor_coil_temperature", "°"),
         ("Descarga del compresor", "discharge_pipe_temperature", "°"),
         ("Compresor", "compressor_frequency", " Hz"), ("Compresor, objetivo", "target_compressor_frequency", " Hz"),
         ("Potencia unidad exterior", "outdoor_unit_power", " W"), ("Corriente", "compressor_current", " A"),
         ("Tensión", "compressor_voltage", " V"), ("Ventilador interior", "indoor_fan_speed", " rpm"),
         ("Descongelando", "defrost_active", ""), ("Código de error", "error_code", ""))


class AireError(Exception):
    pass


def nombre(tabla, valor):
    return next((k for k, v in tabla.items() if v == valor), str(valor))


def validar(cambios):
    if not isinstance(cambios, dict):
        raise AireError("Pedido inválido.")
    for k, v in cambios.items():
        if k in BOOLEANOS:
            ok = isinstance(v, bool)
        elif k == "limpieza":
            ok = v is True
        elif k == "limite":
            ok = type(v) is int and v in LIMITES
        elif k == "temp":
            ok = type(v) in (int, float) and 16 <= v <= 30 and v * 2 % 1 == 0
            if not ok:
                raise AireError("La temperatura va de 16 a 30, de a 0,5.")
        elif k in ("pos_vertical", "pos_horizontal"):
            ok = type(v) is int and 1 <= v <= 5
        elif k in ("modo", "fan"):
            ok = isinstance(v, str) and v in (MODOS if k == "modo" else FAN)
        else:
            ok = False
        if not ok:
            raise AireError(f"Valor inválido para {k}.")
    return cambios


def ajustar(e, cambios):
    """Completa un pedido con lo que implica, como hace el control remoto.

    Una función especial reemplaza a otra, y se corta al elegir ventilador o un modo que no la admite.
    """
    r, final = dict(cambios), {**e, **cambios}
    pedidas = [k for k in ESPECIALES if cambios.get(k)]
    for k, modos in ESPECIALES.items():
        sirve = final["prendido"] and final["modo"] in modos
        if k in pedidas and not sirve:
            raise AireError(f"{k.capitalize()} anda solo con el aire prendido y en modo {' o '.join(modos)}.")
        corta = (not sirve or (pedidas and k != pedidas[-1]) or (not pedidas and "fan" in cambios)
                 or (not pedidas and "temp" in cambios and (k == "helada" or k == "eco" and cambios["temp"] < 24)))
        if final[k] and corta:
            r[k] = False
    if pedidas:
        r.pop("fan", None)  # la velocidad pasa a manejarla el aire
        if pedidas[-1] == "helada" or pedidas[-1] == "eco" and final["temp"] < 24:
            r.pop("temp", None)
    return r


def estado(d):
    return {"prendido": bool(d.power_state), "modo": nombre(MODOS, d.operational_mode),
            "temp": d.target_temperature,
            "fan": "auto" if d.fan_speed == 101 else nombre(FAN, d.fan_speed),  # 101: auto fijo del modo auto
            **{k: bool(getattr(d, CAMPOS[k])) for k in (*ESPECIALES, "ionizador")}, "display": bool(d.display_on),
            **{k: d.swing_mode & bit == bit for k, bit in ALETAS.items()},
            **{k: None if getattr(d, a) is None else desde(getattr(d, a)) for k, (a, _, _, desde) in PROPS.items()},
            "interior": d.indoor_temperature, "exterior": d.outdoor_temperature}


def favoritos():
    return json.loads(FAVORITOS.read_text()) if FAVORITOS.exists() else {}


def guardar_favoritos(favs):
    FAVORITOS.parent.mkdir(parents=True, exist_ok=True)
    tmp = FAVORITOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(favs, ensure_ascii=False, indent=2))
    tmp.replace(FAVORITOS)


def como_favorito(e):
    """Del estado actual, los cambios que lo reproducen (siempre prende el aire)."""
    f = {"prendido": True, **{k: e[k] for k in ("modo", "vertical", "horizontal", "ionizador", *ESPECIALES)},
         **{k: e[k] for k in ("limite", "sin_viento") if e[k] is not None}}
    if not e["helada"]:  # en anti-helada la temperatura la fija el aire
        f["temp"] = e["temp"]
    if e["fan"] in FAN and not any(e[k] for k in ESPECIALES):
        f["fan"] = e["fan"]
    for k in ALETAS:
        if not e[k] and e[f"pos_{k}"]:
            f[f"pos_{k}"] = e[f"pos_{k}"]
    return validar(f)


def mostrar(valor, unidad):
    if valor is None:
        return "--"
    return ("sí" if valor else "no") if isinstance(valor, bool) else f"{valor:g}".replace(".", ",") + unidad


async def leer(d):
    """Refresca hasta recibir el estado de verdad.

    `online` solo dice que llegó alguna respuesta. Si no era la de estado, el objeto
    conserva los valores por defecto (apagado, auto, 17°) y apply() los mandaría.
    """
    for _ in range(4):
        d._power_state = None
        for atributo, *_ in PROPS.values():
            setattr(d, atributo, None)
        await d.refresh()
        if d.power_state is not None:
            return True
        await asyncio.sleep(0.5)
    return False


@contextlib.asynccontextmanager
async def conexion():
    """Una conexión por vez (app y consola comparten el turno), y siempre se cierra.

    El módulo WiFi atiende muy pocas: si quedan abiertas, empieza a rechazar las nuevas.
    """
    if not CONF.exists():
        raise AireError("Falta el token del equipo: corré ./aire config")
    c = json.loads(CONF.read_text())
    with open(CONF.with_name("turno"), "w") as turno:
        await asyncio.to_thread(fcntl.flock, turno, fcntl.LOCK_EX)
        d = AC(ip=c["ip"], port=c["port"], device_id=c["id"])
        try:
            for intento in range(3):
                try:
                    await d.authenticate(c["token"], c["key"])
                    break
                except AuthenticationError as e:
                    d._lan._disconnect()
                    if intento == 2:
                        raise AireError(f"No pude conectar con {c['ip']}. Si cambió la IP: ./aire config") from e
                    await asyncio.sleep(1)
            yield d
        finally:
            d._lan._disconnect()
            await asyncio.sleep(0.1)  # que el cierre llegue a salir


async def operar(cambios=None, datos=False):
    """Aplica los cambios (si hay) y devuelve el estado leído del equipo, con las lecturas técnicas si se piden."""
    cambios = validar(cambios or {})
    async with conexion() as d:
        return await _operar(d, cambios, datos)


async def _operar(d, cambios, datos):
    d._supported_properties = {p for _, p, _, _ in PROPS.values()}  # que refresh() las lea también
    if datos and not cambios:
        for g in (1, 2, 5, 7):
            setattr(d, f"enable_group{g}_data_requests", True)
    if not await leer(d):
        raise AireError("El aire no respondió; no mandé nada.")
    if cambios:
        cambios = ajustar(estado(d), cambios)
        for k, v in cambios.items():
            if k in ALETAS:  # cada aleta es un grupo de bits; la otra queda como estaba
                d.swing_mode = AC.SwingMode(d.swing_mode | ALETAS[k] if v else d.swing_mode & ~ALETAS[k])
            elif k in CAMPOS:
                setattr(d, CAMPOS[k], MODOS[v] if k == "modo" else FAN[v] if k == "fan" else v)
        # Pitido como con el control, uno solo aunque haga falta más de una orden.
        # El setter público `sound` mandaría otra orden más.
        d._sound = not SILENCIO.exists()
        display = "display" in cambios and cambios["display"] != d.display_on  # el equipo solo sabe alternarlo
        props = {PROPS[k][1]: PROPS[k][2](v) for k, v in cambios.items() if k in PROPS}
        if cambios.keys() - PROPS.keys() - {"display"}:
            await d.apply()
            d._sound = False
        if props:
            await d._apply_properties(props)
            d._sound = False
        if display:
            cmd = ToggleDisplayCommand()
            cmd.beep_on = d._sound
            await d._send_commands_get_responses(cmd)
        if not await leer(d):
            raise AireError("El aire no confirmó el cambio: sin respuesta.")
        e = estado(d)
        mal = [k for k, v in cambios.items() if k != "limpieza" and e[k] is not None and e[k] != v]
        if mal:
            raise AireError(f"El aire no aceptó el cambio de {', '.join(mal).replace('_', ' ')}.")
    e = estado(d)
    if datos and not cambios:
        e["datos"] = {a: getattr(d, a) for _, a, _ in DATOS}
    return e
