# <img src="aire-surrey.svg" width="40" align="top" alt=""> Prompt: controlá tu aire desde tu computadora

Para armar algo como este proyecto con **tu** aire y **tu** sistema operativo.

> El proyecto original fue probado en **Parrot OS 7.5 (base Debian 13) con KDE** y un Surrey 553NIQ12KN81F (Midea V3).
> Para otros equipos y sistemas, este prompt es un punto de partida.

1. Abrí un asistente que pueda ejecutar comandos en tu PC (por ejemplo, Claude Code) en una carpeta vacía.
2. Completá los datos de abajo y pegá todo lo que sigue a la línea.
3. No escribas claves ni tokens en el chat: cargalos vos en la terminal cuando el programa los pida.

---

Quiero controlar mi aire acondicionado desde esta computadora, por la red local.

**Mis datos**

- Marca y modelo (etiqueta de la unidad interior): [COMPLETAR]
- ¿Tiene WiFi? ¿Con qué app lo manejo hoy?: [COMPLETAR, o "solo con el control remoto"]
- Sistema operativo y escritorio: [Windows 11 / macOS / Linux con KDE, GNOME…]
- Qué quiero: [consola / ventana / bandeja / barra de menú / todo]

**Referencia:** https://github.com/afimpel/aire-acondicionado-on (Python, Midea V3, probado en Parrot OS 7.5, base Debian 13, con KDE, licencia MIT).
Leé su README y su código. Reusá lo que sirva y adaptá el resto a mi equipo y a mi sistema.

## Cómo trabajar

- Andá por etapas y mostrame que cada una funciona antes de seguir.
- Averiguá lo que puedas solo. Preguntame únicamente lo que no puedas verificar.
- **No prendas, apagues ni cambies nada en el aire sin avisarme.** Leer el estado está bien.
- Decime siempre qué quedó probado en el equipo y qué no.
- Nunca me pidas claves por el chat. Guardá el token fuera del proyecto, con permisos solo para mi usuario.
- Usá solo mi red y mi equipo. No escanees redes ajenas.

## Etapa 1: identificar el protocolo

Buscá el modelo y confirmá qué plataforma usa. La marca sola no alcanza: muchas venden equipos de otro fabricante.

| Plataforma | Pistas | Por dónde empezar |
|---|---|---|
| Midea (Surrey, Carrier, Comfee y otras) | Red `net_ac_xxxx`, puerto 6444 | `msmart-ng` |
| Tuya / Smart Life | App Smart Life o Tuya, puerto 6668 | `tinytuya` |
| Gree y derivados | App Gree+ o EWPE Smart, UDP 7000 | `greeclimate` |
| Daikin, LG, Samsung, Mitsubishi, etc. | App propia de la marca | La integración de Home Assistant de esa marca |
| Sin WiFi, o protocolo cerrado | Solo control remoto | Emisor infrarrojo WiFi (Broadlink o ESP32 con ESPHome) |

Por infrarrojo no hay forma de leer el estado real: si vamos por ahí, avisame y que la app lo deje claro.

## Etapa 2: conectarlo

1. Si todavía no está en el WiFi, guiame para vincularlo con la app oficial. Suele necesitar 2,4 GHz y una red sin aislamiento de clientes.
2. Descubrilo en la red y recomendame reservarle una IP fija en el router.
3. Si hace falta un token o clave local, buscá el método que funcione **hoy**, porque cambia seguido.
   En Midea V3, a fines de 2026 funcionaba la nube SmartHome con cuenta propia y el aire vinculado a ella; NetHome Plus ya no entregaba tokens.
   Si la nube bloquea por intentos fallidos, esperá: no insistas.
4. Leé el estado y mostrámelo.

## Etapa 3: la aplicación

Hacé **lo común** y después solo el grupo que elegí en "Qué quiero". Separá la lógica del equipo de la interfaz: así se puede
sumar otro grupo más adelante sin rehacer nada.

### Común a todas

Según lo que **mi equipo informe** que soporta:

- Prender y apagar, modo, temperatura, ventilador y aletas.
- Turbo, eco, dormir, límite de potencia, display, sonido y autolimpieza (con confirmación).
- Favoritos: guardar la configuración actual con un nombre y volver a aplicarla.
- Datos técnicos: compresor, serpentinas, consumo y código de error.

### Consola

- Un solo comando, con órdenes cortas que se puedan combinar: `aire on frio 24 fan bajo`.
- `aire` sin nada muestra el estado; `aire datos`, los datos técnicos; `aire fav Noche` aplica un favorito.
- Ayuda con `--help`, y código de salida distinto de cero si falla, para usarlo en scripts y tareas programadas.

### Ventana

- Pestañas: Control, Más funciones, Datos y Gráfico. Con el aire apagado, Control muestra solo "AC" y Prender,
  y se ocultan Más funciones y Gráfico.
- Gráfico de temperatura interior, exterior y elegida, con historial local. Se ve solo con el aire prendido, pero registra
  siempre que la app esté abierta.
- Franja arriba con el color del modo.
- Se puede maximizar, con **controles que crecen con ella**: letras, botones, casillas, íconos y gráfico, todo en la misma
  proporción y sin cortarse. Al restaurarla, tiene que volver a su tamaño normal.
- **Ícono de Apagar y Prender unificado:** el mismo en los dos botones y en cualquier monitor. Apagar va en rojo y Prender en verde.
- Con el estilo nativo de mi escritorio y un acceso en el menú de aplicaciones.

### Bandeja (Windows y Linux)

- Ícono con la temperatura elegida y un color por modo; con turbo, un subrayado; apagado, "AC" en rojo sobre blanco.
- Clic derecho: menú con todas las funciones. Con el aire apagado, solo Prender y Salir.
- Clic común: abre la ventana, si también la pedí; si no, muestra el estado.
- Notificaciones cuando alguien cambia algo desde el control remoto o el celular, y cuando termina la autolimpieza.
- Opción de iniciar con la sesión.
- **Windows:** área de notificación.
- **Linux con KDE:** StatusNotifierItem; en Wayland, los íconos de bandeja de GTK 3 no sirven.
- **Linux con GNOME:** necesita una extensión; si no la quiero, proponeme la ventana.

### Barra de menú (macOS)

- Lo mismo que la bandeja, adaptado: la temperatura elegida como texto o ícono en la barra, y todo en el menú que abre el clic.
- Legible con la barra clara y con la oscura.
- Notificaciones del sistema, e inicio automático con un LaunchAgent o como ítem de inicio.

### Todo

- Consola, ventana y bandeja (en macOS, barra de menú), con la misma lógica, los mismos favoritos y la misma configuración.
- Un solo proceso para el ícono y la ventana: cerrar la ventana deja el ícono, y abrir la app de nuevo muestra la que ya está.
- El menú y la ventana van sincronizados, y la consola se turna con la app para hablar con el equipo.

## Errores que ya cometimos (no los repitas)

### Con el equipo (valen para todas)

- **Mandar sin haber leído.** En Midea cada orden lleva el estado completo. Si una respuesta llega sin el estado, la librería
  conserva sus valores por defecto (apagado, auto, 17°) y cambiar la temperatura **apaga el aire**. Que haya respondido algo
  no alcanza: confirmá que llegó el estado; si no, no mandes nada.
- **Dejar conexiones abiertas.** El módulo WiFi atiende muy pocas. Usá una por vez, cerrala siempre y no dejes mediciones de fondo en paralelo.
- **Dar una orden por hecha.** Volvé a leer y compará. Si el equipo no la aceptó, mostralo.
- **Ignorar las incompatibilidades.** Turbo, eco, dormir y anti-helada se excluyen entre sí y dependen del modo.

### En la ventana, la bandeja y la barra de menú

- **Alarmarse por un corte breve.** Reintentá y avisá recién después de varias fallas seguidas.
- **Una orden por clic.** Juntá los clics seguidos de + y − en una sola.

### En la ventana

- **Agrandar sin poder volver.** Si el contenido agrandado le fija un mínimo a la ventana, después no se achica. En GTK 3, además,
  los desplegables recuerdan el ancho anterior y hay que forzarlos a recalcularlo.
- **Íconos que cambian según el monitor.** El tema elige otra variante según la escala de la pantalla: usá la versión simbólica
  (por ejemplo, `system-shutdown-symbolic`) o uno propio.

### En la bandeja

- **Confiar en que el menú se refresca solo.** KDE guarda cada submenú en caché: hay que avisarle los cambios de cada uno.

## Al terminar

Dejame un README con la instalación, decime qué archivos conviene respaldar (sobre todo el token) y, si voy a publicarlo,
revisá antes que no queden tokens, IP, mails ni rutas personales en el código ni en el historial de git.
