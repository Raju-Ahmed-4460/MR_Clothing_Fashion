from django.urls import path
from . import views

urlpatterns = [
    path("login/", views.sign_in),
    path("register/", views.register),
    path("logout/", views.sign_out),
    path("session/", views.session_info),
    path("profile/", views.ProfileView.as_view()),
]
