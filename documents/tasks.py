
from celery import shared_task
from .models import DocumentRecord
from .services import generate_summary_with_retry
from .utils import extract_text_from_file


@shared_task
def process_document_async(doc_id):
    
    # Celery task to async extract text and generate an LLM summary with retry mechanisms.
    
    try:
        doc_record = DocumentRecord.objects.get(id=doc_id)
        file_path = doc_record.file.path

        # 1. Extract Text
        extracted_text = extract_text_from_file(file_path)

        if not extracted_text:
            doc_record.status = "failed"
            doc_record.failure_reason = "Document contains no readable text."
            doc_record.save()
            return

        doc_record.extracted_text = extracted_text

        # 2. Process with LLM using exponential backoff retry logic
        llm_result = generate_summary_with_retry(extracted_text)

        if "error" in llm_result:
            doc_record.status = "failed"
            doc_record.failure_reason = llm_result["error"]
            doc_record.save()
            return

        # 3. Store LLM Output
        doc_record.title = llm_result.get("title", doc_record.filename)
        doc_record.summary = llm_result.get("summary", "")
        doc_record.keywords = llm_result.get("keywords", [])
        doc_record.language = llm_result.get("language", "English")
        doc_record.word_count = llm_result.get("word_count", 0)
        doc_record.status = "completed"
        doc_record.save()

    except DocumentRecord.DoesNotExist:
        pass
    except Exception as e:
        try:
            doc_record = DocumentRecord.objects.get(id=doc_id)
            doc_record.status = "failed"
            doc_record.failure_reason = str(e)
            doc_record.save()
        except Exception:
            pass