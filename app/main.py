import pandas as pd
import json
import os
from app.scrapper import scrape_reviews
from app.engine import analyze_review
from dotenv import load_dotenv

load_dotenv()

def main():
    product_url  = input("Enter Flipkart product URL: ").strip()
    product_name = input("Enter product name: ").strip()
    output_json  = "output/results.json"
    output_csv   = "output/results.csv"
    max_pages    = 3

    os.makedirs("output", exist_ok=True)

    print(f"[1/3] Scraping reviews from Flipkart...")
    reviews = scrape_reviews(product_url, max_pages=max_pages)
    print(f"  → Found {len(reviews)} reviews")

    if not reviews:
        print("[Error] No reviews scraped. Check the URL or CSS selectors.")
        return

    print(f"[2/3] Analysing reviews with LLM...")
    results = []

    for i, review in enumerate(reviews):
        print(f"  → Review {i+1}/{len(reviews)}", end="\r")
        analysis = analyze_review(review)

        row = {
            "rating":          review.rating,
            "title":           review.title,
            "body":            review.body,
            "date":            review.date,
            "pros":            analysis.pros            if analysis else [],
            "cons":            analysis.cons            if analysis else [],
            "sentiment_score": analysis.sentiment_score if analysis else None,
            "overall_verdict": analysis.overall_verdict if analysis else "Analysis failed"
        }
        results.append(row)

    print(f"\n[3/3] Saving results...")

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    df = pd.DataFrame(results)
    df["pros"] = df["pros"].apply(lambda x: " | ".join(x))
    df["cons"] = df["cons"].apply(lambda x: " | ".join(x))
    df.to_csv(output_csv, index=False)

    print(f"  → Saved to {output_json} and {output_csv}")
    print(f"\n✅ Done! Processed {len(results)} reviews.")

if __name__ == "__main__":
    main()