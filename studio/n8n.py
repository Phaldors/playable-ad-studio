"""Export one ad config as an n8n workflow that calls the studio's own HTTP API: balance, gates, visual QA, then save and export, or auto-fix."""
from __future__ import annotations

import json

PREPARE = "Prepare Dynamic AdConfig"
BALANCE = "RL Auto-Balance (Q-Learning)"
QA = "36-Gate Strict Chrome QA"
VLM = "VLM Visual QA (Local Ollama)"
PASSED = "IF: QA + VLM Passed?"
SAVE = "Save Variant to Studio (A/B)"
EXPORT = "Export All 6 Ad Networks (.zip)"
AUTOFIX = "AI Auto-Fix Config (Fallback)"

# n8n expressions: the prepared config, with the parameters the balance step recommended
_BALANCED_CONFIG = (f"Object.assign({{}}, $('{PREPARE}').item.json.config, "
                    f"{{ params: $('{BALANCE}').item.json.params || $('{PREPARE}').item.json.config.params }})")
_CONFIG_BODY = "={{ JSON.stringify({ config: " + _BALANCED_CONFIG + " }) }}"
_BALANCE_BODY = "={{ JSON.stringify({ config: $json.config, action: 'auto', target: $json.target }) }}"
_SAVE_BODY = (f"={{{{ JSON.stringify({{ run_id: $('{PREPARE}').item.json.run_id, variant: $('{PREPARE}').item.json.variant, as_new: true, "
              f"config: {_BALANCED_CONFIG} }}) }}}}")
_AUTOFIX_BODY = "={{ JSON.stringify({ config: " + _BALANCED_CONFIG + ", audit: $json }) }}"


def _prepare_code(config: dict, run_id: str, variant: str) -> str:
    """JavaScript that starts from the exported config and applies the text and style overrides sent to the webhook."""
    return (
        f"const baseConfig = {json.dumps(config, ensure_ascii=False)};\n"
        "const incoming = ($input.first().json && ($input.first().json.body || $input.first().json)) || {};\n"
        "const cfg = JSON.parse(JSON.stringify(baseConfig));\n"
        "cfg.texts = cfg.texts || {};\n"
        "if (incoming.title) cfg.texts.title = String(incoming.title);\n"
        "if (incoming.hook) cfg.texts.hook = String(incoming.hook);\n"
        "if (incoming.cta) cfg.texts.cta = String(incoming.cta);\n"
        "if (incoming.win) cfg.texts.win = String(incoming.win);\n"
        "if (incoming.language) cfg.language = String(incoming.language);\n"
        "if (incoming.style) cfg.style = String(incoming.style);\n"
        "const target = incoming.target || 'sweet_spot';\n"
        f"return [{{ json: {{ config: cfg, target, run_id: {json.dumps(run_id)}, variant: {json.dumps(variant)} }} }}];"
    )


def _node(node_id: str, name: str, kind: str, version: float, position: list[int], parameters: dict) -> dict:
    return {"parameters": parameters, "id": node_id, "name": name, "type": f"n8n-nodes-base.{kind}", "typeVersion": version, "position": position}


def _post_node(node_id: str, name: str, position: list[int], url: str, body: str, **extra) -> dict:
    parameters = {"method": "POST", "url": url, "sendBody": True, "specifyBody": "json", "jsonBody": body, **extra}
    return _node(node_id, name, "httpRequest", 4.2, position, parameters)


def _passed_condition() -> dict:
    return {"conditions": {
        "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
        "combinator": "and",
        "conditions": [
            {"id": "cond-qa", "leftValue": f"={{{{ $('{QA}').item.json.all_pass }}}}", "rightValue": True,
             "operator": {"type": "boolean", "operation": "true", "singleValue": True}},
            {"id": "cond-vlm", "leftValue": "={{ $json.verdict }}", "rightValue": "FAIL", "operator": {"type": "string", "operation": "notEquals"}},
        ],
    }}


def _to(*names: str) -> list[dict]:
    return [{"node": name, "type": "main", "index": 0} for name in names]


def build_workflow(config: dict, run_id: str, variant: str, base_url: str) -> dict:
    api = f"{base_url}/api/tweak"
    title = (config.get("texts") or {}).get("title") or config.get("module") or "Playable"
    webhook = {"httpMethod": "POST", "path": f"playable-{config.get('module', 'ad')}", "responseMode": "lastNode"}
    as_file = {"response": {"response": {"responseFormat": "file"}}}
    nodes = [
        _node("node-manual", "Manual Test Trigger", "manualTrigger", 1, [160, 200], {}),
        _node("node-webhook", "UA Brief Webhook", "webhook", 2, [160, 380], webhook),
        _node("node-prep", PREPARE, "code", 2, [400, 290], {"jsCode": _prepare_code(config, run_id, variant)}),
        _post_node("node-rl", BALANCE, [640, 290], f"{api}/rl-balance", _BALANCE_BODY),
        _post_node("node-qa", QA, [880, 290], f"{api}/qa", _CONFIG_BODY),
        _post_node("node-vlm", VLM, [1120, 290], f"{api}/vlm-qa", _CONFIG_BODY),
        _node("node-if", PASSED, "if", 2, [1360, 290], _passed_condition()),
        _post_node("node-save", SAVE, [1620, 120], f"{api}/save", _SAVE_BODY),
        _post_node("node-zip", EXPORT, [1620, 270], f"{api}/export-zip", _CONFIG_BODY, options=as_file),
        _post_node("node-autofix", AUTOFIX, [1620, 420], f"{api}/vlm-fix", _AUTOFIX_BODY),
    ]
    connections = {source: {"main": [_to(target)]} for source, target in (
        ("Manual Test Trigger", PREPARE), ("UA Brief Webhook", PREPARE), (PREPARE, BALANCE), (BALANCE, QA), (QA, VLM), (VLM, PASSED))}
    connections[PASSED] = {"main": [_to(SAVE, EXPORT), _to(AUTOFIX)]}      # output 0 = passed, output 1 = failed
    return {"name": f"PlayableAdStudio — {title} (Dynamic RL + 36-Gate + VLM + IF)", "nodes": nodes, "connections": connections,
            "active": False, "settings": {"executionOrder": "v1"}, "meta": {"generatedBy": "PlayableAdStudio"}}
