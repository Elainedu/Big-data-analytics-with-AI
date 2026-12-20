from django.contrib import admin

from .models import StreamPayload


@admin.register(StreamPayload)
class StreamPayloadAdmin(admin.ModelAdmin):
    list_display = ("key", "source_file", "updated_at")
    search_fields = ("key",)
