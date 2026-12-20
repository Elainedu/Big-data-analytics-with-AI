from django.core.management.base import BaseCommand, CommandError

from app_stream.data_store import get_stream_backend, sync_csv_to_backend


class Command(BaseCommand):
    """Django command: import CSV seed into active stream backend."""

    help = "Import app_stream CSV payload into selected backend."

    def add_arguments(self, parser):
        parser.add_argument(
            "--replace",
            action="store_true",
            help="Delete existing rows/documents before importing.",
        )
        parser.add_argument(
            "--backend",
            choices=["auto", "sqlite", "mongodb"],
            default="auto",
            help="Target backend. auto uses settings.STREAM_DATA_BACKEND.",
        )

    def handle(self, *args, **options):
        # If user passes --backend auto, read backend from settings/env.
        selected_backend = get_stream_backend() if options["backend"] == "auto" else options["backend"]

        try:
            inserted_rows, backend = sync_csv_to_backend(
                backend=selected_backend,
                replace=options["replace"],
            )
        except RuntimeError as exc:
            # Convert backend runtime error into Django command error format.
            raise CommandError(str(exc)) from exc

        self.stdout.write(
            self.style.SUCCESS(
                "Stream payload import completed. backend={} inserted_rows={}".format(
                    backend, inserted_rows
                )
            )
        )
