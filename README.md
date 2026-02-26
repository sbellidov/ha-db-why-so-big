# ha-db-why-so-big

Herramienta de análisis interactivo de la base de datos de Home Assistant.

Construida con **Streamlit** y ejecutada **fuera de Home Assistant**, accede a la base de datos remotamente vía SSH (sin instalar nada en el Pi).

## ¿Qué analiza?

La base de datos de HA (`home-assistant_v2.db`) crece sin control principalmente por dos razones:

- **Device trackers** — dispositivos de red que generan un estado por cada ping, acumulando millones de registros sin valor histórico real.
- **Sensores de energía** (Shelly, enchufes inteligentes) — registran voltaje, intensidad y potencia cada pocos segundos.

Esta herramienta visualiza exactamente qué entidades son responsables del crecimiento y con qué frecuencia registran cambios, para tomar decisiones informadas sobre qué excluir del `recorder` de HA.

## Vistas disponibles

| Pestaña | Contenido |
|---|---|
| 📊 Visión General | Métricas globales, distribución por dominio, crecimiento mensual |
| 📡 Device Trackers | Ranking de todos los device_trackers por volumen |
| ⚡ Sensores de Energía | Sensores Shelly, enchufes, voltaje, potencia, etc. |
| 🏆 Ranking General | Top 200 entidades con filtros por dominio y búsqueda |
| 📈 Evolución Temporal | Serie temporal diaria para cualquier entidad |

## Requisitos

- Python 3.11+
- [uv](https://github.com/astral-sh/uv)
- SSH configurado: `ssh ha` debe conectar al Pi sin contraseña
- `sqlite3` disponible en el Pi (viene con el addon SSH de HA)

## Instalación y arranque

```bash
cd dev/ha-db-why-so-big
uv sync
uv run streamlit run app.py
```

Se abre en `http://localhost:8501`

## Arquitectura

```
app.py        — UI Streamlit (5 pestañas)
db.py         — Ejecuta queries SQLite vía SSH con caché de 10 min
queries.py    — Definición de todas las queries SQL
```

Las queries se ejecutan con `ssh ha sqlite3 -csv -header /config/home-assistant_v2.db` y los resultados se parsean como DataFrames de pandas. El caché de 10 minutos evita relanzar queries pesadas al navegar entre pestañas.

## Configuración SSH esperada (`~/.ssh/config`)

```
Host ha
    HostName 192.168.10.53
    User hassio
    Port 22
    IdentityFile ~/.ssh/id_ed25519
```
