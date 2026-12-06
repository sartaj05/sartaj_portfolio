import datetime
import logging
import time
from types import SimpleNamespace

from django.conf import settings
from django.core.mail import BadHeaderError, send_mail
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse

logger = logging.getLogger(__name__)


def _current_year():
    return datetime.datetime.now().year


def _contact_context(**extra):
    context = {
        'current_year': _current_year(),
        'form_started': int(time.time()),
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


def _project(title, description, technologies, featured=True, github_link='', live_link='', role='', built='', result=''):
    return SimpleNamespace(
        title=title,
        description=description,
        technologies=technologies,
        github_link=github_link,
        live_link=live_link,
        role=role,
        built=built,
        result=result,
        is_featured=featured,
        created_date=datetime.date.today(),
        tech_list=[item.strip() for item in technologies.split(',') if item.strip()],
    )


def get_default_projects():
    return [
        _project(
            'Ministry of Defence Examination Platform',
            'Backend systems for a large examination management platform with candidate, exam, evaluation, and reporting workflows.',
            'Python, Django REST Framework, PostgreSQL, Redis, Celery, RBAC',
            role='Software Engineer - Python Backend',
            built='25+ production APIs for registration, examination workflows, evaluation, and reporting, with query optimization, Redis caching, Celery tasks, RBAC, and audit logging.',
            result='Delivered 25+ production APIs for a platform supporting thousands of users.',
        ),
        _project(
            'MindVerse AI - Learning Platform',
            'An AI learning platform with quizzes, competitive battles, rewards, leaderboards, and performance analytics.',
            'Python, Django, Django REST Framework, PostgreSQL, JWT, Ollama, Groq API',
            github_link='https://github.com/sartaj05/mindverse-ai',
            role='Backend developer',
            built='A reusable quiz engine and REST APIs, JWT user management, achievement tracking, and Ollama/Groq question generation with fallback handling.',
            result='Question generation and quiz APIs support multiple learning and competition workflows.',
        ),
        _project(
            'Document Image Summary Application',
            'An AI application that extracts, processes, and summarizes content from PDFs and images.',
            'Python, FastAPI, Streamlit, OpenAI API, Docker',
            github_link='https://github.com/sartaj05/chat-with-docs-image',
            role='Python backend developer',
            built='FastAPI services for document validation, processing, and OpenAI-powered content analysis.',
            result='Asynchronous processing, structured error handling, and Docker-based deployment.',
        ),
    ]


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
            'Software Engineer - Python Backend',
            'Jan 2025 - Present',
            'Client: Ministry of Defence',
            'Developing backend modules for an examination management platform supporting thousands of users. Delivered 25+ production-grade Django REST APIs for registration, examination workflows, evaluation, and reporting. Improved responsiveness through PostgreSQL query optimization and Redis caching; implemented Celery task processing, RBAC, and audit logging.',
            'Python, Django REST Framework, PostgreSQL, Redis, Celery, JWT, RBAC',
        ),
        _experience(
            'Mobiloitte Technologies',
            'Software Developer - Python/Django/AI/ML',
            'Oct 2024 - Dec 2024',
            'Full-time role',
            'Developed Python, Django, and FastAPI backend services and REST APIs. Implemented JWT authentication, role-based authorization, and relational models; optimized SQL queries and used Docker for deployment consistency.',
            'Python, Django, FastAPI, REST APIs, JWT, Docker',
        ),
    ]


def index(request):
    context = {
        'featured_projects': get_default_projects()[:3],
        'recent_experience': get_default_experiences()[0],
        'skills_by_category': get_default_skills(),
        'current_year': _current_year(),
    }
    return render(request, 'portfolio/index.html', context)


def about(request):
    return render(request, 'portfolio/about.html', {
        'skills_by_category': get_default_skills(),
        'current_year': _current_year(),
    })


def projects(request):
    return render(request, 'portfolio/projects.html', {
        'projects': get_default_projects(),
        'current_year': _current_year(),
    })


def experience(request):
    return render(request, 'portfolio/experience.html', {
        'experiences': get_default_experiences(),
        'current_year': _current_year(),
    })


def contact(request):
    if request.method != 'POST':
        return render(request, 'portfolio/contact.html', _contact_context())

    name = request.POST.get('name', '').strip()
    email = request.POST.get('email', '').strip()
    subject = request.POST.get('subject', '').strip()
    message = request.POST.get('message', '').strip()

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
    if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
        return _contact_error(request, 'Email delivery is not configured yet. Please use the direct email link below, or configure SMTP before deploying.', status=503)

    email_body = f'''New contact form submission from your portfolio website:

Name: {name}
Email: {email}
Subject: {subject}

Message:
{message}

---
Sent from Portfolio Contact Form
'''
    try:
        send_mail(
            subject=f'Portfolio Contact: {subject}',
            message=email_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.CONTACT_RECIPIENT],
            fail_silently=False,
        )
    except BadHeaderError:
        logger.error('Invalid header found when sending contact email')
        return _contact_error(request, 'Your message could not be sent. Please check the subject and try again.', status=400)
    except Exception:
        logger.exception('Failed to send contact email')
        return _contact_error(request, 'Your message could not be sent right now. Please email me directly.', status=503)

    success_msg = "Thank you for your message! I'll get back to you soon."
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': success_msg})
    return render(request, 'portfolio/contact.html', _contact_context(form_success=success_msg))


def robots_txt(request):
    content = '\n'.join([
        'User-agent: *',
        'Allow: /',
        f'Sitemap: {settings.SITE_URL}/sitemap.xml',
    ])
    return HttpResponse(content, content_type='text/plain')


def sitemap_xml(request):
    page_names = ['index', 'about', 'projects', 'experience', 'contact']
    urls = [f'  <url><loc>{settings.SITE_URL}{reverse(name)}</loc></url>' for name in page_names]
    content = '<?xml version="1.0" encoding="UTF-8"?>\n'
    content += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    content += '\n'.join(urls)
    content += '\n</urlset>\n'
    return HttpResponse(content, content_type='application/xml')
