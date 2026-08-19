

from django.http import StreamingHttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import DocumentRecord
from .serializers import (
    DocumentDetailSerializer,
    DocumentListSerializer,
    DocumentUploadSerializer,
)
from .services import stream_summary_generator
from .tasks import process_document_async


class DocumentUploadView(APIView):
    def post(self, request):
        serializer = DocumentUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        uploaded_file = serializer.validated_data["file"]
        ext = uploaded_file.name.split(".")[-1].lower()

        # 1. Create database record
        doc_record = DocumentRecord.objects.create(
            file=uploaded_file,
            filename=uploaded_file.name,
            file_type=ext,
            status="pending",
        )

        # 2. Execute background task and wait for result
        task = process_document_async.delay(str(doc_record.id))
        task.get()  # Block until the background processing completes

        # 3. Refresh record from DB with generated summary
        doc_record.refresh_from_db()

        if doc_record.status == "failed":
            return Response(
                {
                    "error": "Processing failed",
                    "details": doc_record.failure_reason,
                    "document_id": str(doc_record.id),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            DocumentDetailSerializer(doc_record).data,
            status=status.HTTP_201_CREATED,
        )


class DocumentStreamSummaryView(APIView):
    """
    Streams the summary response token-by-token using Server-Sent Events (SSE).
    """

    def post(self, request, pk):
        try:
            document = DocumentRecord.objects.get(pk=pk)
        except DocumentRecord.DoesNotExist:
            return Response(
                {"error": "Document not found"}, status=status.HTTP_404_NOT_FOUND
            )

        if not document.extracted_text:
            return Response(
                {"error": "No extracted text available for streaming summary."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response = StreamingHttpResponse(
            stream_summary_generator(document.extracted_text),
            content_type="text/event-stream",
        )
        response["Cache-Control"] = "no-cache"
        return response


class DocumentListView(APIView):
    def get(self, request):
        documents = DocumentRecord.objects.all().order_by("-created_at")
        serializer = DocumentListSerializer(documents, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class DocumentDetailView(APIView):
    def get(self, request, pk):
        try:
            document = DocumentRecord.objects.get(pk=pk)
        except DocumentRecord.DoesNotExist:
            return Response(
                {"error": "Document not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = DocumentDetailSerializer(document)
        return Response(serializer.data, status=status.HTTP_200_OK)