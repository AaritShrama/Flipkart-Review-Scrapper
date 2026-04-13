# Flipkart Review Scrapper 🛒🤖

A Python application that autonomously scrapes customer reviews from any Flipkart 
product page and uses a Large Language Model (LLM) to perform structured sentiment 
analysis on each review — extracting pros, cons, sentiment scores, and verdicts.

Built as part of the AI Engineer Intern Assignment (MC106).

---

## Overview

E-commerce platforms like Flipkart contain thousands of customer reviews for each 
product. Manually reading and summarising these reviews is time-consuming. This 
application automates the entire pipeline:

User provides URL → Scrape Reviews → Clean & Preprocess → LLM Analysis → Save Output

The result is a structured CSV and JSON file containing the original review alongside 
AI-generated insights for every review on the product page.

---

## Features

- 🔗 Accepts any Flipkart product URL as input at runtime
- 🤖 Bypasses Flipkart's bot detection using a real Selenium-controlled browser
- 📄 Scrapes reviews across multiple pages automatically
- 🧹 Cleans and preprocesses raw text (encoding fixes, whitespace, token chunking)
- 🧠 Sends each review to an LLM for structured JSON analysis
- 📊 Saves output as both CSV and JSON
- 🔁 Handles API rate limits gracefully with exponential backoff retry logic

---

## Project Structure

Flipkart-Review-Scrapper/
├── app/
│   ├── init.py        # Marks app as a Python package
│   ├── models.py          # Pydantic data models (Review, SummaryResponse)
│   ├── scrapper.py        # Selenium + BeautifulSoup scraping logic
│   ├── engine.py          # Groq LLM API interaction and analysis
│   ├── utils.py           # Text cleaning and token-aware chunking
│   └── main.py            # Entry point — orchestrates the full pipeline
├── output/                # Generated at runtime (gitignored)
│   ├── results.csv
│   └── results.json
├── .env                   # Secret keys (gitignored)
├── .env.example           # Template for environment variables
├── .gitignore
├── requirements.txt
└──

---

## Working Mechanism

The application is divided into four distinct stages. Here is a detailed breakdown 
of each:

---

### Stage 1 — Input & URL Handling (`main.py`)

When the application starts, it prompts the user to enter a Flipkart product URL 
and a product name

The URL is passed directly to the scraper. The scraper automatically converts 
product page URLs to review page URLs by replacing `/p/` with `/product-reviews/` 
in the URL path — so the user does not need to manually find the reviews page.

---

### Stage 2 — Web Scraping (`scrapper.py`)

This is the most technically complex part of the application.

#### Why Selenium?
Flipkart uses aggressive bot detection. Simple HTTP request libraries like `httpx` 
or `requests` receive a CAPTCHA page ("Are you a human? Confirming...") instead of 
actual content. Selenium controls a real Google Chrome browser instance, making 
the traffic indistinguishable from a real user.

#### Anti-Detection Measures
The scraper applies several techniques to avoid being flagged as a bot:

```python
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option("useAutomationExtension", False)
driver.execute_script(
    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
)
```

- `AutomationControlled` flag is disabled so the browser does not advertise 
  itself as automated
- The `navigator.webdriver` JavaScript property is overridden to `undefined`, 
  which is what a real browser returns
- The Chrome automation extension is disabled

#### Pagination
The scraper loops through pages 1 to `max_pages` (default: 3), constructing 
paginated URLs by appending `&page=N` to the review URL. It stops early if no 
review containers are found on a page, avoiding unnecessary requests.

#### HTML Parsing
After Selenium loads each page, the full rendered HTML is passed to BeautifulSoup. 
The scraper identifies review containers using Flipkart's current CSS class 
structure and extracts:

- **Rating** — numeric star rating (1–5)
- **Title** — the short headline of the review
- **Body** — the full review text
- **Date** — when the review was posted

Each extracted review is validated and stored as a `Review` Pydantic model.

---

### Stage 3 — Text Preprocessing (`utils.py`)

Before sending reviews to the LLM, raw text is cleaned and prepared:

#### `clean_text()`
- Re-encodes text as UTF-8, dropping any invalid bytes that cause encoding errors
- Collapses multiple whitespace characters (spaces, tabs, newlines) into single spaces
- Strips non-printable characters outside standard Unicode ranges

#### `chunk_text()`
LLMs have a maximum context window (token limit). Very long reviews could exceed 
this limit and cause API errors. The chunker:

1. Uses `tiktoken` (OpenAI's tokeniser) to count tokens in the review text
2. If the review fits within `max_tokens` (default: 300), it is returned as-is
3. If it is too long, the text is split into sentences using regex
4. Sentences are grouped into chunks that each fit within the token limit
5. The engine uses the first two chunks (most relevant content) for analysis

---

### Stage 4 — LLM Analysis (`engine.py`)

Each cleaned review is sent to the Groq API for structured analysis.

#### Model
The application uses **Llama 3.3 70B Versatile** hosted on Groq's inference 
infrastructure. Groq provides an OpenAI-compatible API, meaning the standard 
`openai` Python client works by simply changing the base URL and API key.

#### Prompt Design
The system prompt instructs the model to act as a review analyst and return 
**only a raw JSON object** with no additional text, markdown, or explanation:
You are a review analyst. Given a product review, extract:

pros: up to 3 positive points (list of strings)
cons: up to 3 negative points (list of strings)
sentiment_score: float from 0.0 (very negative) to 1.0 (very positive)
overall_verdict: one sentence summary

Setting `temperature=0.3` keeps the output focused and consistent rather than 
creative or variable.

#### Response Parsing
The model's response is parsed with `json.loads()`. The extracted fields are 
validated and stored in a `SummaryResponse` Pydantic model.

#### Error Handling & Retry Logic
The engine handles three categories of errors:

| Error Type | Handling |
|------------|----------|
| `json.JSONDecodeError` | Retries the request (model occasionally returns malformed JSON) |
| Rate limit (429) | Exponential backoff — waits 1s, then 2s, then 4s between retries |
| Other API errors | Logs the error and skips the review (returns `None`) |

If all retries are exhausted, the review is saved with `"Analysis failed"` as 
the verdict, ensuring the pipeline never crashes mid-run.

---

### Stage 5 — Output (`main.py`)

After all reviews are processed, results are saved in two formats:

#### `output/results.json`
Full structured data preserving list types for pros and cons:
```json
[
  {
    "rating": 5,
    "title": "Value for money",
    "body": "Great picture quality and sound...",
    "date": "· 11 months ago",
    "pros": ["Good picture quality", "Great sound", "Budget friendly"],
    "cons": [],
    "sentiment_score": 1.0,
    "overall_verdict": "Excellent product at a great price."
  }
]
```

#### `output/results.csv`
Flattened format for easy viewing in Excel or Pandas. Lists are joined with ` | `:


---

## Setup & Installation

### Prerequisites
- Python 3.10 or higher
- Google Chrome installed
- A free Groq API key from [console.groq.com](https://console.groq.com)

### 1. Clone the repository
```bash
git clone https://github.com/AaritShrama/Flipkart-Review-Scrapper.git
cd Flipkart-Review-Scrapper
```

### 2. Create and activate a virtual environment
```bash
python -m venv myenv

# Windows
myenv\Scripts\activate

# Mac/Linux
source myenv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
```
Open `.env` and add your Groq API key:

---

## Running the App

```bash
python -m app.main
```

> A Chrome window will open automatically during scraping — this is expected. 
> Do not close it. It will close itself once scraping is complete.

---

## Output Format

| Column | Description |
|--------|-------------|
| `rating` | Star rating given by the reviewer (1–5) |
| `title` | Short headline of the review |
| `body` | Full review text |
| `date` | Date the review was posted |
| `pros` | Positive points extracted by LLM (pipe-separated in CSV) |
| `cons` | Negative points extracted by LLM (pipe-separated in CSV) |
| `sentiment_score` | Float from 0.0 (very negative) to 1.0 (very positive) |
| `overall_verdict` | One-sentence AI-generated summary of the review |

---

## Design Choices

| Decision | Reason |
|----------|--------|
| Selenium over requests/httpx | Flipkart blocks HTTP-only scrapers with CAPTCHA |
| Groq over OpenAI | Free tier available, faster inference, OpenAI-compatible API |
| Llama 3.3 70B | Best balance of instruction-following and speed on Groq |
| Pydantic models | Enforces data structure and catches bad data early |
| tiktoken chunking | Prevents token limit errors on long reviews |
| JSON-only prompt | Eliminates need to parse markdown code blocks from LLM response |
| Exponential backoff | Industry-standard approach to handling API rate limits |

---

## Limitations

- Flipkart's CSS class names change periodically — if scraping returns 0 reviews, 
  inspect the page and update selectors in `scrapper.py`
- Some reviews have no written body text (users only select product variant specs) 
  — these are analysed with limited context
- Free Groq tier rate limits may cause occasional "Analysis failed" entries
- Selenium requires Google Chrome installed locally
- The scraper is limited to Flipkart and will not work on other e-commerce sites 
  without modification

---

## Tech Stack

| Tool | Purpose |
|------|---------|
| Python 3.11 | Core language |
| Selenium | Browser automation for scraping |
| WebDriver Manager | Auto-manages ChromeDriver installation |
| BeautifulSoup4 | HTML parsing |
| Groq API | LLM inference (Llama 3.3 70B) |
| Pydantic | Data validation and modelling |
| Pandas | Structured CSV output |
| tiktoken | Token counting and chunking |
| python-dotenv | Environment variable management |

---

## Authors

**Aarit Sharma**  

