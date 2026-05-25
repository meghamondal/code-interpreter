from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from io import StringIO
import sys
import traceback
import os
import requests

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

AIPIPE_TOKEN = os.getenv("AIPIPE_TOKEN")

class CodeRequest(BaseModel):
    code: str

def execute_python_code(code: str):

    old_stdout = sys.stdout
    sys.stdout = StringIO()

    try:
        exec(code)
        output = sys.stdout.getvalue()

        return {
            "success": True,
            "output": output
        }

    except Exception:

        output = traceback.format_exc()

        return {
            "success": False,
            "output": output
        }

    finally:
        sys.stdout = old_stdout

def analyze_error_with_ai(code: str, tb: str):

    prompt = f"""
Analyze this Python code and traceback.

CODE:
{code}

TRACEBACK:
{tb}

Return ONLY JSON in this format:
{{"error_lines":[line_numbers]}}
"""

    response = requests.post(
        "https://aipipe.org/openrouter/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {AIPIPE_TOKEN}",
            "Content-Type": "application/json"
        },
        json={
            "model": "openai/gpt-4.1-nano",
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }
    )

    data = response.json()

    if "choices" not in data:
        print(data)
        return []
    text = data["choices"][0]["message"]["content"]

    try:
        import json
        parsed = json.loads(text)
        return parsed.get("error_lines", [])
    except:
        return []

@app.post("/code-interpreter")
def code_interpreter(req: CodeRequest):

    result = execute_python_code(req.code)

    if result["success"]:

        return {
            "error": [],
            "result": result["output"]
        }

    lines = analyze_error_with_ai(
        req.code,
        result["output"]
    )

    return {
        "error": lines,
        "result": result["output"]
    }