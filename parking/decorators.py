# PURPOSE: Reusable login and role permission checks for staff/admin-only views.
from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from .models import Profile

# Create a decorator that requires login plus an allowed role (superusers are administrators).
def role_required(*roles):
    # Wrap the selected controller while preserving its metadata and applying login enforcement.
    def deco(view):
        # Reject authenticated callers outside the allowed roles with HTTP 403.
        @login_required
        @wraps(view)
        def wrapped(request,*args,**kwargs):
            role=getattr(getattr(request.user,'profile',None),'role','USER')
            if request.user.is_superuser or role in roles: return view(request,*args,**kwargs)
            raise PermissionDenied
        return wrapped
    return deco
