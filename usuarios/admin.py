# usuarios/admin.py
from __future__ import annotations

from django.contrib import admin
from django.contrib.auth import get_user_model

User = get_user_model()

@admin.register(User)
class UsuarioAdmin(admin.ModelAdmin):
    search_fields = ("id", "username", "email", "first_name", "last_name")
    list_display = ("id", "username", "email", "tipo_usuario", "is_active", "is_staff", "is_superuser")
    list_filter = ("tipo_usuario", "is_active", "is_staff", "is_superuser")
    ordering = ("id",)