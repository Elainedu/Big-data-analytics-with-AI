from django.urls import path

from app_stream import views


app_name = "app_stream"

urlpatterns = [
    path("", views.home, name="home"),
    path("api_get_stream_data/", views.api_get_stream_data),
    path("api_reload_stream_data/", views.api_reload_stream_data),
]
