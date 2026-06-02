"""Frontend Streamlit. Consume la API REST local.

Muestra un banner de disclaimer persistente en todas las pantallas (FR-022).
La cartera y las métricas se muestran aunque el LLM no esté disponible (FR-017).
"""

from __future__ import annotations

import httpx
import streamlit as st

from src.common.disclaimer import DISCLAIMER
from src.config import get_config

config = get_config()
API_BASE = f"http://{config.api.host}:{config.api.port}"


def _post(path: str, payload: dict) -> dict | None:
    try:
        resp = httpx.post(f"{API_BASE}{path}", json=payload, timeout=120)
        if resp.status_code == 422:
            st.error("Datos incompletos o inválidos.")
            return None
        if resp.status_code == 503:
            st.warning("No hay datos de mercado disponibles ahora mismo.")
            return None
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPError as exc:
        st.error(f"No se pudo contactar con la API local: {exc}")
        return None


def _get(path: str) -> dict | None:
    try:
        resp = httpx.get(f"{API_BASE}{path}", timeout=30)
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPError as exc:
        st.error(f"No se pudo contactar con la API local: {exc}")
        return None


def main() -> None:
    st.set_page_config(page_title="RoboAdvisor educativo", page_icon="📊")
    st.warning(f"⚠️ {DISCLAIMER}")  # banner persistente (FR-022)
    st.title("RoboAdvisor educativo de carteras de ETFs")

    questionnaire = _get("/questionnaire")
    if not questionnaire:
        st.stop()

    st.header("1. Cuestionario de perfil")
    answers: dict[str, str] = {}
    with st.form("questionnaire"):
        for q in questionnaire["questions"]:
            labels = {o["label"]: o["id"] for o in q["options"]}
            choice = st.radio(q["text"], list(labels), key=q["id"])
            answers[q["id"]] = labels[choice]
        submitted = st.form_submit_button("Calcular mi perfil")

    if submitted:
        st.session_state["profile_result"] = _post("/profile", {"answers": answers})

    result = st.session_state.get("profile_result")
    if not result:
        return

    profile = result["profile"]
    st.success(f"Tu perfil de riesgo: **{profile}** (puntuación {result['score']})")

    st.header("2. Tu cartera recomendada")
    portfolio = _post("/portfolio", {"profile": profile})
    if portfolio:
        st.table(
            [
                {"Clase": a["asset_class"], "ETF": a["etf_name"], "Peso %": a["weight_pct"]}
                for a in portfolio["allocations"]
            ]
        )

    st.header("3. Métricas con datos reales (10 años)")
    if st.button("Calcular métricas"):
        metrics = _post("/metrics", {"profile": profile})
        if metrics:
            st.metric("Retorno esperado anual", f"{metrics['expected_return_annual']:.2%}")
            st.metric("Volatilidad anualizada", f"{metrics['volatility_annual']:.2%}")
            st.metric("Máximo drawdown histórico", f"{metrics['max_drawdown']:.2%}")
            st.caption(f"Datos a fecha: {metrics['as_of']}")
            for w in metrics.get("warnings", []):
                st.info(w)

    st.header("4. Explicación en lenguaje natural")
    if st.button("Generar explicación"):
        expl = _post("/explanation", {"profile": profile, "trace_id": result.get("trace_id")})
        if expl:
            if expl["status"] == "OK":
                st.write(expl["text_es"])
            else:
                st.info(
                    "La explicación en lenguaje natural no está disponible "
                    "(LLM local apagado)."
                )

    st.header("5. ¿Necesito rebalancear?")
    st.caption("Introduce los pesos actuales de tu cartera (deben sumar 100%).")
    if portfolio:
        current = []
        total = 0.0
        for a in portfolio["allocations"]:
            val = st.number_input(
                f"{a['asset_class']} (%)", min_value=0.0, max_value=100.0,
                value=float(a["weight_pct"]), key=f"cur_{a['asset_class']}",
            )
            current.append({"asset_class": a["asset_class"], "weight_pct": val})
            total += val
        threshold = st.number_input(
            "Umbral (p.p.)", min_value=0.0, value=float(config.rebalancing.threshold_pp)
        )
        st.caption(f"Suma actual: {total:.1f}%")
        if st.button("Analizar rebalanceo"):
            rebal = _post(
                "/rebalance",
                {"profile": profile, "current": current, "threshold_pp": threshold},
            )
            if rebal:
                if rebal["needs_rebalance"]:
                    st.warning("Tu cartera se ha desviado: conviene rebalancear.")
                    st.table(
                        [
                            {
                                "Clase": m["asset_class"],
                                "Movimiento (p.p.)": round(m["delta_pp"], 1),
                            }
                            for m in rebal["moves"]
                        ]
                    )
                    expl = rebal.get("explanation")
                    if expl and expl["status"] == "OK":
                        st.write(expl["text_es"])
                else:
                    st.success("Tu cartera está dentro del umbral: no necesita rebalanceo.")


if __name__ == "__main__":
    main()
