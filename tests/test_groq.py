import os
import re
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")


def safe_error_detail(error):
    detail = str(error)

    for name, value in os.environ.items():
        if value and re.search(
            r"(?:API_KEY|ACCESS_KEY|PRIVATE_KEY|SECRET|TOKEN|PASSWORD|CREDENTIAL)",
            name,
            re.IGNORECASE,
        ):
            detail = detail.replace(value, "[REDACTED]")

    detail = re.sub(
        r"(?i)(authorization\s*[:=]\s*(?:bearer\s+)?|bearer\s+)[^\s,;\"']+",
        r"\1[REDACTED]",
        detail,
    )
    detail = re.sub(
        r"\b(?:gsk_[A-Za-z0-9_-]+|AIza[A-Za-z0-9_-]+|sk-[A-Za-z0-9_-]+)\b",
        "[REDACTED]",
        detail,
    )
    return detail[:1000]


if not api_key:
    print("ERROR: GROQ_API_KEY was not found in .env")
    raise SystemExit

try:
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1",
        max_retries=0
    )

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "user",
                "content": "Hi! Introduce yourself in one sentence."
            }
        ]
    )

    print("\nGROQ SUCCESS!")
    print(response.choices[0].message.content)

except Exception as error:
    print("\nGROQ FAILED!")
    print("Error type:", type(error).__name__)
    print("Error:", safe_error_detail(error))
