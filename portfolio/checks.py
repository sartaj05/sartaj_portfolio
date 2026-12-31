from django.conf import settings
from django.core.checks import Error, Tags, register


@register(Tags.security)
def production_configuration_checks(app_configs, **kwargs):
    """Turn the most dangerous production misconfigurations into deploy errors."""
    if settings.DEBUG:
        return []

    errors = []
    if settings.SECRET_KEY == settings.INSECURE_DEFAULT_SECRET_KEY:
        errors.append(Error(
            'DJANGO_SECRET_KEY is still using the insecure development fallback.',
            hint='Set a long random DJANGO_SECRET_KEY in the production environment.',
            id='portfolio.E001',
        ))
    if not settings.SITE_URL.startswith('https://'):
        errors.append(Error(
            'SITE_URL must use HTTPS when DEBUG is False.',
            hint='Set SITE_URL to the final HTTPS hostname.',
            id='portfolio.E002',
        ))
    if not settings.ALLOWED_HOSTS:
        errors.append(Error(
            'ALLOWED_HOSTS cannot be empty in production.',
            hint='Add the deployment hostname or set ALLOWED_HOSTS explicitly.',
            id='portfolio.E003',
        ))
    return errors
