import re
import tiktoken

def clean_text(text: str) -> str:
    text = text.encode("utf-8", errors="ignore").decode("utf-8")
    text = re.sub(r'\s+', ' ', text)          # collapse whitespace
    text = re.sub(r'[^\x20-\x7E\u00A0-\uFFFF]', '', text)  # remove non-printable
    return text.strip()

def chunk_text(text: str, max_tokens: int = 300) -> list[str]:
    enc = tiktoken.get_encoding("cl100k_base")
    tokens = enc.encode(text)
    
    if len(tokens) <= max_tokens:
        return [text]
    
    # Split into sentences first, then group into chunks
    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks, current, current_tokens = [], [], 0
    
    for sentence in sentences:
        sentence_tokens = len(enc.encode(sentence))
        if current_tokens + sentence_tokens > max_tokens and current:
            chunks.append(" ".join(current))
            current, current_tokens = [], 0
        current.append(sentence)
        current_tokens += sentence_tokens
    
    if current:
        chunks.append(" ".join(current))
    
    return chunks