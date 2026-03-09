# eventos/permissions.py
from functools import wraps
from django.http import HttpResponseForbidden
from .models import MembroEvento, Role, Evento

def require_event_role(*roles):
    def deco(view):
        @wraps(view)
        def _wrapped(request, evento_id, *args, **kwargs):
            if request.user.is_superuser:
                return view(request, evento_id, *args, **kwargs)
            ok = MembroEvento.objects.filter(evento_id=evento_id, usuario=request.user, papel__in=roles).exists()
            return view(request, evento_id, *args, **kwargs) if ok else HttpResponseForbidden("Sem permissão.")
        return _wrapped
    return deco