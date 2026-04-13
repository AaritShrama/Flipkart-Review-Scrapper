import time
import os
import json
from groq import Groq
from app.models import Review, SummaryResponse
from app.utils import clean_text, chunk_text
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SYSTEM_PROMPT = """You are a review analyst. Given a product review, extract:
- pros: up to 3 positive points (list of strings)
- cons: up to 3 negative points (list of strings)
- sentiment_score: float from 0.0 (very negative) to 1.0 (very positive)
- overall_verdict: one sentence summary

Respond ONLY as a JSON object with keys: pros, cons, sentiment_score, overall_verdict.
No markdown, no backticks, just raw JSON."""

def analyze_review(review: Review, retries: int = 3) -> SummaryResponse | None:
    text = clean_text(f"Rating: {review.rating}/5\nTitle: {review.title}\nReview: {review.body}")
    chunks = chunk_text(text)
    combined_text = " ".join(chunks[:2])

    for attempt in range(retries):
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": combined_text}
                ],
                temperature=0.3,
                max_tokens=300
            )

            raw = response.choices[0].message.content.strip()
            data = json.loads(raw)

            return SummaryResponse(
                product_name="",
                pros=data.get("pros", []),
                cons=data.get("cons", []),
                sentiment_score=float(data.get("sentiment_score", 0.5)),
                overall_verdict=data.get("overall_verdict", "")
            )

        except json.JSONDecodeError:
            print(f"[Warning] JSON parse failed on attempt {attempt+1}")
        except Exception as e:
            if "rate_limit" in str(e).lower():
                wait = 2 ** attempt
                print(f"[Rate limit] Waiting {wait}s...")
                time.sleep(wait)
            else:
                print(f"[API Error] {e}")
                break

    return None