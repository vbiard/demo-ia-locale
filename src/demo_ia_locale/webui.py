"""Configure Open WebUI for the demo (webui-setup).

Idempotent:
1. waits for Open WebUI, then signs in with the administrator account (creates it on a new instance);
2. registers the SQL tools as an MCP server;
3. creates or updates the "Ventes du café" model: the served model, with the
   SQL tools and the system prompt of src/demo_ia_locale/system_prompt.md.

    docker compose run --rm tools webui-setup
"""

import json
import os
import time
import urllib.error
import urllib.request
from importlib.resources import files

import demo_ia_locale.config  # noqa: F401  (loads .env on the host)

MCP_SERVER_ID = "cafe-sales"
MODEL_ID = "ventes-du-cafe"

SYSTEM_PROMPT = files("demo_ia_locale").joinpath("system_prompt.md").read_text()


class OpenWebUI:
    def __init__(self, url: str):
        self.url = url.rstrip("/")
        self.token = None

    def call(self, method: str, path: str, body=None):
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.url + path, data, headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"{method} {path}: {error.code} {error.read().decode()[:300]}") from None

    def wait(self, timeout_s: int = 600) -> None:
        """Wait until Open WebUI answers (it waits itself for the model server)."""
        deadline = time.monotonic() + timeout_s
        while True:
            try:
                self.call("GET", "/api/config")
                return
            except (OSError, RuntimeError):
                if time.monotonic() > deadline:
                    raise
                time.sleep(5)

    def sign_in(self, email: str, password: str) -> str:
        """Sign in, or create the administrator account on a new instance."""
        credentials = {"email": email, "password": password}
        if self.call("GET", "/api/config").get("onboarding"):
            result = self.call("POST", "/api/v1/auths/signup", {**credentials, "name": "Admin"})
            action = "created"
        else:
            result = self.call("POST", "/api/v1/auths/signin", credentials)
            action = "signed in"
        self.token = result["token"]
        return action


def mcp_connection(api_key: str) -> dict:
    return {
        "url": "http://sql-tools:8000/mcp",
        "path": "",
        "type": "mcp",
        "auth_type": "bearer",
        "key": api_key,
        "config": {"enable": True},
        "info": {
            "id": MCP_SERVER_ID,
            "name": "Ventes du café",
            "description": "Lecture seule de la base des ventes du café",
        },
    }


def model_form(base_model_id: str) -> dict:
    return {
        "id": MODEL_ID,
        "base_model_id": base_model_id,
        "name": "Ventes du café",
        "meta": {
            "description": "Questions en français sur les ventes du café, "
            "avec la requête SQL utilisée pour chaque réponse.",
            "toolIds": [f"server:mcp:{MCP_SERVER_ID}"],
            # Only the SQL tools: the built-in tools of Open WebUI (memory,
            # notes, search in past chats...) would fill the context of a
            # small model. Missing capabilities count as enabled.
            "capabilities": {
                "builtin_tools": False,
                "memory": False,
                "terminal": False,
                "code_interpreter": False,
                "web_search": False,
                "image_generation": False,
                "vision": False,
                "file_upload": False,
                "citations": True,
                "status_updates": True,
                "usage": True,
            },
            "suggestion_prompts": [
                {"content": "Quel est le chiffre d'affaires de 2023 ?"},
                {"content": "Quel article rapporte le plus ?"},
                {"content": "Combien de cafés ont été vendus à emporter ?"},
            ],
        },
        "params": {
            "system": SYSTEM_PROMPT,
            # The model calls the tools itself (tool calls of the API).
            "function_calling": "native",
            "temperature": 0.2,
        },
        "access_grants": None,
        "is_active": True,
    }


def main() -> None:
    webui = OpenWebUI(os.environ.get("WEBUI_URL", "http://localhost:3000"))
    webui.wait()
    action = webui.sign_in(os.environ["WEBUI_ADMIN_EMAIL"], os.environ["WEBUI_ADMIN_PASSWORD"])
    print(f"Administrator account {action}.")

    connection = mcp_connection(os.environ["SQL_TOOLS_API_KEY"])
    webui.call("POST", "/api/v1/configs/connectors/verify", connection)
    current = webui.call("GET", "/api/v1/configs/connectors")["TOOL_SERVER_CONNECTIONS"]
    others = [c for c in current if (c.get("info") or {}).get("id") != MCP_SERVER_ID]
    webui.call("POST", "/api/v1/configs/connectors", {"TOOL_SERVER_CONNECTIONS": [*others, connection]})
    print(f"MCP server {MCP_SERVER_ID} registered: {connection['url']}")

    form = model_form(os.environ.get("SERVED_MODEL_NAME", "assistant"))
    try:
        webui.call("GET", f"/api/v1/models/model?id={MODEL_ID}")
        exists = True
    except RuntimeError:
        exists = False
    webui.call("POST", "/api/v1/models/model/update" if exists else "/api/v1/models/create", form)
    print(f"Model {MODEL_ID} {'updated' if exists else 'created'}.")
