from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from .data_store import get_stream_backend, get_stream_payload, sync_csv_to_backend


def home(request):
    """Render app_stream dashboard page."""
    return render(request, "app_stream/home.html")


@csrf_exempt
def api_get_stream_data(request):
    """
    Return stream payload as JSON.

    Data source is selected backend (MongoDB/SQLite).
    If backend payload is missing, data_store will auto-sync from CSV seed.
    """
    if request.method != "POST":
        return JsonResponse(
            {"ok": False, "message": "Method not allowed. Use POST."},
            status=405,
        )

    try:
        payload = get_stream_payload()
    except RuntimeError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=500)

    # Add lightweight metadata for frontend status display.
    payload["_meta"] = {"backend": get_stream_backend()}
    return JsonResponse(payload)


@csrf_exempt
def api_reload_stream_data(request):
    """
    Force reload CSV seed data into current backend.

    Only POST is accepted to avoid accidental reload by direct GET.
    """
    if request.method != "POST":
        return JsonResponse(
            {"ok": False, "message": "Method not allowed. Use POST."},
            status=405,
        )

    try:
        inserted_rows, backend = sync_csv_to_backend(replace=True)
    except RuntimeError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=500)
    return JsonResponse({"ok": True, "inserted_rows": inserted_rows, "backend": backend})
