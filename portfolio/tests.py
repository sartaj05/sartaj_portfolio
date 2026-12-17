from django.test import TestCase, override_settings

from .models import BlogPost, Project


class PortfolioPageTests(TestCase):
    def test_code_backed_fallback_renders_when_content_db_is_disabled(self):
        with override_settings(CONTENT_DB_ENABLED=False):
            response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Furnivo')
        self.assertContains(response, 'DocFlow AI')

    def test_project_case_study_page_renders_architecture(self):
        response = self.client.get('/projects/furnivo-furniture-operations-quotation-saas/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'THE ARCHITECTURE')
        self.assertContains(response, 'React + Expo')
        self.assertContains(response, 'Add real product screens here.')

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
