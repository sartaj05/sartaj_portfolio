import json

from django.conf import settings


DEFAULT_TITLE = "Sartaj Ahamad | Python Backend Engineer"
DEFAULT_DESCRIPTION = (
    "Sartaj Ahamad is a Python backend engineer building secure Django REST APIs, "
    "PostgreSQL systems, async workflows, and practical AI integrations."
)


def _json_ld(payload):
    """Serialize schema data safely for an inline JSON-LD script."""
    return json.dumps(payload, separators=(",", ":")).replace("<", "\\u003c")


def site_metadata(request):
    """Expose deployment-safe metadata to every template."""
    site_url = settings.SITE_URL
    person_id = f"{site_url}/#person"
    return {
        "site_url": site_url,
        "canonical_url": f"{site_url}{request.path}",
        "default_title": DEFAULT_TITLE,
        "default_description": DEFAULT_DESCRIPTION,
        "default_og_image": f"{site_url}{settings.STATIC_URL}images/og-preview.svg",
        "structured_data": _json_ld({
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "Person",
                    "@id": person_id,
                    "name": "Sartaj Ahamad",
                    "url": site_url,
                    "jobTitle": "Python Backend Engineer",
                    "sameAs": [
                        "https://github.com/sartaj05",
                        "https://www.linkedin.com/in/sartaj-ahamad-243234215/",
                    ],
                    "knowsAbout": [
                        "Python",
                        "Django REST Framework",
                        "PostgreSQL",
                        "Distributed systems",
                        "AI integrations",
                    ],
                },
                {
                    "@type": "WebSite",
                    "@id": f"{site_url}/#website",
                    "url": site_url,
                    "name": DEFAULT_TITLE,
                    "description": DEFAULT_DESCRIPTION,
                    "publisher": {"@id": person_id},
                },
            ],
        }),
        "plausible_domain": settings.PLAUSIBLE_DOMAIN,
    }
