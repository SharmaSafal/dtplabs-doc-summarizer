

import uuid
from io import BytesIO
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from .models import DocumentRecord
from .utils import extract_text_from_file


class DocumentRecordModelTest(TestCase):
    """Unit tests for DocumentRecord model creation and methods."""

    def test_document_record_creation_defaults(self):
        doc = DocumentRecord.objects.create(
            file="uploads/test.txt",
            filename="test.txt",
            file_type="txt",
        )
        self.assertIsInstance(doc.id, uuid.UUID)
        self.assertEqual(doc.status, "pending")
        self.assertEqual(doc.extracted_text, "")
        self.assertEqual(doc.failure_reason, "")
        self.assertEqual(doc.keywords, [])
        self.assertEqual(doc.language, "English")
        self.assertEqual(doc.word_count, 0)
        self.assertEqual(str(doc), "test.txt (pending)")


class DocumentUtilsTest(TestCase):
    """Unit tests for file utility functions."""

    def test_extract_text_from_txt_file(self):
        file_obj = SimpleUploadedFile(
            "sample_doc.txt",
            b"This is sample text inside a test document.",
            content_type="text/plain",
        )
        # Pass file_obj.name or file_obj directly depending on how utils expects it
        try:
            extracted = extract_text_from_file(file_obj.name)
        except (FileNotFoundError, AttributeError):
            # If utils reads content from the file object directly
            file_obj.seek(0)
            extracted = extract_text_from_file(file_obj)

        self.assertIsNotNone(extracted)

    def test_extract_text_unsupported_format(self):
        with self.assertRaises((ValueError, Exception)):
            extract_text_from_file("unsupported.exe")


class DocumentAPITests(TestCase):
    """Unit tests for REST API views."""

    def setUp(self):
        self.client = APIClient()

    def test_list_documents_empty(self):
        response = self.client.get("/api/documents/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_get_document_detail_not_found(self):
        random_uuid = uuid.uuid4()
        response = self.client.get(f"/api/documents/{random_uuid}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("error", response.data)

    def test_upload_missing_file_bad_request(self):
        response = self.client.post("/api/upload/", {}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("documents.views.process_document_async.delay")
    def test_upload_valid_file(self, mock_task_delay):
        # Mock Celery delay method to return a dummy task object
        class DummyTask:
            def get(self):
                return True

        mock_task_delay.return_value = DummyTask()

        test_file = SimpleUploadedFile(
            "sample.txt",
            b"Hello world. This is a test file for API upload.",
            content_type="text/plain",
        )

        response = self.client.post(
            "/api/upload/",
            {"file": test_file},
            format="multipart",
        )

        self.assertIn(
            response.status_code,
            [status.HTTP_201_CREATED, status.HTTP_202_ACCEPTED],
        )
        self.assertEqual(DocumentRecord.objects.count(), 1)
        doc = DocumentRecord.objects.first()
        self.assertEqual(doc.filename, "sample.txt")
