

from rest_framework import serializers
from .models import DocumentRecord


class DocumentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, value):
        ext = value.name.split(".")[-1].lower()
        if ext not in ["pdf", "docx", "txt"]:
            raise serializers.ValidationError(
                "Invalid file type. Only PDF, DOCX, and TXT files are supported."
            )
        return value


class DocumentDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRecord
        fields = [
            "id",
            "filename",
            "file_type",
            "status",
            "failure_reason",
            "title",
            "summary",
            "keywords",
            "language",
            "word_count",
            "extracted_text",
            "created_at",
            "updated_at",
        ]


class DocumentListSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRecord
        fields = ["id", "filename", "file_type", "status", "title", "created_at"]