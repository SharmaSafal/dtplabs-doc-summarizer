

import re
from typing import Any, Dict
from pydantic import BaseModel, Field
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer


class StructuredSummary(BaseModel):
    title: str = Field(description="Derived title from text")
    summary: str = Field(description="Local Transformer summary")
    keywords: list[str] = Field(description="Top keywords extracted")
    word_count: int = Field(description="Word count of input text")


MODEL_NAME = "sshleifer/distilbart-cnn-12-6"
_MODEL = None
_TOKENIZER = None


def get_model():
    """Loads tokenizer and model into memory once."""
    global _MODEL, _TOKENIZER
    if _MODEL is None or _TOKENIZER is None:
        print("[INFO] Loading local model into memory...")
        _TOKENIZER = AutoTokenizer.from_pretrained(MODEL_NAME)
        _MODEL = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)
    return _MODEL, _TOKENIZER


def extract_keywords(text: str, top_n: int = 5) -> list[str]:
    stops = {"a", "an", "the", "is", "are", "was", "were", "and", "or", "in", "on", "to", "for", "of", "with", "by", "it", "this", "that"}
    words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
    filtered = [w for w in words if w not in stops]
    freq = {}
    for w in filtered:
        freq[w] = freq.get(w, 0) + 1
    return [w[0] for w in sorted(freq.items(), key=lambda x: x[1], reverse=True)[:top_n]]


def generate_summary(text: str) -> Dict[str, Any]:
    if not text or not text.strip():
        return {"error": "Input text is empty."}

    words = text.split()
    word_count = len(words)

    try:
        model, tokenizer = get_model()
        
        # Simple length calculations
        max_len = min(130, max(30, int(word_count * 0.6)))
        min_len = min(20, max(10, int(word_count * 0.2)))

        inputs = tokenizer(text, max_length=1024, truncation=True, return_tensors="pt")
        summary_ids = model.generate(
            inputs["input_ids"],
            max_length=max_len,
            min_length=min_len,
            no_repeat_ngram_size=3,
            early_stopping=True
        )
        summary_text = tokenizer.decode(summary_ids[0], skip_special_tokens=True).strip()

        # First line or title derivation
        first_line = re.split(r"[.\n]", text.strip())[0].strip()
        title = (first_line[:57] + "...") if len(first_line) > 60 else first_line

        output = StructuredSummary(
            title=title if title else "Document Summary",
            summary=summary_text,
            keywords=extract_keywords(text),
            word_count=word_count
        )
        return output.model_dump()

    except Exception as e:
        return {"error": str(e)}