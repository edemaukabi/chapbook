import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

logger = logging.getLogger(__name__)


def send_account_email(to, subject, message, button, url, footer):
    """Send a branded email with one button.

    Everything here must be our own wording. Text typed by a visitor, such as a
    name, would let spammers use sign-ups to send their message to strangers.
    """
    html = f"""<!DOCTYPE html>
<html><body style="margin:0;padding:0;background:#0d1117;font-family:Arial,sans-serif;">
  <div style="max-width:520px;margin:40px auto;background:#161b22;border:1px solid #30363d;border-radius:12px;padding:40px;">
    <h2 style="color:#e6edf3;margin:0 0 8px;">{subject}</h2>
    <p style="color:#8b949e;margin:0 0 28px;line-height:1.6;">{message}</p>
    <a href="{url}" style="display:inline-block;background:linear-gradient(135deg,#6e40c9,#8b5cf6);color:#fff;padding:14px 28px;border-radius:8px;text-decoration:none;font-weight:700;font-size:0.95rem;">
      {button}
    </a>
    <p style="margin-top:28px;color:#8b949e;font-size:0.85rem;line-height:1.6;">{footer}</p>
    <hr style="border:none;border-top:1px solid #21262d;margin:28px 0 16px;">
    <p style="color:#8b949e;font-size:0.8rem;text-align:center;margin:0;">Chapbook — where stories live</p>
  </div>
</body></html>"""
    msg = EmailMultiAlternatives(
        subject=subject,
        body=f"{message}\n\n{button}: {url}\n\n{footer}\n",
        from_email=f"Chapbook <{settings.DEFAULT_FROM_EMAIL}>",
        to=[to],
    )
    msg.attach_alternative(html, "text/html")
    try:
        msg.send()
    except Exception:
        # The person can ask for another email, so the request itself still succeeds.
        logger.exception("Could not send the email %r", subject)
