from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("api/history/", views.price_history_api, name="price_history_api"),
]
