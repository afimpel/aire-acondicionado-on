# <img src="aire-surrey.svg" width="40" align="top" alt=""> Aire Surrey

Control por LAN de un aire Surrey inverter WiFi (553NIQ12KN81F, protocolo Midea V3) desde Linux con KDE.

- `aire-gtk`: ícono en la bandeja. Clic: ventana GTK. Clic derecho: menú. `--oculta` arranca solo con el ícono; `--demo` usa un aire simulado.
- `aire`: lo mismo desde la consola (`./aire --help`).
- `nucleo.py`: lógica común. `menu_dbus.py`: menú de bandeja (com.canonical.dbusmenu). `grafico.py`: historial de temperaturas (7 días, en `~/.local/share/aire/historial.csv`) y su gráfico.

## Capturas

Tomadas en modo demo: los valores son simulados.

| Control | Más funciones | Datos |
|---|---|---|
| ![Control](capturas/control.png) | ![Más funciones](capturas/mas-funciones.png) | ![Datos](capturas/datos.png) |

| Gráfico | Apagado |
|---|---|
| ![Gráfico](capturas/grafico.png) | ![Apagado](capturas/apagado.png) |

Al agrandar o maximizar la ventana, todo crece con ella:

![Gráfico con la ventana agrandada](capturas/grafico-grande.png)

Ícono de la bandeja, con la temperatura elegida:

| <img src="capturas/icono-frio.png" width="48" alt="Frío"> | <img src="capturas/icono-calor.png" width="48" alt="Calor"> | <img src="capturas/icono-secado.png" width="48" alt="Secado"> | <img src="capturas/icono-ventilador.png" width="48" alt="Ventilador"> | <img src="capturas/icono-auto.png" width="48" alt="Auto"> | <img src="capturas/icono-frio-turbo.png" width="48" alt="Frío con turbo"> | <img src="capturas/icono-calor-turbo.png" width="48" alt="Calor con turbo"> | <img src="capturas/icono-apagado.png" width="48" alt="Apagado"> |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Frío | Calor | Secado | Ventilador | Auto | Frío con turbo | Calor con turbo | Apagado |

## Instalación

Necesita Python 3, PyGObject con GTK 3 y pycairo del sistema, y el tema GTK Breeze.

```sh
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
install -Dm644 aire-surrey.svg ~/.local/share/icons/hicolor/scalable/apps/aire-surrey.svg
./aire config      # busca el aire y pide el token (una sola vez)
./aire-gtk
```

## ¿Otro aire u otro sistema operativo?

Este proyecto fue probado en **Parrot OS 7.5 (base Debian 13) con KDE**.

En [prompt.md](prompt.md) hay un prompt para armar lo mismo con tu equipo, usando un asistente de IA.

## Token

`./aire config` pide mail y clave de la nube SmartHome de Midea, con el aire ya vinculado a esa cuenta. No los guarda.
El token queda en `~/.config/aire/config.json`, fuera del repo, junto con los favoritos. Conviene tener una copia:
la nube NetHome Plus dejó de entregar tokens en agosto de 2026.

## A tener en cuenta

- Cada orden manda el estado completo, así que nunca hay que enviar nada sin haber leído antes el estado real (`leer()`).
- El módulo WiFi atiende muy pocas conexiones: se usa una por vez y siempre se cierra (`conexion()`).

## Licencia

[MIT](LICENSE). Proyecto independiente, sin relación con Surrey, Carrier ni Midea.
