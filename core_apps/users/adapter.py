from allauth.account.adapter import DefaultAccountAdapter
from django.conf import settings
from django.utils.http import urlencode

from .emails import send_account_email


class AccountAdapter(DefaultAccountAdapter):
    def get_email_confirmation_url(self, request, emailconfirmation):
        query = urlencode({"key": emailconfirmation.key})
        return f"{settings.FRONTEND_URL}/confirm-email?{query}"

    def send_confirmation_mail(self, request, emailconfirmation, signup):
        send_account_email(
            to=emailconfirmation.email_address.email,
            subject="Confirm your email for Chapbook",
            message="Use the button below to finish setting up your Chapbook account. "
            "The link works for 24 hours.",
            button="Confirm my email",
            url=self.get_email_confirmation_url(request, emailconfirmation),
            footer="If you didn't sign up for Chapbook, you can ignore this email.",
        )
