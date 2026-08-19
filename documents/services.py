
import time
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app import generate_summary


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
def generate_summary_with_retry(text: str) -> dict:
    # auto atempt 3 times
    result = generate_summary(text)
    
    # error 
    if "error" in result and "transient" in result["error"].lower():
        raise RuntimeError(result["error"])
        
    return result


def stream_summary_generator(text: str):
    
    # Simulates streaming text tokens from the generated summary chunk-by-chunk.
    summary_data = generate_summary_with_retry(text)
    summary_text = summary_data.get("summary", "")

    if not summary_text and "error" in summary_data:
        yield f"data: {{\"error\": \"{summary_data['error']}\"}}\n\n"
        return

    # Stream out words/chunks incrementally
    words = summary_text.split(" ")
    for word in words:
        yield f"data: {word} \n\n"
        time.sleep(0.05)  # Slight delay to simulate live streaming output