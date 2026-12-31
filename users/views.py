from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db import transaction
import json
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from .models import Profile
from .permissions import role_of
from .serializers import RegistrationSerializer, ProfileSerializer

def payload(request):
    try:
        value = json.loads(request.body)
        return value if isinstance(value, dict) else {}
    except (ValueError, UnicodeError):
        return {}

@require_POST
@csrf_protect
def sign_in(request):
    data = payload(request)
    user = authenticate(request, username=str(data.get("username", "")), password=str(data.get("password", "")))
    if user is None:
        return JsonResponse({"detail": "Invalid username or password."}, status=400)
    login(request, user)
    return JsonResponse({"role": role_of(user)})

@require_POST
@csrf_protect
@transaction.atomic
def register(request):
    if request.user.is_authenticated:
        return JsonResponse({"detail": "Sign out before registering."}, status=400)
    serializer = RegistrationSerializer(data=payload(request))
    if not serializer.is_valid():
        return JsonResponse(serializer.errors, status=400)
    user = serializer.save()
    login(request, user)
    return JsonResponse({"role": "customer"}, status=201)

@require_POST
@csrf_protect
def sign_out(request):
    logout(request)
    return JsonResponse({"role": "public"})

@ensure_csrf_cookie
def session_info(request):
    return JsonResponse({"role": role_of(request.user)})

class ProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProfileSerializer
    def get_object(self):
        return Profile.objects.get_or_create(user=self.request.user, defaults={"name": self.request.user.get_username()})[0]
