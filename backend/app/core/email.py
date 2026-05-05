"""SMTP client + Jinja2 email templates."""
import logging
from email.message import EmailMessage
from pathlib import Path

import aiosmtplib
from jinja2 import Environment, FileSystemLoader, select_autoescape

from .config import get_settings

log = logging.getLogger(__name__)

_TEMPLATE_DIR = Path(__file__).parent.parent / "email_templates"
_env = Environment(
    loader=FileSystemLoader(_TEMPLATE_DIR),
    autoescape=select_autoescape(["html", "xml"]),
    enable_async=True,
)


async def send_email(
    to: str,
    subject: str,
    template: str,
    context: dict,
) -> None:
    """Render `template.html` (and `.txt` fallback) and send via SMTP."""
    settings = get_settings()
    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = to
    msg["Subject"] = subject

    txt_tpl = _env.get_template(f"{template}.txt")
    msg.set_content(await txt_tpl.render_async(**context))

    try:
        html_tpl = _env.get_template(f"{template}.html")
        msg.add_alternative(await html_tpl.render_async(**context), subtype="html")
    except Exception:  # noqa: BLE001
        pass

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_user or None,
            password=settings.smtp_password.get_secret_value() or None,
            use_tls=settings.smtp_use_tls,
            start_tls=settings.smtp_use_starttls,
        )
    except Exception as e:  # noqa: BLE001
        log.error("SMTP send failed to=%s err=%s", to, e)
        raise
