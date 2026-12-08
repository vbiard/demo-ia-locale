"""Evaluate the SQL agent on questions with known answers (sql-eval).

Runs the same agent as the "Ventes du café" model of Open WebUI (same
system prompt, same MCP tools, same served model), but directly against
vLLM and the sql-tools server, so the evaluation does not depend on the
interface. For each question, a reference query gives the expected values,
which must all appear in the final answer.

    uv run sql-eval                 # on the host, with the URLs of .env
    uv run sql-eval --only 1 4      # some questions only
"""

import argparse
import asyncio
import json
import logging
import os
import re
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from demo_ia_locale.config import PROJECT_DIR
from demo_ia_locale.sql_tools import run_query
from demo_ia_locale.webui import SYSTEM_PROMPT

MAX_TURNS = 6


@dataclass
class Question:
    text: str
    # Reference query: each value of its first row must appear in the answer.
    reference: str
    # Accepted spellings of a text value (for example the French name).
    synonyms: dict = field(default_factory=dict)


ITEMS_FR = {"Cake": ["gâteau", "cake"], "Coffee": ["café", "coffee"], "Cookie": ["cookie"],
            "Juice": ["jus", "juice"], "Salad": ["salade", "salad"], "Sandwich": ["sandwich"],
            "Smoothie": ["smoothie"], "Tea": ["thé", "tea"]}
MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
             "septembre", "octobre", "novembre", "décembre"]

QUESTIONS = [
    Question("Quel est le chiffre d'affaires total de 2023 ?",
             "SELECT sum(total_amount) FROM sales"),
    Question("Combien de ventes ont été enregistrées ?",
             "SELECT count(*) FROM sales"),
    Question("Quel est le montant moyen d'une vente ?",
             "SELECT round(avg(total_amount), 2) FROM sales"),
    Question("Quel article a rapporté le plus ?",
             "SELECT item FROM sales GROUP BY item ORDER BY sum(total_amount) DESC LIMIT 1",
             ITEMS_FR),
    Question("Combien de cafés ont été vendus en 2023, en nombre d'unités ?",
             "SELECT sum(quantity) FROM sales WHERE item = 'Coffee'"),
    Question("Quel a été le chiffre d'affaires de juin 2023 ?",
             "SELECT sum(total_amount) FROM sales WHERE transaction_date >= '2023-06-01' "
             "AND transaction_date < '2023-07-01'"),
    Question("Quel mois a compté le plus de ventes ?",
             "SELECT extract(month FROM transaction_date)::int FROM sales "
             "GROUP BY 1 ORDER BY count(*) DESC LIMIT 1",
             {str(i + 1): [m] for i, m in enumerate(MONTHS_FR)}),
    Question("Combien de ventes ont été payées en espèces ?",
             "SELECT count(*) FROM sales WHERE payment_method = 'Cash'"),
    Question("Combien de ventes ont été faites à emporter ?",
             "SELECT count(*) FROM sales WHERE location = 'Takeaway'"),
    Question("Combien de ventes n'ont pas de moyen de paiement renseigné ?",
             "SELECT count(*) FROM sales WHERE payment_method IS NULL"),
    Question("Combien de lignes du fichier d'origine ont été rejetées ?",
             "SELECT count(*) FROM sales_rejects"),
    Question("Quel est le prix d'un smoothie ?",
             "SELECT unit_price FROM menu_items WHERE item = 'Smoothie'"),
]


def numbers_in(text: str) -> list[float]:
    """Numbers written in an answer, in French or English format."""
    text = re.sub(r"(?<=\d)[\s  ](?=\d{3}\b)", "", text)  # 80 041,50
    values = []
    for match in re.findall(r"-?\d+(?:[.,]\d+)?", text):
        values.append(float(match.replace(",", ".")))
    return values


def expected_found(answer: str, value, synonyms: dict) -> bool:
    if isinstance(value, (int, float)) and str(value) not in synonyms:
        return any(abs(n - value) < 0.006 for n in numbers_in(answer))
    words = synonyms.get(str(value), [str(value)])
    return any(word.lower() in answer.lower() for word in words)


def chat(url: str, api_key: str, model: str, messages: list, tools: list) -> dict:
    body = {"model": model, "messages": messages, "tools": tools, "temperature": 0.2}
    request = urllib.request.Request(
        f"{url.rstrip('/')}/v1/chat/completions", json.dumps(body).encode(),
        {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
    )
    with urllib.request.urlopen(request, timeout=900) as response:
        return json.load(response)["choices"][0]["message"]


async def ask(session: ClientSession, tools: list, question: Question, args) -> dict:
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question.text}]
    queries = []
    start = time.perf_counter()
    for _ in range(MAX_TURNS):
        message = await asyncio.to_thread(chat, args.vllm_url, args.vllm_key, args.model, messages, tools)
        calls = message.get("tool_calls") or []
        messages.append({"role": "assistant", "content": message.get("content"),
                         **({"tool_calls": calls} if calls else {})})
        if not calls:
            break
        for call in calls:
            arguments = json.loads(call["function"]["arguments"] or "{}")
            result = await session.call_tool(call["function"]["name"], arguments)
            output = result.content[0].text if result.content else ""
            queries.append({"query": arguments.get("query"), "error": "error" in json.loads(output or "{}")})
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": output})
    answer = messages[-1].get("content") or ""
    expected = run_query(question.reference)["rows"][0]
    return {
        "question": question.text,
        "answer": answer,
        "queries": queries,
        "expected": expected,
        "correct": all(expected_found(answer, value, question.synonyms) for value in expected),
        "duration_s": round(time.perf_counter() - start, 1),
    }


async def evaluate(args) -> list[dict]:
    headers = {"Authorization": f"Bearer {args.mcp_key}"}
    async with httpx2.AsyncClient(headers=headers, timeout=60) as http:
        async with streamable_http_client(args.mcp_url, http_client=http) as (read, write, *_):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = [{"type": "function", "function": {
                    "name": tool.name, "description": tool.description,
                    "parameters": tool.input_schema}} for tool in (await session.list_tools()).tools]
                results = []
                for number, question in enumerate(QUESTIONS, 1):
                    if args.only and number not in args.only:
                        continue
                    result = await ask(session, tools, question, args)
                    results.append({"number": number, **result})
                    status = "OK " if result["correct"] else "NOK"
                    errors = sum(q["error"] for q in result["queries"])
                    print(f"{number:>2} {status} {result['duration_s']:>6.1f} s  "
                          f"{len(result['queries'])} query(ies), {errors} error(s)  {question.text}")
                    if not result["correct"]:
                        print(f"       expected {result['expected']}, answer: {result['answer'][:200]!r}")
                return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the SQL agent on questions with known answers.")
    parser.add_argument("--vllm-url", default=os.environ.get("VLLM_URL", f"http://localhost:{os.environ.get('VLLM_PORT', '8000')}"))
    parser.add_argument("--vllm-key", default=os.environ.get("VLLM_API_KEY", ""))
    parser.add_argument("--model", default=os.environ.get("SERVED_MODEL_NAME", "assistant"))
    parser.add_argument("--mcp-url", default=os.environ.get("SQL_TOOLS_URL", f"http://localhost:{os.environ.get('SQL_TOOLS_PORT', '8001')}/mcp"))
    parser.add_argument("--mcp-key", default=os.environ.get("SQL_TOOLS_API_KEY", ""))
    parser.add_argument("--only", type=int, nargs="*", help="numbers of the questions to ask")
    args = parser.parse_args()

    # One log line per MCP request otherwise.
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    results = asyncio.run(evaluate(args))
    correct = sum(r["correct"] for r in results)
    print(f"\n{correct}/{len(results)} correct answers, model {args.model}.")
    out_dir = PROJECT_DIR / "results"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"sql-eval-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps({"model": args.model, "correct": correct, "total": len(results),
                               "results": results}, indent=2, ensure_ascii=False) + "\n")
    print(f"Details: {out.relative_to(PROJECT_DIR)}")
