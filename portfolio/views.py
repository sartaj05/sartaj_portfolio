import datetime
import hashlib
import json
import logging
import re
import time
import urllib.request
from collections import defaultdict
from types import SimpleNamespace
from xml.sax.saxutils import escape

from django.conf import settings
from django.core.cache import cache
from django.core.mail import BadHeaderError, send_mail
from django.contrib.admin.views.decorators import staff_member_required
from django.db import DatabaseError, connection
from django.db.models import Count
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from .models import BlogPost, ContactSubmission, Experience, PortfolioEvent, Project, Skill

logger = logging.getLogger(__name__)


def _current_year():
    return datetime.datetime.now().year


def _seo_description(value, limit=160):
    """Return a compact description suitable for search and social snippets."""
    description = ' '.join(str(value or '').split())
    if len(description) <= limit:
        return description
    return f'{description[:limit - 3].rstrip()}...'


def _json_ld(payload):
    """Serialize JSON-LD safely for an inline script tag."""
    return json.dumps(payload, separators=(',', ':')).replace('<', '\\u003c')


PROJECT_OG_IMAGES = {
    'hopeledger-charity-donation-transparency-platform': 'hopeledger-landing.png',
    'bazaarflow-local-merchant-commerce-platform': 'bazaarflow.svg',
    'eduflow-multi-tenant-school-management-platform': 'eduflow.svg',
    'furnivo-furniture-operations-quotation-saas': 'furnivo.svg',
    'docflow-ai-approval-platform': 'docflow-ai.svg',
    'ministry-of-defence-examination-platform': 'ministry-examination.svg',
    'mindverse-ai-learning-platform': 'mindverse-ai.svg',
    'document-image-summary-application': 'document-summary.svg',
}

STATIC_IMAGE_DIMENSIONS = {
    'ai-coding-core-3d.png': (1536, 1024),
    'sartaj-profile.png': (1055, 1491),
    'hopeledger-how-it-works.png': (1440, 900),
    'hopeledger-landing.png': (1440, 900),
    'hopeledger-ledger.png': (1440, 900),
    'hopeledger-login.png': (1440, 900),
    'hopeledger-password-recovery.png': (1440, 900),
    'hopeledger-register.png': (1440, 900),
    'chat-with-docs-dashboard.png': (1440, 1200),
    'chat-with-docs-login.png': (1440, 1200),
    'eduflow-school-admin-dashboard.png': (1440, 960),
    'eduflow-student-portal.png': (1440, 960),
    'furnivo-analytics.png': (1440, 1012),
    'furnivo-catalog.png': (1440, 1000),
    'furnivo-orders.png': (1440, 1000),
    'furnivo-production.png': (1440, 1000),
    'furnivo-quotation-flow.png': (1440, 1406),
    'furnivo-quotes.png': (1440, 1000),
    'bazaarflow.svg': (1200, 630),
    'docflow-ai.svg': (1200, 630),
    'document-summary.svg': (1200, 630),
    'eduflow.svg': (1200, 630),
    'furnivo.svg': (1200, 630),
    'mindverse-ai.svg': (1200, 630),
    'ministry-examination.svg': (1200, 630),
}

PROJECT_FILTER_DEFINITIONS = (
    ('react', 'React', r'\breact\b|\bvite\b|expo|typescript'),
    ('django', 'Django', r'\bdjango\b|django rest|drf'),
    ('ai', 'AI', r'(^|[\s,/])ai([\s,/]|$)|openai|ollama|groq|gemini|faiss|rag|streamlit'),
    ('postgresql', 'PostgreSQL', r'postgresql|postgres|sqlalchemy|\bsql\b'),
    ('api', 'APIs', r'api|rest|fastapi|flask'),
)


def _project_preview_path(project):
    if project.slug == 'furnivo-furniture-operations-quotation-saas':
        try:
            screenshots = project.screenshots
            if screenshots:
                return screenshots[0].image_url
        except Exception:
            pass
    image_name = PROJECT_OG_IMAGES.get(project.slug)
    if image_name:
        return f'{settings.STATIC_URL}images/og/{image_name}'
    return f'{settings.STATIC_URL}images/og-preview.svg'


def _responsive_srcset(path):
    """Return local WebP candidates for a static PNG without touching external media URLs."""
    if not path or not path.startswith(settings.STATIC_URL) or not path.lower().endswith('.png'):
        return ''
    stem = path[:-4]
    return ', '.join(f'{stem}-{width}.webp {width}w' for width in (480, 960, 1440))


def _image_dimensions(path):
    filename = str(path or '').rsplit('/', 1)[-1]
    return STATIC_IMAGE_DIMENSIONS.get(filename, (None, None))


def _attach_responsive_image_sources(project):
    project.preview_srcset = _responsive_srcset(getattr(project, 'preview_image', ''))
    project.preview_width, project.preview_height = _image_dimensions(getattr(project, 'preview_image', ''))
    for screenshot in getattr(project, 'screenshots', []) or []:
        screenshot.srcset = _responsive_srcset(getattr(screenshot, 'image_url', ''))
        screenshot.image_width, screenshot.image_height = _image_dimensions(getattr(screenshot, 'image_url', ''))
    return project


def _project_filter_tags(project):
    technologies = str(getattr(project, 'technologies', '')).lower()
    return [
        value for value, _label, pattern in PROJECT_FILTER_DEFINITIONS
        if re.search(pattern, technologies)
    ]


def _project_seo(project):
    site_url = settings.SITE_URL.rstrip('/')
    project_url = f'{site_url}{reverse("project_detail", args=[project.slug])}'
    projects_url = f'{site_url}{reverse("projects")}'
    image_path = _project_preview_path(project)
    schema = {
        '@context': 'https://schema.org',
        '@type': 'SoftwareApplication',
        '@id': f'{project_url}#software',
        'name': project.title,
        'description': project.description,
        'url': project_url,
        'applicationCategory': getattr(project, 'application_category', 'BusinessApplication'),
        'programmingLanguage': project.tech_list,
        'author': {'@id': f'{site_url}/#person'},
        'mainEntityOfPage': {'@type': 'WebPage', '@id': project_url},
    }
    if project.github_link:
        schema['codeRepository'] = project.github_link
    if getattr(project, 'created_date', None):
        schema['dateCreated'] = project.created_date.isoformat()
    if getattr(project, 'updated_at', None):
        schema['dateModified'] = project.updated_at.date().isoformat()
    return {
        'seo_title': f'{project.title} | Sartaj Ahamad',
        'seo_description': _seo_description(project.description),
        'seo_image': f'{settings.SITE_URL}{image_path}',
        'seo_image_alt': f'{project.title} case study by Sartaj Ahamad',
        'seo_type': 'article',
        'structured_data': _json_ld({
            '@context': 'https://schema.org',
            '@graph': [
                schema,
                {
                    '@type': 'BreadcrumbList',
                    '@id': f'{project_url}#breadcrumb',
                    'itemListElement': [
                        {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': f'{site_url}/'},
                        {'@type': 'ListItem', 'position': 2, 'name': 'Projects', 'item': projects_url},
                        {'@type': 'ListItem', 'position': 3, 'name': project.title, 'item': project_url},
                    ],
                },
            ],
        }),
    }


def _blog_seo(post):
    site_url = settings.SITE_URL.rstrip('/')
    post_url = f'{site_url}{reverse("blog_detail", args=[post.slug])}'
    blog_url = f'{site_url}{reverse("blog")}'
    schema = {
        '@context': 'https://schema.org',
        '@type': 'Article',
        '@id': f'{post_url}#article',
        'headline': post.title,
        'description': post.excerpt,
        'url': post_url,
        'mainEntityOfPage': {'@type': 'WebPage', '@id': post_url},
        'author': {'@id': f'{settings.SITE_URL}/#person'},
        'publisher': {'@id': f'{settings.SITE_URL}/#person'},
        'keywords': post.tags,
        'articleSection': post.category,
        'image': f'{site_url}{settings.STATIC_URL}images/og-preview.svg',
    }
    for field, schema_field in (('created_at', 'datePublished'), ('updated_at', 'dateModified')):
        value = getattr(post, field, None)
        if value:
            schema[schema_field] = value.date().isoformat() if hasattr(value, 'date') else value.isoformat()
    return {
        'seo_title': f'{post.title} | Sartaj Ahamad',
        'seo_description': _seo_description(post.excerpt),
        'seo_image': f'{site_url}{settings.STATIC_URL}images/og-preview.svg',
        'seo_image_alt': f'{post.title} field note by Sartaj Ahamad',
        'seo_type': 'article',
        'structured_data': _json_ld({
            '@context': 'https://schema.org',
            '@graph': [
                schema,
                {
                    '@type': 'BreadcrumbList',
                    '@id': f'{post_url}#breadcrumb',
                    'itemListElement': [
                        {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': f'{site_url}/'},
                        {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': blog_url},
                        {'@type': 'ListItem', 'position': 3, 'name': post.title, 'item': post_url},
                    ],
                },
            ],
        }),
    }


def _contact_context(**extra):
    context = {
        'current_year': _current_year(),
        'form_started': int(time.time()),
        'web3forms_access_key': settings.WEB3FORMS_ACCESS_KEY,
    }
    context.update(extra)
    return context


def _contact_error(request, message, status=400):
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': False, 'message': message}, status=status)
    return render(request, 'portfolio/contact.html', _contact_context(form_error=message), status=status)


def get_default_skills():
    return {
        'programming': [
            SimpleNamespace(name='Python'),
            SimpleNamespace(name='SQL'),
            SimpleNamespace(name='JavaScript'),
        ],
        'backend': [
            SimpleNamespace(name='Django'),
            SimpleNamespace(name='Django REST Framework'),
            SimpleNamespace(name='FastAPI'),
            SimpleNamespace(name='REST APIs'),
        ],
        'database': [
            SimpleNamespace(name='PostgreSQL'),
            SimpleNamespace(name='Redis'),
            SimpleNamespace(name='SQLite'),
            SimpleNamespace(name='Query optimization'),
        ],
        'security': [
            SimpleNamespace(name='JWT'),
            SimpleNamespace(name='RBAC'),
            SimpleNamespace(name='Authentication and authorization'),
            SimpleNamespace(name='Audit logging'),
        ],
        'devops': [
            SimpleNamespace(name='Docker'),
            SimpleNamespace(name='Docker Compose'),
            SimpleNamespace(name='Nginx'),
            SimpleNamespace(name='Gunicorn'),
            SimpleNamespace(name='Git and GitHub'),
        ],
        'architecture': [
            SimpleNamespace(name='Celery'),
            SimpleNamespace(name='Asynchronous processing'),
            SimpleNamespace(name='Microservices concepts'),
        ],
        'ai': [
            SimpleNamespace(name='OpenAI API'),
            SimpleNamespace(name='Ollama'),
            SimpleNamespace(name='Groq API'),
        ],
        'frontend': [
            SimpleNamespace(name='React.js'),
            SimpleNamespace(name='Streamlit'),
        ],
    }


def _project(
    title,
    description,
    technologies,
    featured=True,
    github_link='',
    frontend_link='',
    live_link='',
    live_verified=False,
    live_verified_at=None,
    role='',
    built='',
    result='',
    slug='',
    problem='',
    architecture='',
    features=None,
    challenges='',
    outcomes='',
    screenshot_urls=None,
    architecture_nodes=None,
    workflow_steps=None,
    ai_pipeline=None,
    engineering_evidence=None,
    ai_evaluation=None,
    metrics=None,
    application_category='BusinessApplication',
    verification='',
):
    tech_list = [item.strip() for item in technologies.split(',') if item.strip()]
    feature_list = features if features is not None else ([built] if built else [])
    node_list = architecture_nodes or [
        {'label': tech, 'detail': 'Core project layer', 'node_type': 'service'}
        for tech in tech_list[:4]
    ]
    screenshot_list = [
        SimpleNamespace(
            image_url=item['url'] if isinstance(item, dict) else item,
            alt_text=item.get('alt', f'{title} project screenshot') if isinstance(item, dict) else f'{title} project screenshot',
            caption=item.get('caption', 'Project interface preview') if isinstance(item, dict) else 'Project interface preview',
        )
        for item in (screenshot_urls or [])
    ]
    metric_list = [SimpleNamespace(**item) for item in (metrics or [])]
    return SimpleNamespace(
        title=title,
        slug=slug or slugify(title),
        description=description,
        technologies=technologies,
        github_link=github_link,
        frontend_link=frontend_link,
        live_link=live_link,
        live_verified=live_verified,
        live_verified_at=live_verified_at,
        role=role,
        built=built,
        result=result,
        is_featured=featured,
        created_date=datetime.date.today(),
        tech_list=tech_list,
        problem=problem or description,
        architecture=architecture or 'The system is split into clear client, service, data, and background-work boundaries.',
        features_list=feature_list,
        challenges=challenges or built,
        outcomes=outcomes or result,
        verification=verification,
        screenshots=screenshot_list,
        workflow_steps=[SimpleNamespace(**item) for item in (workflow_steps or [])],
        application_category=application_category,
        architecture_nodes=[SimpleNamespace(**item) for item in node_list],
        ai_pipeline=[SimpleNamespace(**item) for item in (ai_pipeline or [])],
        engineering_evidence=[SimpleNamespace(**item) for item in (engineering_evidence or [])],
        ai_evaluation=[SimpleNamespace(**item) for item in (ai_evaluation or [])],
        metrics=metric_list,
        metrics_list=metric_list,
    )


def get_default_projects():
    return [
        _project(
            'HopeLedger - Charity & Donation Transparency Platform',
            'An India-focused full-stack platform that connects verified help requests, approved charities, public campaigns, secure donations, and a read-only public ledger.',
            'React, Vite, React Router, Tailwind CSS, Axios, Django, Django REST Framework, PostgreSQL, Flutter, Dart, Riverpod, Dio, Razorpay, JWT, Docker, Render',
            github_link='https://github.com/sartaj05/hopeledger_charity',
            role='Full-stack product engineer',
            built='Designed the donor, charity, verification, and SuperAdmin workflows across React and Flutter clients. Built Django REST APIs for KYC, campaigns, help requests, payments, receipts, refunds, impact updates, notifications, fraud review, audit logs, privacy rights, and settlement operations.',
            result='Delivered a production-minded transparency platform where approval state, payment verification, impact reporting, and public ledger records stay connected in one trust-focused product.',
            slug='hopeledger-charity-donation-transparency-platform',
            problem='Donors need confidence that a cause is reviewed and that their contribution can be followed after payment. Charities and reviewers also need structured workflows for verification, publishing, impact reporting, and operational follow-up.',
            architecture='React web and Flutter clients use the same versioned Django REST API. The API is the security boundary for JWT authentication, role permissions, payment verification, private media, audit events, and workflow state. PostgreSQL stores platform data, while Razorpay, notifications, storage, and deployment services sit behind explicit integration boundaries.',
            features=[
                'Public discovery for verified help requests, approved charities, public campaigns, and a read-only donation ledger',
                'Role-based donor, charity, verification officer, and SuperAdmin workspaces',
                'Charity KYC, private document review, campaign approvals, reviewer queues, and rejection notes',
                'Razorpay order creation, signature verification, webhook reconciliation, refunds, receipts, and recurring donations',
                'Impact reporting with milestones, public updates, supporting media, and controlled expense proofs',
                'Fraud alerts, audit logs, settlement reconciliation, support tickets, privacy rights, and account-deletion workflows',
                'Responsive React web client and Flutter client connected to the same Django API contract',
            ],
            challenges='Keeping approval, payment, privacy, and ownership rules consistent across public pages, protected workspaces, mobile flows, and asynchronous operational workflows.',
            outcomes='A full-stack charity platform that treats transparency, authorization, payment correctness, auditability, and accessible user experience as connected product requirements.',
            application_category='SocialNetworkingApplication',
            screenshot_urls=[
                {
                    'url': '/static/images/projects/hopeledger-landing.png',
                    'alt': 'HopeLedger public landing page showing verified donations and public trust dashboard',
                    'caption': 'Live HopeLedger landing page - verified donations, public campaigns, and the trust dashboard.',
                },
                {
                    'url': '/static/images/projects/hopeledger-how-it-works.png',
                    'alt': 'HopeLedger landing page how it works section showing the verification and donation flow',
                    'caption': 'Live product flow - submit a request, get verified, receive donations, and track everything.',
                },
                {
                    'url': '/static/images/projects/hopeledger-login.png',
                    'alt': 'HopeLedger secure login page with role-based access messaging',
                    'caption': 'Live HopeLedger login experience - secure access and charity approval messaging.',
                },
                {
                    'url': '/static/images/projects/hopeledger-register.png',
                    'alt': 'HopeLedger registration page with normal user and charity account options',
                    'caption': 'Live registration experience - normal user and charity account paths with approval messaging.',
                },
                {
                    'url': '/static/images/projects/hopeledger-password-recovery.png',
                    'alt': 'HopeLedger account recovery page with secure password reset form',
                    'caption': 'Live account recovery screen - secure password reset flow.',
                },
                {
                    'url': '/static/images/projects/hopeledger-ledger.png',
                    'alt': 'HopeLedger public donation ledger with search and export controls',
                    'caption': 'Live HopeLedger public ledger - searchable donation records and export controls.',
                },
                {
                    'url': '/static/images/projects/hopeledger-flow.svg',
                    'alt': 'HopeLedger product flow from request submission and verification to donation and public ledger',
                    'caption': 'System flow - submission, verification, public discovery, donation, reconciliation, and the public trail.',
                },
            ],
            architecture_nodes=[
                {'label': 'React + Flutter', 'detail': 'Public web and mobile clients', 'node_type': 'client'},
                {'label': 'Django REST API', 'detail': 'Auth, workflows, payments, and permissions', 'node_type': 'service'},
                {'label': 'PostgreSQL', 'detail': 'Charities, campaigns, donations, and audit data', 'node_type': 'data'},
                {'label': 'Notifications + jobs', 'detail': 'Push delivery and scheduled operations', 'node_type': 'worker'},
                {'label': 'Razorpay + storage', 'detail': 'Payment and private media boundaries', 'node_type': 'external'},
            ],
        ),
        _project(
            'Furnivo - Furniture Operations & Quotation SaaS',
            'A multi-tenant SaaS platform for furniture businesses to manage products, customers, quotations, production, payments, invoices, notifications, and workshop operations from one system.',
            'React, Vite, Flask, Python, SQLAlchemy, PostgreSQL, Alembic, JWT, Expo React Native, TypeScript, Cloudinary, S3-compatible storage, Stripe, Razorpay, Render, Gunicorn',
            github_link='https://github.com/sartaj05/furnivo',
            role='Full-stack product engineer',
            built='Designed and developed workspace-level tenant isolation, role-based access for admin, sales, designer, workshop, installer, accountant, and customer users, quotation and approval workflows, production tracking, payments, cloud storage, PostgreSQL backups, an external worker service, and the mobile app foundation.',
            result='Delivered a connected operations foundation spanning tenant-aware workflows, cloud backups, external workers, and mobile authentication, ready for production hardening.',
            problem='Furniture businesses need one operational view across product configuration, quotations, customer approvals, workshop execution, billing, and installation handoffs.',
            architecture='React and Vite power the web workspace while Expo provides the mobile foundation. Flask APIs and SQLAlchemy sit in front of PostgreSQL, with JWT authentication, background workers, cloud storage, and payment providers connected through explicit service boundaries.',
            features=[
                'Multi-tenant workspace management with role-based access',
                'Product catalog and furniture visual configurator',
                'Quotation, approval, contract, invoice, payment, and refund workflows',
                'Production jobs, workshop tasks, quality inspections, and handoffs',
                'Cloud storage, PostgreSQL backup operations, and external workers',
            ],
            challenges='Keeping tenant data isolated while connecting long-running quotation, payment, production, and notification workflows.',
            outcomes='A production-minded furniture operations foundation that brings sales, workshop, accounting, and customer workflows into one system.',
            screenshot_urls=[
                {
                    'url': '/static/images/projects/furnivo-catalog.png',
                    'alt': 'Furnivo product catalog showing furniture, interiors, and building material SKUs with pricing',
                    'caption': 'Catalog workspace with six products, SKUs, categories, materials, variants, and INR pricing.',
                },
                {
                    'url': '/static/images/projects/furnivo-quotes.png',
                    'alt': 'Furnivo quotations workspace showing customer quotes and workflow statuses',
                    'caption': 'Quotation pipeline with Q-1042 for Northline Studio, Q-1041 in draft, and Q-1038 approved.',
                },
                {
                    'url': '/static/images/projects/furnivo-production.png',
                    'alt': 'Furnivo production planning job card with materials and workshop status',
                    'caption': 'JOB-5001 for Northline Studio, with assembly status, due date, workshop team, and bill-of-material quantities.',
                },
                {
                    'url': '/static/images/projects/furnivo-quotation-flow.png',
                    'alt': 'Furnivo configured living room quote showing product options, dimensions, quantity, and total',
                    'caption': 'End-to-end quote flow: Northline living room concept configured from product options through an estimated INR 2,07,632.80 total.',
                },
                {
                    'url': '/static/images/projects/furnivo-analytics.png',
                    'alt': 'Furnivo profitability and forecasting dashboard with revenue, margin, and forecast values',
                    'caption': 'Profitability view showing INR 1,86,400 revenue, INR 67,253 gross profit, and a 36.1% margin for ORD-1001.',
                },
                {
                    'url': '/static/images/projects/furnivo-orders.png',
                    'alt': 'Furnivo orders and projects screen showing production and installation status',
                    'caption': 'Order handoff view connecting ORD-1001 to production and a scheduled installation for Northline Studio.',
                },
            ],
            architecture_nodes=[
                {'label': 'React + Expo', 'detail': 'Web workspace and mobile foundation', 'node_type': 'client'},
                {'label': 'Flask APIs', 'detail': 'Tenant-aware business services', 'node_type': 'service'},
                {'label': 'PostgreSQL', 'detail': 'Operational data and migrations', 'node_type': 'data'},
                {'label': 'Worker service', 'detail': 'Notifications, backups, and long jobs', 'node_type': 'worker'},
                {'label': 'Stripe / Razorpay', 'detail': 'Verified payment workflows', 'node_type': 'external'},
            ],
        ),
        _project(
            'DocFlow AI Approval Platform',
            'A multi-tenant document workflow system for creating, reviewing, approving, auditing, and securely managing documents across web and mobile experiences.',
            'Flutter, Dart, Django, Django REST Framework, PostgreSQL, Redis, Celery, FastAPI, Firebase Cloud Messaging, Docker, GitHub Actions, JWT',
            github_link='https://github.com/sartaj05/docflow-ai-approval-platform',
            role='Full-stack product engineer',
            built='Implemented role-based approval workflows, reminders, escalations, audit trails, AI OCR and risk analysis, secure document versioning, expiring public links, compliance tooling, notifications, integrations, data migration, and offline mobile workflows.',
            result='Added a backend test suite with 136 passing tests and delivered connected Django, Flutter, PostgreSQL, Redis, Celery, and FastAPI foundations for document workflows.',
            problem='Organizations need a reliable way to move documents through configurable approval workflows while preserving security, auditability, compliance evidence, and a usable mobile experience.',
            architecture='Flutter clients communicate with Django REST APIs backed by PostgreSQL. Redis and Celery handle asynchronous work, while a FastAPI service supports AI processing. Firebase Cloud Messaging, Docker, and encrypted integration secrets complete the delivery boundary.',
            ai_pipeline=[
                {'title': 'OCR / ingest', 'detail': 'Extract text and metadata from uploaded documents.', 'icon': 'fa-file-arrow-up'},
                {'title': 'Embeddings', 'detail': 'Represent document content for semantic retrieval.', 'icon': 'fa-vector-square'},
                {'title': 'Vector search', 'detail': 'Find relevant evidence before generation.', 'icon': 'fa-magnifying-glass-chart'},
                {'title': 'RAG context', 'detail': 'Assemble source-backed context for the analysis service.', 'icon': 'fa-layer-group'},
                {'title': 'Validate', 'detail': 'Check structured fields, risk findings, and confidence.', 'icon': 'fa-shield-halved'},
                {'title': 'Fallback', 'detail': 'Retry failed work and preserve a useful failed state.', 'icon': 'fa-rotate'},
                {'title': 'Human review', 'detail': 'Route low-confidence decisions into approval workflows.', 'icon': 'fa-user-check'},
            ],
            engineering_evidence=[
                {'label': 'FastAPI + async boundary', 'detail': 'Separate AI processing service keeps long-running analysis away from the main request path.'},
                {'label': 'Pydantic contracts', 'detail': 'Typed request and response schemas keep extracted fields and risk findings structured.'},
                {'label': 'PostgreSQL state', 'detail': 'Documents, approvals, versions, and audit records remain durable and traceable.'},
                {'label': 'Redis + Celery', 'detail': 'Queue processing, retries, notifications, and recoverable job state.'},
                {'label': 'Docker delivery', 'detail': 'Container boundaries keep the Django, worker, and AI service setup repeatable.'},
                {'label': '136 backend tests', 'detail': 'Recorded local backend checks for the document workflow foundation.'},
            ],
            ai_evaluation=[
                {'metric': 'Groundedness / citation quality', 'evidence': 'Citation validation and source highlighting are part of the document workflow.', 'status': 'Implemented; benchmark data still to record.'},
                {'metric': 'Output accuracy', 'evidence': 'Structured extracted fields and risk findings are validated before they enter approval state.', 'status': 'Evaluation cases should be published with verified results.'},
                {'metric': 'Latency', 'evidence': 'Measure upload-to-result time across OCR, retrieval, and model processing.', 'status': 'Record p50 and p95 from a reproducible run.'},
                {'metric': 'Token cost', 'evidence': 'Compare provider and model usage per document task before choosing a default.', 'status': 'Record tokens and cost per successful task.'},
                {'metric': 'Failure handling', 'evidence': 'Retries, failed job state, and low-confidence human review are part of the workflow.', 'status': 'Exercise provider timeout and malformed-output cases.'},
            ],
            features=[
                'Requester, approver, auditor, and admin permissions',
                'Approval reminders, escalation rules, and immutable audit trails',
                'OCR, metadata extraction, privacy scanning, and risk assessment',
                'Secure versioning, corrections, comparisons, downloads, and expiring shares',
                'Compliance tools, integrations, data migration, and offline mobile drafts',
            ],
            challenges='Combining asynchronous AI processing with human approval, compliance evidence, secure sharing, and recoverable mobile uploads.',
            outcomes='A tested full-stack workflow foundation that makes document decisions traceable from upload through approval, archive, and audit.',
            architecture_nodes=[
                {'label': 'Flutter / Dart', 'detail': 'Mobile experience and offline drafts', 'node_type': 'client'},
                {'label': 'Django REST', 'detail': 'Auth, workflow, and compliance APIs', 'node_type': 'service'},
                {'label': 'FastAPI AI service', 'detail': 'OCR, extraction, and risk analysis', 'node_type': 'service'},
                {'label': 'Redis + Celery', 'detail': 'Async jobs and notifications', 'node_type': 'worker'},
                {'label': 'PostgreSQL', 'detail': 'Documents, approvals, and audit data', 'node_type': 'data'},
            ],
        ),
        _project(
            'Ministry of Defence Examination Platform',
            'Backend systems for a large examination management platform with candidate, exam, evaluation, and reporting workflows.',
            'Python, Django REST Framework, PostgreSQL, Redis, Celery, RBAC',
            role='Software Engineer - Full Stack Developer',
            built='Full-stack examination features, including React interfaces and 25+ production APIs for registration, examination workflows, evaluation, and reporting. PostgreSQL query optimization, Redis caching, Celery tasks, RBAC, and audit logging support the platform.',
            result='Delivered 25+ production APIs for a platform supporting thousands of users. PostgreSQL query optimization and Redis caching improved responsiveness; Celery, role-based access, and audit logging support the workflows.',
            metrics=[
                {'value': '25+', 'label': 'production APIs', 'detail': 'Registration, examination, evaluation, and reporting workflows.'},
            ],
            application_category='EducationalApplication',
        ),
        _project(
            'MindVerse AI - Learning Platform',
            'An AI learning platform with quizzes, competitive battles, rewards, leaderboards, and performance analytics.',
            'Python, Django, Django REST Framework, PostgreSQL, JWT, Ollama, Groq API',
            github_link='https://github.com/sartaj05/mindverse-ai',
            role='Backend developer',
            built='A reusable quiz engine and REST APIs, JWT user management, achievement tracking, and Ollama/Groq question generation with fallback handling.',
            result='Built reusable quiz and question-generation APIs for learning, competitive quizzes, rewards, and performance tracking, with provider fallback handling.',
            application_category='EducationalApplication',
        ),
        _project(
            'Document Image Summary Application',
            'A local-first Streamlit document assistant that extracts text from PDFs and images, compares files, and answers questions with grounded AI retrieval.',
            'Python, Streamlit, Gemini API, Ollama, FAISS/RAG, OCR, Docker',
            github_link='https://github.com/sartaj05/chat-with-docs-image',
            role='Python / AI application developer',
            built='Built a Streamlit workspace for PDF and image OCR, multi-collection hybrid retrieval, source navigation, document comparison, AI summarization, grounded chat, file management, and export workflows. Added Gemini Cloud and Ollama Offline provider modes with local account isolation and production-ready storage and queue integrations.',
            result='Delivered a portfolio-ready document intelligence workflow that turns uploaded files into searchable collections, traceable summaries, comparison diffs, and exportable chat results while remaining usable in local fallback mode.',
            application_category='ProductivityApplication',
            features=[
                'PDF and image extraction with optional layout-aware OCR.',
                'Multi-collection hybrid search with filters, source highlighting, and citation validation.',
                'AI document comparison with change summaries and unified diff output.',
                'Grounded document chat, configurable summaries, and TXT/Markdown/DOCX/PDF exports.',
                'Local account registration, isolated workspaces, saved searches, bookmarks, and chat history.',
                'Gemini Cloud and Ollama Offline provider modes with queue, storage, quota, and observability integrations.',
            ],
            screenshot_urls=[
                {
                    'url': '/static/images/projects/chat-with-docs-login.png',
                    'alt': 'Chat With Docs Image local workspace sign-in screen',
                    'caption': 'Local workspace sign-in - isolated document workspaces with local fallback mode clearly surfaced.',
                },
                {
                    'url': '/static/images/projects/chat-with-docs-dashboard.png',
                    'alt': 'Chat With Docs Image document summary dashboard with collection search and AI tools',
                    'caption': 'Document Summary Assistant dashboard - collection search, document comparison, summarization, and chat workflows in one workspace.',
                },
            ],
        ),
        _project(
            'BazaarFlow — Local Merchant Commerce Platform',
            'A multi-shop commerce and operations platform for local merchants, with shop-branded storefronts and role-aware dashboards.',
            'Python, Django 5, Django ORM, SQLite, PostgreSQL, Django Templates, HTML, CSS, JavaScript, Razorpay, WhatsApp Cloud API, Twilio Verify, Web Push, ReportLab, OpenPyXL',
            github_link='https://github.com/sartaj05/BazaarFlow',
            role='Full-stack Django developer',
            built='Built a multi-shop storefront and operations system with customer accounts, a shop-scoped catalog, product variants, checkout, inventory and supplier ledgers, delivery configuration, order management, support, and business reporting. Added integrations for Razorpay, WhatsApp Cloud API, and Twilio Verify, plus GST invoices, PWA install support, and push notifications.',
            result='Delivered a portfolio MVP connecting customer ordering with shop-owner workflows across catalog, payments, inventory, fulfillment, support, and reporting.',
            slug='bazaarflow-local-merchant-commerce-platform',
            problem='Independent merchants need a branded online storefront and a dependable way to connect product discovery, customer orders, payments, stock, and day-to-day shop operations.',
            architecture='The application uses Django views, models, and server-rendered templates, separated into accounts, shops, products, and orders. Shop-scoped permissions protect owner and staff workflows. SQLite supports local development and PostgreSQL is the production database target; Razorpay, WhatsApp Cloud API, and Twilio Verify sit behind provider integrations.',
            features=[
                'Shop-branded storefronts with product search, category filters, variants, wishlists, reviews, and product questions',
                'Customer OTP accounts, saved addresses, order history, and one-click reorder',
                'WhatsApp and Razorpay checkout with delivery zones, delivery slots, and click-and-collect',
                'Shop dashboard for products, orders, staff roles, customers, analytics, and reports',
                'Inventory movement history, supplier purchases, low-stock alerts, and product imports',
                'Coupons, loyalty points, gift-card credit, GST calculations, and invoice PDFs',
                'Customer support tickets, return decisions, refund tracking, and order notifications',
                'Installable PWA, opt-in browser push, shop QR codes, and verified custom domains',
            ],
            challenges='Keeping shop data isolated while handling order state, payment verification, and inventory reservations safely across customer and owner workflows.',
            outcomes='A broad local-commerce portfolio MVP with clear account, shop, catalog, and order boundaries. Provider credentials and launch operations require deployment-specific setup.',
            architecture_nodes=[
                {'label': 'Customer / staff', 'detail': 'Storefront and role-aware dashboard', 'node_type': 'client'},
                {'label': 'Django', 'detail': 'Accounts, shops, catalog, and orders', 'node_type': 'service'},
                {'label': 'PostgreSQL', 'detail': 'Production data and shop scope', 'node_type': 'data'},
                {'label': 'Provider integrations', 'detail': 'Razorpay, WhatsApp, and OTP', 'node_type': 'external'},
            ],
            workflow_steps=[
                {'title': 'Browse a shop', 'detail': 'Explore a shop-branded catalog, search products, and build a cart.', 'icon': 'fa-store'},
                {'title': 'Place the order', 'detail': 'Validate checkout details and save the order before an external handoff.', 'icon': 'fa-bag-shopping'},
                {'title': 'Open WhatsApp', 'detail': 'Prepare an order summary for the customer to send to the shop.', 'icon': 'fa-comment-dots'},
                {'title': 'Manage the order', 'detail': 'Shop owners and staff review orders and update their status in the dashboard.', 'icon': 'fa-list-check'},
                {'title': 'Keep the customer updated', 'detail': 'Customers can track activity; opted-in customers can receive status updates.', 'icon': 'fa-bell'},
            ],
            application_category='BusinessApplication',
        ),
        _project(
            'EduFlow — Multi-Tenant School Management Platform',
            'A school-management platform connecting academics, attendance, fees, admissions, payroll, notifications, and reporting across web and mobile clients.',
            'Python, Flask, Flask-SQLAlchemy, SQLAlchemy, PostgreSQL, Flask-Migrate, Alembic, React, Vite, React Router, Flutter, Riverpod, Dio, Firebase Messaging, Redis',
            github_link='https://github.com/sartaj05/Flak-API---For-School-Management-System-app',
            frontend_link='https://github.com/sartaj05/school-management-frontend',
            role='Full-stack platform developer',
            built='Built a versioned Flask REST API and connected React and Flutter clients. Implemented school-per-schema tenancy with server-derived school context and role/record ownership checks. Added school and user administration, academic workflows, fee and payment operations, payroll, leave, library, hostel, inventory, transport foundations, parent/student portals, notifications, audit history, and reports.',
            result='Recorded local checks: 329 backend tests passed (144 skipped), 92 React tests passed, and 199 Flutter tests passed. React lint and build passed against a placeholder API URL. Live staging workflows, a signed Android build, and device verification remain unconfirmed.',
            slug='eduflow-multi-tenant-school-management-platform',
            problem='Schools need shared academic and operational workflows, while keeping each school’s records isolated and each user’s access limited to their role and linked records.',
            architecture='React web and Flutter mobile clients use the same versioned Flask REST API. The API derives tenant context from the authenticated account and checks role and record ownership before access. PostgreSQL stores platform data separately from per-school schemas; Flask-Migrate/Alembic manages migrations. Redis and a worker support operational foundations, with payment, messaging, storage, and Firebase integrations behind provider boundaries.',
            features=[
                'School and user administration for Super Admins, school admins, teachers, students, parents, accounts staff, hostel staff, and drivers',
                'Academic workflows for classes, subjects, attendance, timetables, exams, homework, and admissions',
                'Fees, payment records, webhooks, receipts, refunds, settlement, and reconciliation workflows',
                'Payroll, leave, library, hostel, inventory, assets, transport foundations, and school operations',
                'Parent and student portals, messaging, notifications, audit history, analytics, and PDF/XLSX/CSV reports',
                'React web and Flutter mobile clients connected to the same versioned API',
                'School-per-schema PostgreSQL tenancy with server-derived context and role/ownership checks',
                'Cross-stack automated checks for backend, tenant isolation, React, and Flutter workflows',
            ],
            challenges='Enforcing school-level data boundaries consistently across multiple roles, protected API surfaces, and both web and mobile clients.',
            outcomes='A substantial portfolio and staging-ready project. The documented local checks are not evidence of a live three-client staging release; Flutter analyzer findings and real-device verification remain open.',
            verification='Recorded local checks: Flask API — 329 tests passed across 109 subtests, 144 skipped; React — 92 tests passed, lint passed, and production build passed with a placeholder staging API URL; Flutter — 199 tests passed, with one skipped. Flutter analysis reports 170 info-level findings and exits nonzero. No live three-client staging workflow, signed staging APK, or real-device workflow was verified.',
            metrics=[
                {'value': '329', 'label': 'backend tests passed', 'detail': 'Recorded Flask API checks; 144 tests were skipped.'},
                {'value': '92', 'label': 'React tests passed', 'detail': 'Recorded client checks with lint and production build passing.'},
                {'value': '199', 'label': 'Flutter tests passed', 'detail': 'Recorded checks with one test skipped.'},
            ],
            application_category='EducationalApplication',
            architecture_nodes=[
                {'label': 'React / Flutter', 'detail': 'Web and mobile clients', 'node_type': 'client'},
                {'label': 'Flask REST API', 'detail': 'Versioned workflows and access checks', 'node_type': 'service'},
                {'label': 'PostgreSQL', 'detail': 'Platform and school schemas', 'node_type': 'data'},
                {'label': 'Redis / worker', 'detail': 'Notifications and operations', 'node_type': 'worker'},
                {'label': 'Provider services', 'detail': 'Payments, messaging, storage, Firebase', 'node_type': 'external'},
            ],
            screenshot_urls=[
                {
                    'url': '/static/images/projects/eduflow-school-admin-dashboard.png',
                    'alt': 'EduFlow school administrator dashboard showing school navigation, student and employee totals, attendance, and quick links',
                    'caption': 'School admin workspace — school overview, people, academics, fees, exams, and attendance at a glance.',
                },
                {
                    'url': '/static/images/projects/eduflow-student-portal.png',
                    'alt': 'EduFlow student portal showing attendance, assignments, fee balance, library loans, and learning navigation',
                    'caption': 'Student portal — a role-specific view of attendance, assignments, fees, library, documents, and messages.',
                },
            ],
        ),
    ]


def _content_database_enabled():
    return getattr(settings, 'CONTENT_DB_ENABLED', False)


def get_projects():
    """Prefer published admin content, but never make the public site depend on it."""
    if _content_database_enabled():
        try:
            records = list(Project.objects.all())
            if records:
                defaults = get_default_projects()
                managed = {record.slug: record for record in records}
                projects = [
                    managed[project.slug] if project.slug in managed and managed[project.slug].published else project
                    for project in defaults
                    if project.slug not in managed or managed[project.slug].published
                ]
                default_slugs = {project.slug for project in defaults}
                projects.extend(record for record in records if record.published and record.slug not in default_slugs)
                return projects or defaults
        except DatabaseError:
            logger.info('Project content table unavailable; using code-backed projects.')
    return get_default_projects()


def _blog_code_sample(category):
    return {
        'Python / Django': "serializer.is_valid(raise_exception=True)\nservice.transition(order, actor=request.user)",
        'Data / PostgreSQL': "EXPLAIN (ANALYZE, BUFFERS)\nSELECT id, status FROM orders\nWHERE workspace_id = %s ORDER BY created_at DESC;",
        'AI / Product engineering': "result = await provider.generate(request)\nreturn validate(result) or fallback_response()",
    }.get(category, "measure_before_change()\nship_with_a_clear_fallback()")


def _blog_post(slug, category, title, excerpt, read_time, tags, body, code_sample=''):
    return SimpleNamespace(
        slug=slug,
        category=category,
        title=title,
        excerpt=excerpt,
        read_time=read_time,
        tags=tags,
        body=body,
        code_sample=code_sample or _blog_code_sample(category),
    )


def get_default_blog_posts():
    """Code-backed field notes for the database-free portfolio mode."""
    return [
        _blog_post(
            'designing-django-apis-that-age-well',
            'Python / Django',
            'Designing Django APIs that age well',
            'A practical checklist for APIs that stay readable as workflows, permissions, and clients grow.',
            '6 min read',
            ['Django REST Framework', 'API design', 'Maintainability'],
            [
                'A good API is more than a collection of endpoints. It is a stable contract between the product workflow and every client that depends on it.',
                'I start by naming the workflow before naming the route. That keeps serializers, permissions, and status transitions close to the business behaviour instead of letting the URL structure drive the design.',
                'Consistency matters just as much. Predictable response shapes, explicit validation, useful error messages, and small focused views make an API easier to test and safer to extend.',
                'The final check is operational: add logging around important state changes, protect sensitive actions with clear authorization rules, and document the decisions that future contributors will otherwise have to rediscover.',
            ],
        ),
        _blog_post(
            'where-postgresql-performance-actually-starts',
            'Data / PostgreSQL',
            'Where PostgreSQL performance actually starts',
            'Before reaching for a cache, inspect the query plan, the access pattern, and the shape of the data being returned.',
            '5 min read',
            ['PostgreSQL', 'Query planning', 'Performance'],
            [
                'Performance work usually becomes clearer when the question is narrowed to one request and one query. Measure the slow path first; otherwise it is easy to optimize the wrong thing.',
                'The biggest wins often come from reducing unnecessary rows, selecting only the fields a response needs, and adding indexes that match real filters and ordering. A query plan explains whether the database can use those decisions.',
                'Caching still has an important role, especially for repeated read-heavy work. But it should be introduced with a clear invalidation rule and a known freshness trade-off, not as a substitute for understanding the query.',
                'Small measurements after each change make the result durable. Record the before and after timings, keep representative data in the test environment, and watch for improvements that disappear at production scale.',
            ],
        ),
        _blog_post(
            'building-ai-features-with-a-reliable-fallback',
            'AI / Product engineering',
            'Building AI features with a reliable fallback',
            'AI integrations feel much more useful when the surrounding product remains predictable when a model is slow, unavailable, or uncertain.',
            '7 min read',
            ['AI integration', 'Resilience', 'User experience'],
            [
                'An AI call is an external dependency, so it deserves the same timeout, error handling, and observability as any other service. The interface should never make a user guess whether work is still happening.',
                'A useful fallback can be a smaller model, a cached result, a deterministic workflow, or a clear request to try again. The right choice depends on whether the feature is assisting, generating, or blocking the user.',
                'I also prefer structured outputs and validation around model responses. It keeps downstream code boring, makes failures visible, and creates a clean place to add a second provider later.',
                'The product promise should be simple: the intelligent path is helpful when it works, and the core workflow still makes sense when it does not.',
            ],
        ),
        _blog_post(
            'improving-a-full-stack-tech-stack-one-boundary-at-a-time',
            'Architecture / Tech stack',
            'Improving a full-stack tech stack one boundary at a time',
            'A practical way to make a React, Django, PostgreSQL, Redis, and Celery stack more reliable without adding complexity for its own sake.',
            '6 min read',
            ['React', 'Django REST', 'PostgreSQL', 'Redis', 'Celery'],
            [
                'A stack improves when each tool has a clear job. React owns the interaction, Django REST owns the product contract, PostgreSQL owns durable state, Redis supports fast repeated work, and Celery moves slow jobs away from the request path.',
                'I usually start at the boundary that is causing the most friction. If the API is hard to change, make serializers and permissions explicit. If the database is slow, measure the query plan before adding a cache. If a job is unreliable, make its status and retry behaviour visible.',
                'The best improvements are boring to use. Shared response shapes, typed payloads, idempotent workers, structured logs, and health checks give the next feature a safer path without forcing every contributor to understand the whole system at once.',
                'Docker and CI then turn those boundaries into repeatable checks. Build the same services, run the same tests, and keep the deployment assumptions close to the code so the stack gets easier to operate as it grows.',
            ],
            code_sample='''# Keep the request path small and observable
task_id = rebuild_report.delay(report.id)
return {"status": "queued", "task_id": task_id.id}''',
        ),
    ]


def get_blog_posts():
    if _content_database_enabled():
        try:
            records = list(BlogPost.objects.all())
            if records:
                defaults = get_default_blog_posts()
                managed = {post.slug: post for post in records}
                posts = [
                    managed[post.slug] if post.slug in managed and managed[post.slug].published else post
                    for post in defaults
                    if post.slug not in managed or managed[post.slug].published
                ]
                default_slugs = {post.slug for post in defaults}
                posts.extend(post for post in records if post.published and post.slug not in default_slugs)
                for post in posts:
                    if isinstance(post, BlogPost):
                        post.tags = post.tag_list
                        post.body = post.body_paragraphs
                        post.code_sample = _blog_code_sample(post.category)
                return posts or defaults
        except DatabaseError:
            logger.info('Blog content table unavailable; using code-backed posts.')
    return get_default_blog_posts()


def _experience(company, position, duration, location, description, technologies):
    return SimpleNamespace(
        company=company,
        position=position,
        duration=duration,
        location=location,
        description=description,
        technologies=technologies,
        tech_list=[item.strip() for item in technologies.split(',') if item.strip()],
    )


def get_default_experiences():
    return [
        _experience(
            'Createch Software Pvt. Ltd.',
            'Software Engineer - Full Stack Developer',
            'Jan 2025 – Present',
            'Client: Ministry of Defence',
            'Developing and maintaining full-stack features for an examination management platform supporting thousands of users. Delivered 25+ production-grade Django REST APIs for registration, examination workflows, evaluation, and reporting, and developed React interfaces for backend-driven workflows. Improved responsiveness through PostgreSQL query optimization and Redis caching; implemented Celery task processing, RBAC, and audit logging.',
            'Python, Django REST Framework, PostgreSQL, Redis, Celery, JWT, RBAC',
        ),
        _experience(
            'Mobiloitte Technologies',
            'Software Developer - Python/Django/AI/ML',
            'Oct 2024 – Dec 2024',
            'Full-time role',
            'Developed Python, Django, and FastAPI backend services and REST APIs. Implemented JWT authentication, role-based authorization, and relational models; optimized SQL queries and used Docker for deployment consistency.',
            'Python, Django, FastAPI, REST APIs, JWT, Docker',
        ),
    ]


def get_experiences():
    if _content_database_enabled():
        try:
            records = list(Experience.objects.all())
            if records:
                return [record for record in records if record.published] or get_default_experiences()
        except DatabaseError:
            logger.info('Experience content table unavailable; using code-backed experience.')
    return get_default_experiences()


def get_skills():
    if _content_database_enabled():
        try:
            records = list(Skill.objects.all())
            if records:
                grouped = defaultdict(list)
                for skill in records:
                    if skill.published:
                        grouped[skill.category].append(skill)
                return dict(grouped) or get_default_skills()
        except DatabaseError:
            logger.info('Skill content table unavailable; using code-backed skills.')
    return get_default_skills()


def index(request):
    projects_data = get_projects()
    spotlight_slugs = (
        'docflow-ai-approval-platform',
        'hopeledger-charity-donation-transparency-platform',
        'bazaarflow-local-merchant-commerce-platform',
    )
    featured_projects = [project for slug in spotlight_slugs for project in projects_data if project.slug == slug]
    if len(featured_projects) < 3:
        included_slugs = {project.slug for project in featured_projects}
        featured_projects.extend(
            project for project in projects_data
            if project.is_featured and project.slug not in included_slugs
        )
    featured_projects = featured_projects[:3] or projects_data[:3]
    for project in featured_projects:
        project.preview_image = _project_preview_path(project)
        _attach_responsive_image_sources(project)
    context = {
        'featured_projects': featured_projects,
        'flagship_project': featured_projects[0] if featured_projects else None,
        'recent_posts': get_blog_posts()[:3],
        'recent_experience': get_experiences()[0],
        'skills_by_category': get_skills(),
        'current_year': _current_year(),
        'seo_title': 'Sartaj Ahamad | Python AI Application Engineer',
        'seo_description': 'Portfolio of Sartaj Ahamad, a Python AI application engineer building Django and FastAPI services, RAG workflows, PostgreSQL systems, and reliable LLM products.',
    }
    return render(request, 'portfolio/index.html', context)


def about(request):
    return render(request, 'portfolio/about.html', {
        'skills_by_category': get_skills(),
        'current_year': _current_year(),
        'seo_title': 'About Sartaj Ahamad | Full-Stack Software Engineer',
        'seo_description': 'Learn about Sartaj Ahamad, a full-stack software engineer building React interfaces, secure Python APIs, and reliable data systems.',
    })


def ai_engineering(request):
    return render(request, 'portfolio/ai_engineering.html', {
        'current_year': _current_year(),
        'seo_title': 'AI Engineering | Sartaj Ahamad',
        'seo_description': 'AI engineering work by Sartaj Ahamad: Python, Django, FastAPI, RAG, document intelligence, reliable LLM workflows, and production backend systems.',
    })


def projects(request):
    project_list = get_projects()
    for project in project_list:
        project.preview_image = _project_preview_path(project)
        _attach_responsive_image_sources(project)
        project.filter_tags = _project_filter_tags(project)
    project_filters = [
        {'value': 'all', 'label': 'All work', 'count': len(project_list)},
        *[
            {
                'value': value,
                'label': label,
                'count': sum(value in project.filter_tags for project in project_list),
            }
            for value, label, _pattern in PROJECT_FILTER_DEFINITIONS
        ],
    ]
    return render(request, 'portfolio/projects.html', {
        'projects': project_list,
        'project_filters': project_filters,
        'current_year': _current_year(),
        'seo_title': 'Projects | Sartaj Ahamad',
        'seo_description': 'Explore Sartaj Ahamad\'s backend and full-stack projects, including Furnivo, DocFlow AI, Django APIs, AI integrations, and production systems.',
    })


PROJECT_ENGINEERING_DECISIONS = {
    'furnivo-furniture-operations-quotation-saas': {
        'title': 'Carry workspace scope into payments and background jobs',
        'summary': (
            'I enforced workspace scope in the shared SQLAlchemy session so the Flask API applies '
            'a consistent boundary to workspace-owned records. A background job stores its workspace '
            'ID, and the worker restores that context when it runs. Payment callbacks verify the '
            'provider signature and find the workspace from the matching payment record before '
            'updating billing state.'
        ),
        'tradeoff': (
            'A separate worker keeps long-running operations off the request path. Once work moves '
            'outside a request, it can arrive more than once. I record provider event IDs so '
            'already-processed webhooks can be skipped, and persist job status so failed work '
            'can be retried.'
        ),
        'contribution': (
            'I built the workspace access checks and query scoping, the Stripe and Razorpay '
            'payment workflows, and the worker service for notifications and database backups.'
        ),
    },
    'docflow-ai-approval-platform': {
        'title': 'Separate AI analysis from the approval decision',
        'summary': (
            'I moved attachment processing to Celery so an upload can finish while the worker '
            'extracts text and calls the FastAPI analysis service. The worker saves the summary, '
            'extracted fields, and risk findings. Django uses that information alongside its '
            'approval workflow and policies.'
        ),
        'tradeoff': (
            'Keeping analysis asynchronous means its status can change after upload. Low-confidence '
            'results go to human review. If processing fails, Celery requeues the attachment and '
            'retries with increasing delays. Once retries run out, the attachment is marked failed '
            'and keeps the error so the failure can be investigated and the analysis rerun.'
        ),
        'contribution': (
            'I built the role-based Django approval and audit workflows, the Celery attachment '
            'processing pipeline, and the FastAPI integration for extraction and risk analysis.'
        ),
    },
}


def project_detail(request, slug):
    projects = get_projects()
    project = next((item for item in projects if item.slug == slug), None)
    if project is None:
        raise Http404('Project not found')
    defaults = PROJECT_ENGINEERING_DECISIONS.get(slug, {})
    decision = {
        field: getattr(project, f'decision_{field}', '').strip() or defaults.get(field, '')
        for field in ('title', 'summary', 'tradeoff', 'contribution')
    }
    context = {
        'project': project,
        'decision': decision,
        'related_projects': [item for item in projects if item.slug != slug][:3],
        'current_year': _current_year(),
    }
    seo = _project_seo(project)
    context.update(seo)
    context['project_preview_image'] = _project_preview_path(project)
    project.preview_image = context['project_preview_image']
    _attach_responsive_image_sources(project)
    context['project_preview_width'] = project.preview_width
    context['project_preview_height'] = project.preview_height
    return render(request, 'portfolio/project_detail.html', context)


def experience(request):
    return render(request, 'portfolio/experience.html', {
        'experiences': get_experiences(),
        'current_year': _current_year(),
        'seo_title': 'Experience | Sartaj Ahamad',
        'seo_description': 'Professional experience building Python, Django, FastAPI, PostgreSQL, Redis, Celery, and AI-backed systems for real product workflows.',
    })


def blog(request):
    posts = get_blog_posts()
    return render(request, 'portfolio/blog.html', {
        'posts': posts,
        'blog_categories': sorted({post.category for post in posts}, key=str.casefold),
        'current_year': _current_year(),
        'seo_title': 'Backend Engineering Blog | Sartaj Ahamad',
        'seo_description': 'Practical field notes from Sartaj Ahamad on Python, Django APIs, PostgreSQL performance, AI integrations, and reliable software design.',
    })


def blog_detail(request, slug):
    posts = get_blog_posts()
    post = next((item for item in posts if item.slug == slug), None)
    if post is None:
        raise Http404('Blog post not found')
    related_posts = [item for item in posts if item.slug != slug and item.category == post.category]
    related_posts += [item for item in posts if item.slug != slug and item.category != post.category]
    context = {
        'post': post,
        'related_posts': related_posts[:3],
        'current_year': _current_year(),
    }
    context.update(_blog_seo(post))
    return render(request, 'portfolio/blog_detail.html', context)


def blog_feed(request):
    """Expose the code-backed and managed field notes as a small RSS 2.0 feed."""
    site_url = settings.SITE_URL.rstrip('/')
    items = []
    for post in get_blog_posts():
        post_url = f'{site_url}{reverse("blog_detail", args=[post.slug])}'
        description = escape(post.excerpt)
        items.append(
            '    <item>\n'
            f'      <title>{escape(post.title)}</title>\n'
            f'      <link>{escape(post_url)}</link>\n'
            f'      <guid isPermaLink="true">{escape(post_url)}</guid>\n'
            f'      <description>{description}</description>\n'
            f'      <category>{escape(post.category)}</category>\n'
            '    </item>'
        )
    content = '<?xml version="1.0" encoding="UTF-8"?>\n'
    content += '<rss version="2.0"><channel>\n'
    content += f'  <title>{escape("Sartaj Ahamad — Field Notes")}</title>\n'
    content += f'  <link>{escape(site_url + reverse("blog"))}</link>\n'
    content += f'  <description>{escape("Practical notes on Python, Django APIs, PostgreSQL, AI integrations, and reliable software design.")}</description>\n'
    content += '\n'.join(items)
    content += '\n</channel></rss>\n'
    return HttpResponse(content, content_type='application/rss+xml; charset=utf-8')


def contact(request):
    if request.method != 'POST':
        return render(request, 'portfolio/contact.html', _contact_context())

    try:
        if _contact_rate_limited(request):
            return _contact_error(
                request,
                'Too many contact attempts from this address. Please wait a few minutes or use the email link below.',
                status=429,
            )
        return _process_contact_submission(request)
    except Exception:
        logger.exception('Unexpected error while processing portfolio contact form')
        return _contact_error(
            request,
            'The form could not be processed. Please use the email link to send your message.',
            status=500,
        )


def privacy(request):
    return render(request, 'portfolio/privacy.html', {
        'current_year': _current_year(),
        'seo_title': 'Privacy | Sartaj Ahamad',
        'seo_description': 'How Sartaj Ahamad handles contact messages and optional privacy-friendly analytics on this portfolio.',
    })


@staff_member_required
def dashboard(request):
    """Show lightweight, staff-only portfolio activity without adding a third-party dashboard."""
    since = timezone.now() - datetime.timedelta(days=7)
    page_views = PortfolioEvent.objects.filter(event_type='page_view')
    project_names = {project.slug: project.title for project in get_projects()}
    blog_names = {post.slug: post.title for post in get_blog_posts()}

    popular_projects = [
        SimpleNamespace(
            name=project_names.get(row['project_slug'], row['project_slug']),
            views=row['views'],
        )
        for row in page_views.exclude(project_slug='')
        .values('project_slug')
        .annotate(views=Count('id'))
        .order_by('-views', 'project_slug')[:5]
    ]
    popular_posts = [
        SimpleNamespace(
            name=blog_names.get(row['blog_slug'], row['blog_slug']),
            views=row['views'],
        )
        for row in page_views.exclude(blog_slug='')
        .values('blog_slug')
        .annotate(views=Count('id'))
        .order_by('-views', 'blog_slug')[:5]
    ]
    return render(request, 'portfolio/dashboard.html', {
        'current_year': _current_year(),
        'total_views': page_views.count(),
        'recent_views': page_views.filter(created_at__gte=since).count(),
        'total_contacts': ContactSubmission.objects.count(),
        'recent_contacts': ContactSubmission.objects.filter(created_at__gte=since).count(),
        'popular_projects': popular_projects,
        'popular_posts': popular_posts,
        'recent_submissions': ContactSubmission.objects.all()[:8],
    })


def healthz(request):
    response = JsonResponse({'status': 'ok', 'service': 'portfolio'})
    response['Cache-Control'] = 'no-store'
    return response


def readyz(request):
    """Verify the dependencies required to serve managed content and rate limits."""
    checks = {}
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        checks['database'] = 'ok'
    except DatabaseError:
        logger.exception('Readiness database check failed')
        checks['database'] = 'failed'

    try:
        cache_key = 'portfolio:readiness-check'
        cache.set(cache_key, 'ok', timeout=15)
        checks['cache'] = 'ok' if cache.get(cache_key) == 'ok' else 'failed'
    except Exception:
        logger.exception('Readiness cache check failed')
        checks['cache'] = 'failed'

    ready = all(value == 'ok' for value in checks.values())
    response = JsonResponse({
        'status': 'ready' if ready else 'not_ready',
        'service': 'portfolio',
        'checks': checks,
    }, status=200 if ready else 503)
    response['Cache-Control'] = 'no-store'
    return response


def _contact_rate_limited(request):
    """Throttle repeated submissions without storing the visitor's raw IP address."""
    address = request.META.get('REMOTE_ADDR', 'unknown')
    email = request.POST.get('email', '').strip().lower()
    identity = f'{address}|{email or "anonymous"}'
    digest = hashlib.sha256(identity.encode('utf-8')).hexdigest()[:32]
    key = f'portfolio:contact-rate:{digest}'
    current = cache.get(key, 0)
    next_count = int(current) + 1
    cache.set(key, next_count, timeout=settings.CONTACT_RATE_LIMIT_WINDOW)
    return next_count > settings.CONTACT_RATE_LIMIT_MAX


def _send_web3forms(payload):
    request = urllib.request.Request(
        'https://api.web3forms.com/submit',
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'Accept': 'application/json'},
        method='POST',
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        result = json.loads(response.read().decode('utf-8'))
    if not result.get('success'):
        raise RuntimeError(result.get('message') or 'Web3Forms rejected the submission')


def _process_contact_submission(request):

    name = request.POST.get('name', '').strip()
    email = request.POST.get('email', '').strip()
    subject = request.POST.get('subject', '').strip()
    message = request.POST.get('message', '').strip()
    inquiry_type = request.POST.get('inquiry_type', 'general').strip()
    project_type = request.POST.get('project_type', '').strip()
    budget_range = request.POST.get('budget_range', '').strip()
    timeline = request.POST.get('timeline', '').strip()

    if request.POST.get('website', '').strip():
        return _contact_error(request, 'Your message could not be sent. Please try again.')
    try:
        form_started = float(request.POST.get('form_started', '0'))
    except (TypeError, ValueError):
        form_started = 0
    if not form_started or time.time() - form_started < 2:
        return _contact_error(request, 'Please take a moment to review your message and try again.')
    if not all([name, email, subject, message]):
        return _contact_error(request, 'All fields are required.')
    if inquiry_type not in {'general', 'project'}:
        return _contact_error(request, 'Please choose a valid inquiry type.')
    if inquiry_type == 'project' and not all([project_type, timeline]):
        return _contact_error(request, 'Please select a project type and preferred timeline.')

    project_details = ''
    if inquiry_type == 'project':
        project_details = f'''Project type: {project_type}
Estimated budget: {budget_range or 'Not provided'}
Preferred timeline: {timeline}
'''
    email_body = f'''New contact form submission from your portfolio website:

Inquiry type: {'Project inquiry' if inquiry_type == 'project' else 'General message'}
Name: {name}
Email: {email}
Subject: {subject}
{project_details}

Message:
{message}

---
Sent from Portfolio Contact Form
'''
    submission = None
    try:
        submission = ContactSubmission.objects.create(
            name=name,
            email=email,
            subject=subject,
            message=message,
            inquiry_type=inquiry_type,
            project_type=project_type,
            budget_range=budget_range,
            timeline=timeline,
        )
    except DatabaseError:
        logger.exception('Could not save portfolio contact submission')

    try:
        if settings.WEB3FORMS_ACCESS_KEY:
            _send_web3forms({
                'access_key': settings.WEB3FORMS_ACCESS_KEY,
                'name': name,
                'email': email,
                'subject': f'Portfolio Contact: {subject}',
                'message': email_body,
                'from_name': 'Sartaj Ahamad Portfolio',
                'replyto': email,
                'botcheck': '',
            })
        elif settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD:
            send_mail(
                subject=f'Portfolio Contact: {subject}',
                message=email_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.CONTACT_RECIPIENT],
                fail_silently=False,
            )
        else:
            raise RuntimeError('No contact delivery provider is configured')
    except BadHeaderError:
        logger.error('Invalid header found when sending contact email')
        if submission:
            submission.status = 'failed'
            submission.save(update_fields=['status'])
        return _contact_error(request, 'Your message could not be sent. Please check the subject and try again.', status=400)
    except Exception:
        logger.exception('Failed to deliver portfolio contact submission')
        if submission:
            submission.status = 'failed'
            submission.save(update_fields=['status'])
        return _contact_error(request, 'Your message could not be sent right now. Please email me directly.', status=503)

    if submission:
        submission.status = 'sent'
        submission.save(update_fields=['status'])
    try:
        PortfolioEvent.objects.create(event_type='contact_submitted', path='/contact/')
    except DatabaseError:
        logger.exception('Could not record portfolio contact event')

    success_msg = "Thank you for your message! I'll get back to you soon."
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': success_msg})
    return render(request, 'portfolio/contact.html', _contact_context(form_success=success_msg))


def robots_txt(request):
    content = '\n'.join([
        'User-agent: *',
        'Allow: /',
        'Disallow: /admin/',
        'Disallow: /dashboard/',
        'Disallow: /healthz/',
        'Disallow: /readyz/',
        f'Sitemap: {settings.SITE_URL}/sitemap.xml',
    ])
    return HttpResponse(content, content_type='text/plain')


def sitemap_xml(request):
    def lastmod(value=None):
        if value:
            if isinstance(value, datetime.datetime):
                return value.date().isoformat()
            if isinstance(value, datetime.date):
                return value.isoformat()
        return getattr(settings, 'SITE_LASTMOD', '') or datetime.date.today().isoformat()

    def sitemap_entry(url, modified=None):
        return f'  <url><loc>{escape(url)}</loc><lastmod>{lastmod(modified)}</lastmod></url>'

    page_names = ['index', 'about', 'projects', 'experience', 'blog', 'contact', 'privacy']
    urls = [sitemap_entry(f'{settings.SITE_URL}{reverse(name)}') for name in page_names]
    urls.extend(
        sitemap_entry(
            f'{settings.SITE_URL}{reverse("project_detail", args=[project.slug])}',
            getattr(project, 'updated_at', None) if isinstance(project, Project) else None,
        )
        for project in get_projects()
    )
    urls.extend(
        sitemap_entry(
            f'{settings.SITE_URL}{reverse("blog_detail", args=[post.slug])}',
            getattr(post, 'updated_at', None) if isinstance(post, BlogPost) else None,
        )
        for post in get_blog_posts()
    )
    content = '<?xml version="1.0" encoding="UTF-8"?>\n'
    content += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    content += '\n'.join(urls)
    content += '\n</urlset>\n'
    return HttpResponse(content, content_type='application/xml')
