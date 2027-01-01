import time
from datetime import timedelta
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.core.checks import run_checks
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.template.loader import get_template
from django.utils import timezone

from .models import BlogPost, ContactSubmission, PortfolioEvent, Project, ProjectScreenshot


class PortfolioPageTests(TestCase):
    def test_code_backed_fallback_renders_when_content_db_is_disabled(self):
        with override_settings(CONTENT_DB_ENABLED=False):
            response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'HopeLedger')
        self.assertContains(response, 'DocFlow AI')

    def test_home_page_explains_how_i_work(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '03 / HOW I WORK')
        self.assertContains(response, 'Understand the workflow')
        self.assertContains(response, 'Design secure boundaries')
        self.assertContains(response, 'Ship, measure, and improve')

    def test_home_targets_python_ai_application_engineer_roles(self):
        response = self.client.get('/')

        self.assertContains(response, 'PYTHON AI APPLICATION ENGINEER')
        self.assertContains(response, 'Python AI application engineer')
        self.assertContains(response, 'Django, FastAPI')
        self.assertContains(response, 'Application Engineer')
        self.assertContains(response, '| Django, FastAPI')
        self.assertContains(response, '&amp; LLM Systems')

    def test_home_and_ai_page_offer_ai_focused_resume_download(self):
        home = self.client.get('/')
        ai_page = self.client.get('/ai-engineering/')
        resume = Path(settings.BASE_DIR, 'static', 'documents', 'sartaj-ahamad-ai-engineer-resume.txt')

        self.assertContains(home, 'sartaj-ahamad-ai-engineer-resume.txt')
        self.assertContains(ai_page, 'Download AI resume')
        self.assertTrue(resume.exists())
        self.assertIn('Python AI Application Engineer', resume.read_text(encoding='utf-8'))

    def test_home_leads_with_docflow_ai_as_the_flagship_project(self):
        response = self.client.get('/')

        self.assertEqual(response.context['flagship_project'].slug, 'docflow-ai-approval-platform')
        self.assertEqual(response.context['featured_projects'][0].slug, 'docflow-ai-approval-platform')

    def test_about_page_has_dedicated_engineering_approach(self):
        response = self.client.get('/about/')

        self.assertContains(response, '02 / ENGINEERING APPROACH')
        self.assertContains(response, 'Translate ambiguity into a workflow.')
        self.assertContains(response, 'Design the useful failure path.')

    def test_experience_page_keeps_django_production_foundation_prominent(self):
        response = self.client.get('/experience/')

        self.assertContains(response, 'Python engineering for')
        self.assertContains(response, 'PRODUCTION FOUNDATION')
        self.assertContains(response, '25+')
        self.assertContains(response, 'PostgreSQL')
        self.assertContains(response, 'Celery')
        self.assertContains(response, 'RBAC')
        self.assertContains(response, 'audit logging')

    def test_home_has_one_cursor_rotating_terminal_card(self):
        response = self.client.get('/')
        html = response.content.decode()

        self.assertEqual(html.count('data-cursor-rotate-card'), 1)
        self.assertContains(response, 'Interactive portfolio terminal card')
        self.assertContains(response, 'data-terminal-replay', count=1)
        self.assertContains(response, 'aria-label="Replay terminal animation"')

    def test_home_exposes_software_motion_surfaces(self):
        response = self.client.get('/')
        html = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(html.count('data-motion-tilt'), 4)

    def test_base_uses_local_icons_without_font_awesome_cdn(self):
        response = self.client.get('/')

        self.assertContains(response, '/static/css/icons.css')
        self.assertNotContains(response, 'cdnjs.cloudflare.com/ajax/libs/font-awesome')

    def test_base_exposes_install_metadata(self):
        response = self.client.get('/')

        self.assertContains(response, 'rel="manifest"')
        self.assertContains(response, '/static/site.webmanifest')
        self.assertContains(response, 'apple-mobile-web-app-title')

    def test_navigation_exposes_ai_lab_active_state_hook(self):
        response = self.client.get('/')

        self.assertContains(response, 'data-ai-lab-link')

    def test_ai_engineering_page_has_role_positioning_and_cta(self):
        response = self.client.get('/ai-engineering/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'AI ENGINEERING')
        self.assertContains(response, '25+ Django REST APIs')
        self.assertContains(response, 'DocFlow AI')
        self.assertContains(response, 'Discuss an AI role')

    def test_project_case_study_page_renders_architecture(self):
        response = self.client.get('/projects/furnivo-furniture-operations-quotation-saas/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'THE ARCHITECTURE')
        self.assertContains(response, 'React + Expo')
        self.assertContains(response, 'Catalog workspace with six products')

    def test_project_case_study_has_build_log_upgrade(self):
        response = self.client.get('/projects/furnivo-furniture-operations-quotation-saas/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '01 / CHALLENGE')
        self.assertContains(response, '02 / SOLUTION')
        self.assertContains(response, '03 / TECHNOLOGY STACK')
        self.assertContains(response, 'projectLightbox')
        self.assertContains(response, 'data-case-study-nav')

    def test_docflow_case_study_shows_complete_ai_pipeline(self):
        response = self.client.get('/projects/docflow-ai-approval-platform/')

        self.assertContains(response, 'AI WORKFLOW / END TO END')
        for step in ('OCR / ingest', 'Embeddings', 'Vector search', 'RAG context', 'Validate', 'Fallback', 'Human review'):
            with self.subTest(step=step):
                self.assertContains(response, step)

    def test_docflow_case_study_shows_fastapi_engineering_proof(self):
        response = self.client.get('/projects/docflow-ai-approval-platform/')

        self.assertContains(response, 'FASTAPI SERVICE / PROOF SURFACE')
        for proof in ('FastAPI + async boundary', 'Pydantic contracts', 'PostgreSQL state', 'Redis + Celery', 'Docker delivery', '136 backend tests'):
            with self.subTest(proof=proof):
                self.assertContains(response, proof)

    def test_docflow_case_study_shows_ai_evaluation_scorecard(self):
        response = self.client.get('/projects/docflow-ai-approval-platform/')

        self.assertContains(response, 'AI EVALUATION / QUALITY GATES')
        for metric in ('Groundedness / citation quality', 'Output accuracy', 'Latency', 'Token cost', 'Failure handling'):
            with self.subTest(metric=metric):
                self.assertContains(response, metric)
        self.assertContains(response, 'benchmark data still to record')

    def test_project_case_study_renders_recorded_metrics(self):
        response = self.client.get('/projects/eduflow-multi-tenant-school-management-platform/')

        self.assertContains(response, 'MEASURED OUTCOMES')
        self.assertContains(response, 'backend tests passed')
        self.assertContains(response, 'React tests passed')

    def test_project_cards_render_screenshots_or_project_previews(self):
        response = self.client.get('/projects/')
        html = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertIn('/static/images/projects/furnivo-catalog.png', html)
        self.assertIn('/static/images/og/docflow-ai.svg', html)
        self.assertGreaterEqual(html.count('project-card-screenshot'), 4)
        self.assertGreaterEqual(html.count('project-card-preview-image'), 4)

    def test_project_cards_include_problem_solution_result_preview(self):
        for path in ('/', '/projects/'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, '01 / PROBLEM')
                self.assertContains(response, '02 / SOLUTION')
                self.assertContains(response, '03 / RESULT')

    def test_project_index_exposes_core_stack_filters(self):
        response = self.client.get('/projects/')

        self.assertEqual(response.status_code, 200)
        for value, label in (
            ('react', 'React'),
            ('django', 'Django'),
            ('ai', 'AI'),
            ('postgresql', 'PostgreSQL'),
            ('api', 'APIs'),
        ):
            with self.subTest(value=value):
                self.assertContains(response, f'data-filter="{value}"')
                self.assertContains(response, label)

    @override_settings(CONTENT_DB_ENABLED=False)
    def test_project_pages_do_not_advertise_unavailable_live_demos(self):
        for path in ('/projects/', '/projects/docflow-ai-approval-platform/'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertNotContains(response, 'Live demo')
                self.assertNotContains(response, 'Verified live')

    def test_project_filters_are_rendered_from_project_data(self):
        response = self.client.get('/projects/')
        html = response.content.decode()

        self.assertContains(response, 'data-filter-count')
        self.assertGreaterEqual(html.count('data-filter="'), 6)

    def test_project_index_has_shareable_view_controls(self):
        response = self.client.get('/projects/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-project-share')
        self.assertContains(response, 'data-project-clear')
        self.assertContains(response, 'Copy view link')

    def test_ai_lab_uses_modern_image_sources_with_png_fallback(self):
        response = self.client.get('/')

        self.assertContains(response, 'type="image/avif"')
        self.assertContains(response, 'type="image/webp"')
        self.assertContains(response, '/static/images/ai-coding-core-3d.png')

    def test_ai_lab_demo_exposes_keyboard_tab_semantics(self):
        response = self.client.get('/')

        self.assertContains(response, 'aria-controls="aiDemoPanel"', count=3)
        self.assertContains(response, 'role="tabpanel"')
        self.assertContains(response, 'aria-labelledby="aiDemoTabSummarize"')
        self.assertContains(response, 'data-ai-demo-trigger="summarize"')

    def test_home_has_evidence_based_proof_section(self):
        response = self.client.get('/')

        self.assertContains(response, '08 / PROOF OF WORK')
        self.assertContains(response, '329')
        self.assertContains(response, '25+')
        self.assertContains(response, 'https://github.com/sartaj05/hopeledger_charity')
        self.assertContains(response, 'https://github.com/sartaj05/furnivo')
        self.assertContains(response, 'where-postgresql-performance-actually-starts')

    def test_contact_page_has_guided_project_brief_flow(self):
        response = self.client.get('/contact/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'BRIEF BUILDER / 01—03')
        self.assertContains(response, 'data-contact-step="scope"')
        self.assertContains(response, 'data-contact-step="context"')
        self.assertContains(response, 'data-contact-step="review"')
        self.assertContains(response, 'id="timeline"')
        self.assertContains(response, 'data-brief-label')
        self.assertContains(response, 'Choose a scope, add the context that matters')

    @override_settings(
        CONTACT_RATE_LIMIT_MAX=1,
        CONTACT_RATE_LIMIT_WINDOW=900,
        EMAIL_HOST_USER='',
        EMAIL_HOST_PASSWORD='',
        WEB3FORMS_ACCESS_KEY='',
    )
    def test_contact_rate_limit_blocks_repeated_attempts(self):
        cache.clear()
        payload = {
            'name': 'Test visitor',
            'email': 'visitor@example.com',
            'subject': 'A test message',
            'message': 'This is a test submission.',
            'inquiry_type': 'general',
            'form_started': str(time.time() - 5),
        }
        first = self.client.post('/contact/', payload)
        second = self.client.post('/contact/', payload)

        self.assertNotEqual(first.status_code, 429)
        self.assertEqual(second.status_code, 429)
        self.assertEqual(ContactSubmission.objects.filter(email='visitor@example.com').count(), 1)
        self.assertEqual(ContactSubmission.objects.get(email='visitor@example.com').status, 'failed')

    @override_settings(DEBUG=False, SECRET_KEY='your-secret-key-here-change-in-production')
    def test_production_checks_reject_the_default_secret(self):
        errors = run_checks(tags=['security'])

        self.assertTrue(any(error.id == 'portfolio.E001' for error in errors))

    @override_settings(CONTENT_DB_ENABLED=False)
    def test_flagship_decisions_render_without_the_content_database(self):
        cases = {
            'furnivo-furniture-operations-quotation-saas': 'worker restores that context',
            'docflow-ai-approval-platform': 'the attachment is marked failed',
        }
        for slug, detail in cases.items():
            with self.subTest(slug=slug):
                response = self.client.get(f'/projects/{slug}/')
                self.assertContains(response, 'id="engineering-decision"')
                self.assertContains(response, 'href="#engineering-decision"')
                self.assertContains(response, 'What I built')
                self.assertContains(response, detail)

    @override_settings(CONTENT_DB_ENABLED=True)
    def test_managed_decision_overrides_only_the_fields_that_are_filled(self):
        project = Project.objects.create(
            title='Managed DocFlow',
            slug='docflow-ai-approval-platform',
            short_description='Managed case study',
            technologies='Django, Celery',
            decision_title='Managed decision title',
            decision_contribution='I implemented the review queue.',
        )

        response = self.client.get(f'/projects/{project.slug}/')

        self.assertContains(response, 'Managed decision title')
        self.assertContains(response, 'I implemented the review queue.')
        self.assertContains(response, 'the attachment is marked failed')
        self.assertNotContains(response, 'I built the role-based Django approval and audit workflows')

    def test_project_screenshot_renders_lightbox_gallery_trigger(self):
        project = Project.objects.create(
            title='Gallery project',
            slug='gallery-project',
            short_description='Gallery case study',
            technologies='Django, PostgreSQL',
        )
        ProjectScreenshot.objects.create(
            project=project,
            image_url='https://example.com/gallery.png',
            alt_text='Gallery dashboard',
            caption='Dashboard preview',
        )

        response = self.client.get('/projects/gallery-project/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'case-study-screenshot-grid')
        self.assertContains(response, 'projectLightbox')
        self.assertContains(response, 'https://example.com/gallery.png')
        self.assertNotContains(response, 'id="engineering-decision"')

    def test_managed_project_overrides_matching_fallback_project(self):
        Project.objects.create(
            title='Managed Furnivo',
            slug='furnivo-furniture-operations-quotation-saas',
            short_description='Managed case study content',
            technologies='Python, Flask',
            role='Editor',
            published=True,
        )

        response = self.client.get('/projects/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Managed Furnivo')
        self.assertNotContains(response, 'Furnivo - Furniture Operations &amp; Quotation SaaS')

    def test_managed_blog_post_is_available_without_removing_fallback_notes(self):
        BlogPost.objects.create(
            title='Managed note',
            slug='managed-note',
            category='Testing',
            excerpt='A managed note excerpt',
            tags='Django, Tests',
            body='A managed note paragraph.',
            published=True,
        )

        response = self.client.get('/blog/managed-note/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Managed note')
        self.assertContains(response, 'A managed note paragraph.')

    def test_sitemap_contains_case_study_urls(self):
        response = self.client.get('/sitemap.xml')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '/projects/furnivo-furniture-operations-quotation-saas/')
        self.assertRegex(response.content.decode(), r'<lastmod>\d{4}-\d{2}-\d{2}</lastmod>')

    def test_robots_excludes_private_and_operational_routes(self):
        response = self.client.get('/robots.txt')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Disallow: /admin/')
        self.assertContains(response, 'Disallow: /dashboard/')
        self.assertContains(response, 'Disallow: /healthz/')
        self.assertContains(response, 'Disallow: /readyz/')

    def test_project_page_has_project_seo_and_structured_data(self):
        response = self.client.get('/projects/furnivo-furniture-operations-quotation-saas/')
        html = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="description"')
        self.assertContains(response, '/static/images/projects/furnivo-catalog.png')
        self.assertContains(response, 'width="1440" height="1000"')
        self.assertContains(response, 'favicon.svg')
        self.assertIn('"@type":"SoftwareApplication"', html)
        self.assertIn('Furnivo - Furniture Operations &amp; Quotation SaaS - Sartaj Ahamad', html)

    def test_blog_page_has_article_structured_data(self):
        response = self.client.get('/blog/designing-django-apis-that-age-well/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '"@type":"Article"')
        self.assertContains(response, '"@type":"BreadcrumbList"')
        self.assertContains(response, 'Designing Django APIs that age well - Sartaj Ahamad')

    def test_blog_index_has_search_and_category_filters(self):
        response = self.client.get('/blog/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-blog-search')
        self.assertContains(response, 'data-blog-filter="python / django"')
        self.assertContains(response, 'data-blog-results')

    def test_blog_feed_exposes_rss_items_and_article_metadata(self):
        feed = self.client.get('/blog/feed.xml')
        detail = self.client.get('/blog/designing-django-apis-that-age-well/')

        self.assertEqual(feed.status_code, 200)
        self.assertEqual(feed['Content-Type'], 'application/rss+xml; charset=utf-8')
        self.assertContains(feed, '<rss version="2.0">')
        self.assertContains(feed, 'Designing Django APIs that age well')
        self.assertContains(detail, 'articleSection')
        self.assertContains(detail, 'Designing Django APIs that age well field note by Sartaj Ahamad')

    def test_blog_detail_has_reader_tools_and_related_notes(self):
        response = self.client.get('/blog/designing-django-apis-that-age-well/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-blog-reading-progress')
        self.assertContains(response, 'RUNBOOK / Python / Django')
        self.assertContains(response, 'RELATED NOTES')
        self.assertContains(response, 'Where PostgreSQL performance actually starts')

    @override_settings(DEBUG=False)
    def test_custom_not_found_page_is_rendered(self):
        response = self.client.get('/does-not-exist/')

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'SIGNAL LOST', status_code=404)

    def test_custom_server_error_template_is_available(self):
        template = get_template('500.html')

        self.assertIn('SERVICE INTERRUPTED', template.template.source)

    def test_privacy_page_explains_contact_and_optional_analytics(self):
        response = self.client.get('/privacy/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Contact messages')
        self.assertContains(response, 'PLAUSIBLE_DOMAIN')
        self.assertContains(response, 'Provider configured by deployment')

    def test_health_endpoint_returns_no_store_ok_response(self):
        response = self.client.get('/healthz/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ok')
        self.assertEqual(response['Cache-Control'], 'no-store')

    def test_readiness_endpoint_checks_database_and_cache(self):
        response = self.client.get('/readyz/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ready')
        self.assertEqual(response.json()['checks'], {'database': 'ok', 'cache': 'ok'})
        self.assertEqual(response['Cache-Control'], 'no-store')

    def test_public_responses_include_browser_security_policies(self):
        response = self.client.get('/')

        self.assertEqual(response['Referrer-Policy'], 'strict-origin-when-cross-origin')
        self.assertEqual(response['Permissions-Policy'], 'camera=(), geolocation=(), microphone=(), payment=()')
        self.assertEqual(response['Cross-Origin-Opener-Policy'], 'same-origin-allow-popups')

    def test_responses_include_safe_request_correlation_ids(self):
        response = self.client.get('/', HTTP_X_REQUEST_ID='trace-123')

        self.assertEqual(response['X-Request-ID'], 'trace-123')

    def test_dashboard_requires_staff_access(self):
        response = self.client.get('/dashboard/')

        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)

    def test_staff_dashboard_shows_activity_and_recent_contacts(self):
        user_model = get_user_model()
        staff = user_model.objects.create_user('operator', password='safe-password', is_staff=True)
        PortfolioEvent.objects.create(
            event_type='page_view',
            path='/projects/furnivo-furniture-operations-quotation-saas/',
            project_slug='furnivo-furniture-operations-quotation-saas',
        )
        ContactSubmission.objects.create(
            name='Test visitor',
            email='visitor@example.com',
            subject='A test message',
            message='A dashboard test submission.',
            status='sent',
        )

        self.client.force_login(staff)
        response = self.client.get('/dashboard/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'PRIVATE OPERATIONS')
        self.assertContains(response, 'Furnivo')
        self.assertContains(response, 'visitor@example.com')
        self.assertContains(response, 'Sent')

    def test_staff_can_export_selected_contact_submissions(self):
        staff = get_user_model().objects.create_superuser('exporter', email='exporter@example.com', password='safe-password')
        submission = ContactSubmission.objects.create(
            name='Export visitor',
            email='export@example.com',
            subject='Export request',
            message='Please include this row.',
            status='sent',
        )
        self.client.force_login(staff)

        response = self.client.post('/admin/portfolio/contactsubmission/', {
            'action': 'export_contact_submissions',
            '_selected_action': str(submission.pk),
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn('portfolio-contact-submissions.csv', response['Content-Disposition'])
        self.assertContains(response, 'export@example.com')

    @override_settings(WEB3FORMS_ACCESS_KEY='test-web3forms-key', EMAIL_HOST_USER='', EMAIL_HOST_PASSWORD='')
    @patch('portfolio.views._send_web3forms')
    def test_contact_uses_web3forms_and_marks_submission_sent(self, send_web3forms):
        cache.clear()
        payload = {
            'name': 'Web3Forms visitor',
            'email': 'web3forms@example.com',
            'subject': 'Provider test',
            'message': 'A successful provider test.',
            'inquiry_type': 'general',
            'form_started': str(time.time() - 5),
        }

        response = self.client.post('/contact/', payload, HTTP_X_REQUESTED_WITH='XMLHttpRequest')

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        send_web3forms.assert_called_once()
        self.assertEqual(ContactSubmission.objects.get(email=payload['email']).status, 'sent')

    @override_settings(WEB3FORMS_ACCESS_KEY='test-web3forms-key', EMAIL_HOST_USER='', EMAIL_HOST_PASSWORD='')
    @patch('portfolio.views._send_web3forms', side_effect=RuntimeError('provider unavailable'))
    def test_contact_marks_failed_when_web3forms_rejects(self, send_web3forms):
        cache.clear()
        payload = {
            'name': 'Failed provider visitor',
            'email': 'failed-provider@example.com',
            'subject': 'Provider failure test',
            'message': 'A failed provider test.',
            'inquiry_type': 'general',
            'form_started': str(time.time() - 5),
        }

        response = self.client.post('/contact/', payload, HTTP_X_REQUESTED_WITH='XMLHttpRequest')

        self.assertEqual(response.status_code, 503)
        self.assertFalse(response.json()['success'])
        send_web3forms.assert_called_once()
        self.assertEqual(ContactSubmission.objects.get(email=payload['email']).status, 'failed')

    @override_settings(WEB3FORMS_ACCESS_KEY='', EMAIL_HOST_USER='smtp-user', EMAIL_HOST_PASSWORD='smtp-password')
    @patch('portfolio.views.send_mail')
    def test_contact_falls_back_to_smtp_when_web3forms_is_unconfigured(self, send_mail):
        cache.clear()
        payload = {
            'name': 'SMTP visitor',
            'email': 'smtp@example.com',
            'subject': 'SMTP fallback test',
            'message': 'An SMTP fallback test.',
            'inquiry_type': 'general',
            'form_started': str(time.time() - 5),
        }

        response = self.client.post('/contact/', payload, HTTP_X_REQUESTED_WITH='XMLHttpRequest')

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        send_mail.assert_called_once()
        self.assertEqual(ContactSubmission.objects.get(email=payload['email']).status, 'sent')

    def test_prune_portfolio_records_is_dry_run_until_confirmed(self):
        old_time = timezone.now() - timedelta(days=400)
        event = PortfolioEvent.objects.create(event_type='page_view', path='/old-page/')
        submission = ContactSubmission.objects.create(
            name='Old visitor',
            email='old@example.com',
            subject='Old request',
            message='An old request.',
        )
        PortfolioEvent.objects.filter(pk=event.pk).update(created_at=old_time)
        ContactSubmission.objects.filter(pk=submission.pk).update(created_at=old_time)

        dry_run_output = StringIO()
        call_command('prune_portfolio_records', '--events-days', '90', '--contacts-days', '365', stdout=dry_run_output)

        self.assertIn('Dry run: 1 events and 1 contact submissions would be deleted.', dry_run_output.getvalue())
        self.assertTrue(PortfolioEvent.objects.filter(pk=event.pk).exists())
        self.assertTrue(ContactSubmission.objects.filter(pk=submission.pk).exists())

        call_command('prune_portfolio_records', '--events-days', '90', '--contacts-days', '365', '--commit', stdout=StringIO())

        self.assertFalse(PortfolioEvent.objects.filter(pk=event.pk).exists())
        self.assertFalse(ContactSubmission.objects.filter(pk=submission.pk).exists())
