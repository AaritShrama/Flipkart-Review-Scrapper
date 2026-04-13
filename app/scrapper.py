from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from app.models import Review
import time

def get_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def scrape_reviews(product_url: str, max_pages: int = 3) -> list[Review]:
    if "/p/" in product_url:
        review_url = product_url.replace("/p/", "/product-reviews/")
    else:
        review_url = product_url

    driver = get_driver()
    all_reviews = []

    try:
        for page in range(1, max_pages + 1):
            url = f"{review_url}&page={page}"
            print(f"  → Fetching page {page}: {url}")
            driver.get(url)
            time.sleep(4)

            soup = BeautifulSoup(driver.page_source, "html.parser")

            containers = soup.find_all("div", class_=lambda c: c and "r-z2wwpe" in c and "r-eqz5dr" in c)

            print(f"  → Found {len(containers)} containers on page {page}")

            if not containers:
                break

            for item in containers:
                try:
                    
                    full_text = item.get_text(separator="|", strip=True)
                    parts = full_text.split("|")

                    rating_str = parts[0].replace("•", "").strip().split("•")[0].strip()
                    try:
                        rating = int(float(rating_str))
                    except:
                        rating = 0

                    title_tag = item.find("span", class_="css-1jxf684")
                    title = title_tag.text.strip() if title_tag else "No title"

                    # Date
                    date_tag = item.find("div", class_=lambda c: c and "r-3s2u2q" in c)
                    date = date_tag.text.strip() if date_tag else None

                    # Body: longest text chunk in the container
                    all_texts = [t.strip() for t in item.stripped_strings if len(t.strip()) > 40]
                    body = max(all_texts, key=len) if all_texts else "No body"

                    if rating > 0 and title != "No title":
                        all_reviews.append(Review(
                            rating=rating,
                            title=title,
                            body=body,
                            date=date
                        ))
                except Exception as e:
                    print(f"  [parse error] {e}")
                    continue

    finally:
        driver.quit()

    return all_reviews