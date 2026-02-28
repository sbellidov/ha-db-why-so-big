# ha-db-why-so-big

Herramienta de análisis interactivo de la base de datos de Home Assistant.

Construida con **Streamlit** y ejecutada **fuera de Home Assistant**, se conecta al Pi vía SSH para extraer datos de la base de datos SQLite y los almacena como JSON en local. La visualización se hace completamente en tu máquina sin instalar nada en el servidor.

## ¿Para qué sirve?

La base de datos de HA (`home-assistant_v2.db`) puede crecer varios gigabytes al año principalmente por:

- **Device trackers de red** — registran un estado por cada ping, acumulando millones de registros sin valor histórico real.
- **Sensores de energía** (Shelly, enchufes inteligentes) — voltaje, intensidad y potencia cambian cada pocos segundos.

Esta herramienta visualiza exactamente qué entidades son responsables del crecimiento y con qué frecuencia registran cambios, para tomar decisiones informadas sobre qué excluir del `recorder` de HA.

## Pestañas disponibles

| Pestaña | Contenido |
|---|---|
| 📊 Dashboard | Métricas globales, distribución por dominio, crecimiento mensual |
| 🔊 Entidades ruidosas | Ranking de entidades por registros/día en los últimos 30 días |
| 🏆 Ranking histórico | Top 200 entidades por volumen total desde el primer registro |
| 📈 Evolución | Serie temporal diaria para cualquier entidad del top 50 |

## Requisitos

- Python 3.9+
- [uv](https://github.com/astral-sh/uv) (gestor de paquetes)
- SSH configurado: `ssh ha` debe conectar al Pi/servidor sin contraseña
- `sqlite3` disponible en el servidor (incluido en el addon SSH oficial de HA)

## Configuración SSH

Añade una entrada a `~/.ssh/config` apuntando a tu instancia de Home Assistant:

```
Host ha
    HostName <IP_O_HOSTNAME_DEL_SERVIDOR>
    User hassio
    Port 22
    IdentityFile ~/.ssh/id_ed25519
```

Para el addon SSH de Home Assistant, el usuario suele ser `root` o `hassio`. Asegúrate de que puedes conectarte sin contraseña (`ssh-copy-id` o clave ya añadida al addon).

## Instalación

```bash
git clone https://github.com/sbellidov/ha-db-why-so-big.git
cd ha-db-why-so-big
uv sync
```

## Uso

### 1. Extraer datos del servidor (una vez o cuando quieras actualizar)

```bash
uv run python fetch_data.py
```

Este script se conecta vía SSH, ejecuta 6 queries SQLite en el servidor y guarda los resultados como JSON en `data/` (ignorado por git). Tarda varios minutos dependiendo del tamaño de la base de datos.

### 2. Lanzar la aplicación

```bash
uv run streamlit run app.py
```

Se abre en `http://localhost:8501`

La app carga los JSON cacheados instantáneamente. Desde la barra lateral puedes relanzar la extracción cuando quieras datos frescos.

## Arquitectura

```
app.py          — UI Streamlit con 4 pestañas
fetch_data.py   — Script de extracción: conecta al Pi, ejecuta queries, guarda JSON
queries.py      — Definición de las queries SQL (no usado directamente, referencia)
data/           — JSON cacheados (gitignored)
```

La extracción usa `ssh ha sqlite3 -csv -header /config/home-assistant_v2.db` para ejecutar cada query directamente en el servidor donde la DB es local, evitando transferir gigabytes de datos.

## Datos cacheados

Los ficheros JSON en `data/` **no se incluyen en git** (`.gitignore`). Contienen datos extraídos de tu instalación de HA y pueden incluir nombres de entidades. Cada usuario genera sus propios datos ejecutando `fetch_data.py`.
