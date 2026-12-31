# Sartaj Ahamad — Portfolio

A light, animated portfolio for Sartaj Ahamad, a full-stack developer working with React.js, Django, DRF, Flask, PostgreSQL, MongoDB, AI/ML integrations, and chatbot projects.

## What changed

- A clean light-blue visual system with responsive navigation, animated reveal sections, hover motion, progress meters, project filtering, and an accessible reduced-motion mode.
- A client-focused home page with clear services, proof points, selected work, experience, and calls to action.
- A database-free default mode: the public pages use fallback content from `portfolio/views.py`, so the site can run as a free Render web service without provisioning PostgreSQL.
- Contact form email delivery through SMTP environment variables. Messages are sent to `CONTACT_RECIPIENT`.
- Lightweight honeypot and minimum-time spam protection on the contact form.
- SEO essentials: canonical URLs, per-page descriptions, project-specific Open Graph images, favicon, JSON-LD schemas, `robots.txt`, and date-aware `sitemap.xml` entries.
- Optional privacy-friendly Plausible analytics, enabled with `PLAUSIBLE_DOMAIN`.
- Custom branded 404 and 500 pages for production deployments.
- Project case-study pages with architecture diagrams and admin-managed screenshot slots.
- Optional Django admin content management for projects, blog posts, experience, and skills.
- Safe content fallback: if the database is empty, unavailable, disabled, or not migrated, the site uses the code-backed portfolio content.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py runserver
```

The portfolio is available at `http://127.0.0.1:8000/`.

## Content management and case studies

Run migrations and create an admin account to manage content locally:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_portfolio
```

Open `http://127.0.0.1:8000/admin/` to manage projects, case-study architecture nodes, screenshot URLs, blog posts, experience, and skills. Project cards link to detail pages such as `/projects/furnivo-furniture-operations-quotation-saas/`.

The public pages merge managed records with the existing code-backed content. A managed record with the same slug overrides its fallback entry; new managed records are added to the portfolio. If the content database cannot be reached, the site continues to render the fallback data.

Set `CONTENT_DB_ENABLED=False` to force fallback mode. `CONTENT_DB_PATH` can point to a different SQLite file when needed.

## Contact email setup

For local development or a host that allows SMTP, enable Gmail 2-Step Verification and create a Google App Password. Do not use your normal Gmail password. Set these environment variables in your local `.env` file or in the host dashboard:

```text
EMAIL_HOST_USER=your-gmail-address@gmail.com
EMAIL_HOST_PASSWORD=your-16-character-app-password
CONTACT_RECIPIENT=sartaj.ahamad0502@gmail.com
SITE_URL=https://sartaj-portfolio-2hb2.onrender.com
PLAUSIBLE_DOMAIN=your-domain.example
# Optional static-page sitemap fallback, update when the site content changes.
SITE_LASTMOD=2026-12-17
```

If SMTP variables are missing, the form intentionally reports that email delivery is not configured instead of claiming the message was sent. Render Free blocks outbound SMTP on port 587, so the contact form cannot send through Gmail on that plan. Visitors can still use the direct email link on the Contact page.

To enable automatic form delivery on Render Free, create a Web3Forms form, verify the receiving email address, and set its access key as `WEB3FORMS_ACCESS_KEY` in the Render service environment. The key is designed for client-side use. The Web3Forms free plan currently allows 250 submissions per month and stores free-plan submissions for up to 30 days. Some free hosting subdomains may be blocked; if `onrender.com` is rejected, connect a custom domain or use another provider that accepts it. See [Web3Forms setup](https://docs.web3forms.com/getting-started) and [troubleshooting](https://docs.web3forms.com/getting-started/troubleshooting).

The Render Blueprint declares `WEB3FORMS_ACCESS_KEY` as a secret input. Enter it in the Render dashboard after creating the form; never commit the access key to this repository. A copyable local environment template is available at `.env.example`.

`PLAUSIBLE_DOMAIN` is optional. Leave it blank to keep analytics disabled. If enabled, create the site in Plausible and use the exact public hostname, without `https://`.

`SITE_LASTMOD` is optional and sets the fallback modification date for static pages in the sitemap. Project and blog URLs use their managed database update timestamps when available.

## Operational data retention

Analytics events default to 90 days and contact submissions default to 365 days. Review the deletion count with `python manage.py prune_portfolio_records`; add `--commit` only when the counts are expected. Override the defaults with `PORTFOLIO_EVENT_RETENTION_DAYS` and `CONTACT_SUBMISSION_RETENTION_DAYS`.

## Free Render deployment

1. Push this repository to GitHub.
2. In Render, choose **New → Blueprint** and select the repository.
3. The included `render.yaml` creates one Free web service, disables database-managed content, and uses the code-backed portfolio content.
4. Deploy the Blueprint. Render runs `build.sh`, collects static files, and starts Gunicorn.

The free Render service may sleep after inactivity, but it is enough for a portfolio site. A custom domain is optional and is usually paid separately by the domain provider.

For the custom-domain handoff, see [docs/custom-domain.md](docs/custom-domain.md).
For the health endpoint and monitoring handoff, see [docs/monitoring.md](docs/monitoring.md).
