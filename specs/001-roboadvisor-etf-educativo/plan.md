# Implementation Plan: RoboAdvisor Educativo de Carteras de ETFs

**Branch**: `001-roboadvisor-etf-educativo` | **Date**: 2026-06-02 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-roboadvisor-etf-educativo/spec.md`

## Summary

RoboAdvisor educativo, 100% local y privado, que: (1) perfila al usuario con un
cuestionario determinista, (2) asigna una cartera modelo de ETFs UCITS por perfil,
(3) descarga precios históricos en solo lectura (con caché local) y calcula
métricas deterministas (retorno esperado anualizado aritmético, volatilidad
anualizada, máximo drawdown, correlaciones) sobre una ventana de 10 años, (4)
genera una explicación en español mediante un LLM local (Ollama) que **solo
redacta** a partir de decisiones ya tomadas, y (5) detecta deriva de cartera por
desviación absoluta en puntos porcentuales (default 5 p.p.) y sugiere movimientos
de rebalanceo, sin ejecutar órdenes.

Enfoque técnico: una **capa de decisión determinista aislada** (Python puro,
testeada con pytest y cobertura completa de casos límite), una **capa de
explicación LLM aislada y opcional** (degradación limpia), un backend **FastAPI**
y un frontend **Streamlit**, con persistencia y caché en **SQLite local**. La
fuente de precios queda detrás de una interfaz `PriceProvider` (primario
yfinance, fallback Stooq + CSV) para no acoplar el motor cuantitativo a Yahoo.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: FastAPI, Uvicorn, Streamlit, pandas, numpy, yfinance,
pandas-datareader (fallback Stooq), httpx (cliente Ollama), PyYAML, pydantic,
pytest, pytest-cov, respx/pytest-mock. Gestión con **uv**.

**Storage**: SQLite local (perfiles de usuario, carteras generadas, caché de
precios). Caché de precios con TTL 24h, git-ignored, nunca commiteada.

**Testing**: pytest + pytest-cov. Capa cuantitativa con cobertura completa de
casos límite; tests de integración FastAPI con `TestClient`; cliente Ollama
mockeado.

**Target Platform**: Máquina local del usuario (Linux/macOS/Windows). Backend
enlazado a `127.0.0.1`. LLM local vía Ollama en `localhost`.

**Project Type**: Web application local (backend FastAPI + frontend Streamlit)
con una librería de dominio determinista compartida.

**Performance Goals**: Interactivo de un solo usuario. Métricas de una cartera
(≤ ~10 ETFs, 10 años de diarios) en < 2 s con datos en caché. Generación de
explicación limitada por la latencia del LLM local (timeout configurable).

**Constraints**: Offline-capable con caché válida; ninguna conexión externa salvo
descarga de precios en solo lectura; ningún dato de perfil sale de la máquina;
disclaimer "no es asesoramiento financiero" visible en toda superficie de salida.

**Scale/Scope**: Single-user, local. Universo seed de ~10–20 ETFs UCITS y 4
carteras modelo. ~6 endpoints REST. Sin autenticación ni multiusuario en v1.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Evaluación frente a la Constitución v1.0.0:

| Principio | Cómo lo cumple el diseño | Estado |
|-----------|--------------------------|--------|
| **I. Separación de responsabilidades** | `profiling`, `portfolio`, `market` y la lógica de rebalanceo son Python puro determinista, sin dependencia del LLM. `explanation` solo redacta a partir de inputs ya calculados; flujo unidireccional decisión→explicación. | ✅ PASS |
| **II. No es asesoramiento financiero** | Disclaimer no descartable en cada respuesta de la API y banner persistente en cada pantalla Streamlit. Sin integración con brókers ni ejecución de órdenes; rebalanceo solo informativo. | ✅ PASS |
| **III. Privacidad local** | SQLite local; backend en `127.0.0.1`; única salida externa = descarga de precios en solo lectura con caché 24h; LLM local (Ollama). Caché git-ignored. | ✅ PASS |
| **IV. Calidad y testing** | pytest con cobertura completa de casos límite en perfilado, asignación, métricas y umbrales de rebalanceo; integración FastAPI; Ollama mockeado. Gate de cobertura en la capa de decisión. | ✅ PASS |
| **V. Explicabilidad y trazabilidad** | Entidad **Traza de decisión** encadena respuestas→perfil→cartera→métricas→explicación; reglas y umbrales externalizados en `config.yaml`/`data/`; el LLM no introduce factores fuera de la traza. | ✅ PASS |

**Resultado**: PASS. No se requieren entradas en Complexity Tracking. (Re-evaluado
tras Phase 1 — sigue PASS, sin nuevas violaciones introducidas por el diseño.)

## Project Structure

### Documentation (this feature)

```text
specs/001-roboadvisor-etf-educativo/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (OpenAPI + module contracts)
│   ├── openapi.yaml
│   └── module-contracts.md
└── tasks.md             # Phase 2 output (/speckit-tasks — NOT created here)
```

### Source Code (repository root)

```text
src/
├── profiling/           # Cuestionario y cálculo determinista de perfil de riesgo
│   ├── questionnaire.py  # Definición de preguntas y puntuaciones
│   └── scoring.py        # Score → perfil (umbrales semiabiertos)
├── portfolio/           # Carteras modelo + métricas deterministas
│   ├── models.py         # Carga de carteras modelo por perfil (data/)
│   ├── metrics.py        # Retorno, volatilidad, drawdown, correlaciones
│   └── rebalancing.py    # Detección de deriva y cálculo de movimientos
├── market/              # Descarga y caché de precios (solo lectura)
│   ├── provider.py       # Interfaz PriceProvider + impl yfinance/stooq/csv
│   └── cache.py          # Caché SQLite con TTL 24h
├── explanation/         # Capa LLM aislada (Ollama)
│   ├── service.py        # explain(profile, portfolio, metrics) -> str
│   ├── client.py         # Cliente Ollama (inyectable, mockeable)
│   └── prompts.py        # Plantillas de prompt (solo redacción)
├── api/                 # Endpoints FastAPI
│   ├── main.py           # App, OpenAPI, disclaimer middleware/const
│   ├── routes.py         # profiling, portfolio, metrics, explanation, rebalance
│   └── schemas.py        # Modelos pydantic de request/response
├── ui/                  # Frontend Streamlit
│   └── app.py            # Flujo cuestionario → cartera → métricas → explicación
├── persistence/         # Acceso SQLite (perfiles, carteras)
│   └── db.py
├── common/              # Tipos de dominio, disclaimer y carga de datos semilla
│   ├── domain.py         # RiskProfile, ModelPortfolio, PriceSeries, métricas, traza
│   ├── disclaimer.py     # Constante de aviso (FR-022)
│   └── seed.py           # Carga/validación de universo ETF y carteras modelo
└── config.py            # Carga de config.yaml

tests/
├── unit/
│   ├── profiling/        # Casos límite de perfilado (fronteras, contradicciones)
│   ├── portfolio/        # Métricas + rebalanceo (series sintéticas, casos límite)
│   └── market/           # Caché y validación de precios
├── integration/
│   └── api/              # Tests de endpoints con TestClient
└── explanation/          # Tests con cliente Ollama mockeado (incl. degradación)

data/                    # Seed (commiteado): universo de ETFs y carteras modelo
├── etf_universe.yaml     # Por ETF: ISIN, ticker(s) Yahoo, símbolo Stooq, clase
└── model_portfolios.yaml # Asignación % por perfil (suma 100%)

config.yaml              # Umbrales, ventana histórica, modelo LLM, TTL caché, paths
pyproject.toml           # Gestionado con uv
.gitignore               # Ignora data/cache/*.db y artefactos de caché
```

**Structure Decision**: Web application local con librería de dominio compartida.
La frontera dura entre la **capa de decisión determinista** (`profiling`,
`portfolio`, `market`) y la **capa de explicación** (`explanation`) es explícita
en el árbol de módulos y refuerza el Principio I. `api/` y `ui/` son adaptadores
de entrega que consumen el dominio; el dominio no depende de ellos. La estructura
sigue la propuesta del usuario, añadiendo `persistence/` y `config.py` para
aislar SQLite y la configuración.

## Complexity Tracking

> No hay violaciones de la Constitución que justificar. Sección intencionadamente
> vacía.
