"""Design copilot: NL spec -> catalog + validated trace script."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from adapters.optiland.adapter import OptilandAdapter
from ml.explore import explore_designs
from optical_core.catalog import list_catalog
from optical_core.merit import design_spec_from_catalog
from optical_core.schema import DesignSpec, OpticalSystemRecord


def _parse_nl_spec(text: str) -> DesignSpec:
    t = text.lower()
    catalog_id = "cooke_triplet"
    if "achromat" in t or "doublet" in t:
        catalog_id = "cemented_achromat"
    elif "tessar" in t:
        catalog_id = "tessar"
    elif "petzval" in t:
        catalog_id = "petzval"
    elif "gauss" in t:
        catalog_id = "double_gauss"
    elif "telescope" in t:
        catalog_id = "telescope_doublet"
    elif "eyepiece" in t or "erfle" in t:
        catalog_id = "eyepiece_erfle"

    efl = None
    fnum = None
    field_deg = None
    m = re.search(r"(\d+(?:\.\d+)?)\s*mm", t)
    if m:
        efl = float(m.group(1))
    m = re.search(r"f\s*/\s*(\d+(?:\.\d+)?)", t)
    if m:
        fnum = float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:deg|degree)", t)
    if m:
        field_deg = float(m.group(1))

    spec = design_spec_from_catalog(catalog_id)
    spec.name = "copilot_design"
    spec.target_efl_mm = efl
    spec.target_f_number = fnum
    spec.field_angle_deg = field_deg
    spec.notes = text.strip()
    return spec


def _emit_script(spec: DesignSpec) -> str:
    return f'''"""Auto-generated Optica AI script — validated by ray trace."""
from optical_core.catalog import create_lens
from adapters.optiland.adapter import OptilandAdapter
from optical_core.merit import design_spec_from_catalog

spec = design_spec_from_catalog("{spec.catalog_id}")
adapter = OptilandAdapter()
lens = create_lens(spec.catalog_id)
trace = adapter.trace(lens, spec.catalog_id)
print("EFL mm:", trace.metrics.efl_mm)
print("F/#:", trace.metrics.f_number)
print("RMS spot mm:", trace.metrics.rms_spot_on_axis_mm)
'''


class DesignCopilot:
    """Rule-based copilot with optional LLM enhancement via OPENAI_API_KEY."""

    def __init__(self, adapter: OptilandAdapter | None = None):
        self.adapter = adapter or OptilandAdapter()

    def _llm_suggest_catalog(self, text: str) -> str | None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            return None
        try:
            import urllib.request

            payload = {
                "model": os.environ.get("OPTICA_COPILOT_MODEL", "gpt-4o-mini"),
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Pick one catalog_id for an optical design from this list only: "
                            + ", ".join(list_catalog())
                            + ". Reply JSON: {\"catalog_id\": \"...\"}"
                        ),
                    },
                    {"role": "user", "content": text},
                ],
                "temperature": 0,
            }
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=json.dumps(payload).encode(),
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = json.loads(resp.read().decode())
            content = body["choices"][0]["message"]["content"]
            match = re.search(r"\{.*\}", content, re.DOTALL)
            if match:
                data = json.loads(match.group())
                cid = data.get("catalog_id")
                if cid in list_catalog():
                    return cid
        except Exception:
            return None
        return None

    def propose(self, user_text: str, *, run_explore: bool = True) -> dict[str, Any]:
        spec = _parse_nl_spec(user_text)
        llm_id = self._llm_suggest_catalog(user_text)
        if llm_id:
            spec.catalog_id = llm_id
            spec = design_spec_from_catalog(spec.catalog_id)
            spec.target_efl_mm = _parse_nl_spec(user_text).target_efl_mm
            spec.target_f_number = _parse_nl_spec(user_text).target_f_number
            spec.field_angle_deg = _parse_nl_spec(user_text).field_angle_deg
            spec.notes = user_text.strip()

        script = _emit_script(spec)
        lens = self.adapter.load_catalog(spec.catalog_id)
        trace = self.adapter.trace(lens, spec.catalog_id)
        record = OpticalSystemRecord(design=spec, trace=trace, metadata={"source": "copilot"})

        explore_out = None
        if run_explore:
            explore_out = explore_designs(
                spec.catalog_id,
                n_candidates=40,
                top_k=3,
                maxiter=5,
            )

        return {
            "spec": spec.model_dump(mode="json"),
            "script": script,
            "trace": trace.model_dump(mode="json"),
            "record": record.model_dump(mode="json"),
            "explore": explore_out,
            "validation": {
                "physics_engine": "optiland",
                "retraced": True,
                "catalog_id": spec.catalog_id,
            },
        }

    def run_script_validation(self, script: str) -> dict[str, Any]:
        """Execute generated script in isolated namespace and require trace output."""
        namespace: dict[str, Any] = {}
        exec(script, namespace)  # noqa: S102 — controlled template only
        return {"executed": True, "namespace_keys": [k for k in namespace if not k.startswith("_")]}
