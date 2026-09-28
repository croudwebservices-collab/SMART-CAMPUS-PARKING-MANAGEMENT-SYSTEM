# PURPOSE: Password recovery controller: throttle repeated email requests and avoid revealing whether an account exists.
import hashlib
import logging
from smtplib import SMTPException
from django.contrib.auth.views import PasswordResetView
from django.core.cache import cache
from django.http import HttpResponseRedirect
from .forms import RecoveryEmailForm

logger = logging.getLogger(__name__)

# Customize Django password recovery with throttling and safe delivery-failure handling.
class RecoveryView(PasswordResetView):
    template_name = 'core/password_reset.html'
    email_template_name = 'core/password_reset_email.txt'
    subject_template_name = 'core/password_reset_subject.txt'
    form_class = RecoveryEmailForm

    # Throttle repeated reset emails and handle delivery failure with the same public confirmation.
    def form_valid(self, form):
        # The same response is used for known/unknown emails and repeated requests.
        # Hashed keys avoid putting raw email addresses into the cache.
        address = form.cleaned_data['email'].strip().casefold()
        digest = hashlib.sha256(address.encode()).hexdigest()
        if not cache.add('password-reset:' + digest, True, timeout=60):
            return HttpResponseRedirect(self.get_success_url())
        try:
            return super().form_valid(form)
        except (SMTPException, OSError):
            logger.warning('Password reset email delivery failed. Check email service configuration.')
            return HttpResponseRedirect(self.get_success_url())
