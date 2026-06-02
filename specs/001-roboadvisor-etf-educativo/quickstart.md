# Quickstart: RoboAdvisor Educativo de Carteras de ETFs

**Feature**: `001-roboadvisor-etf-educativo` | **Date**: 2026-06-02

> ⚠️ **Herramienta educativa y de simulación. No constituye asesoramiento de
> inversión regulado. No ejecuta órdenes contra ningún bróker.**

## Requisitos previos

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) para gestión de dependencias
- [Ollama](https://ollama.com/) corriendo en `localhost` con un modelo
  descargado (p. ej. `ollama pull llama3.1:8b`). **Opcional**: sin él, la app
  muestra carteras y métricas, pero no la explicación en lenguaje natural.

## Instalación

```bash
uv sync                      # instala dependencias desde pyproject.toml
cp config.example.yaml config.yaml   # ajusta umbrales, modelo LLM, ventana, TTL
```

## Datos semilla

- `data/etf_universe.yaml` — universo de ETFs UCITS (ISIN, tickers Yahoo, símbolo
  Stooq de fallback, clase de activo, divisa).
- `data/model_portfolios.yaml` — asignación % por perfil (cada una suma 100%).

La caché de precios se crea en `data/cache/roboadvisor.db` bajo demanda y está
**git-ignored** (nunca se commitea). Privacidad: todo permanece local.

## Ejecutar

```bash
# Backend (API local en 127.0.0.1:8000; docs OpenAPI en /docs)
uv run uvicorn src.api.main:app --host 127.0.0.1 --port 8000

# Frontend (en otra terminal)
uv run streamlit run src/ui/app.py
```

## Flujo de uso

1. Responde el cuestionario (horizonte, tolerancia a pérdidas, objetivo,
   experiencia) → perfil de riesgo discreto.
2. Recibe la cartera modelo (asignación % por clase de activo / ETFs).
3. Consulta métricas con datos reales (retorno esperado anualizado, volatilidad
   anualizada, máximo drawdown, correlaciones) sobre 10 años. Se indica la fecha
   de los datos; si falta histórico, se avisa (no se inventan valores).
4. Lee la explicación en español generada por el LLM local. Si Ollama no está
   disponible, verás cartera y métricas igualmente.
5. Introduce tu composición actual (pesos en %, suman 100) y umbral (default
   5 p.p.) → análisis de rebalanceo con los movimientos sugeridos (solo
   informativo).

## Tests

```bash
uv run pytest                          # toda la suite
uv run pytest --cov=src --cov-report=term-missing   # con cobertura
uv run pytest tests/unit/profiling tests/unit/portfolio   # capa de decisión
```

- Capa cuantitativa: casos límite obligatorios (fronteras de perfil,
  cuestionarios contradictorios, series cortas/precios faltantes, pesos que no
  suman 100, umbral por debajo/en/por encima).
- Integración FastAPI con `TestClient`.
- Cliente Ollama **mockeado**: la suite no requiere el modelo arrancado, e incluye
  el caso "LLM no disponible → degradación limpia".

## Verificación rápida (smoke)

```bash
curl -s http://127.0.0.1:8000/questionnaire | jq .disclaimer   # disclaimer presente
curl -s -X POST http://127.0.0.1:8000/portfolio \
  -H 'content-type: application/json' -d '{"profile":"MODERADO"}' | jq
```

## Privacidad y red

- Única conexión externa: descarga de precios en **solo lectura** (yfinance →
  fallback Stooq → CSV manual). Con caché válida, funciona **offline**.
- Ningún dato de perfil/cartera sale de la máquina. El backend solo escucha en
  `127.0.0.1`.
