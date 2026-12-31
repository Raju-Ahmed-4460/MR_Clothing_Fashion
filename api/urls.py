from django.urls import path
from .views import StateView, ActionView
urlpatterns = [
    path("state/", StateView.as_view()),
    path("actions/<str:action>/",ActionView.as_view()),
]
