"""Database models for app_stream."""

from django.db import models


class StreamPayload(models.Model):
    """
    Key-value payload storage for stream dashboard data.

    - key: logical field name used by frontend JSON.
    - value_text: JSON string payload.
    - source_file: source dataset name used for last sync.
    - updated_at: last update timestamp.
    """

    key = models.CharField(max_length=120, unique=True)
    value_text = models.TextField()
    source_file = models.CharField(max_length=255, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Keep deterministic ordering when listing rows.
        ordering = ["key"]

    def __str__(self):
        return self.key
