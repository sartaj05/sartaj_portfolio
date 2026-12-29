from django.core.management.base import BaseCommand

from portfolio.models import BlogPost, Experience, Project, ProjectArchitectureNode, ProjectScreenshot, Skill
from portfolio.views import (
    get_default_blog_posts,
    get_default_experiences,
    get_default_projects,
    get_default_skills,
)


class Command(BaseCommand):
    help = 'Seed the code-backed portfolio content into Django admin-managed tables.'

    def handle(self, *args, **options):
        project_count = 0
        for source in get_default_projects():
            project, _ = Project.objects.update_or_create(
                slug=source.slug,
                defaults={
                    'title': source.title,
                    'short_description': source.description,
                    'technologies': source.technologies,
                    'github_link': source.github_link,
                    'live_link': source.live_link,
                    'role': source.role,
                    'built': source.built,
                    'result': source.result,
                    'problem': source.problem,
                    'architecture': source.architecture,
                    'features': '\n'.join(source.features_list),
                    'challenges': source.challenges,
                    'outcomes': source.outcomes,
                    'is_featured': source.is_featured,
                    'published': True,
                    'created_date': source.created_date,
                },
            )
            project.diagram_nodes.all().delete()
            ProjectArchitectureNode.objects.bulk_create([
                ProjectArchitectureNode(
                    project=project,
                    label=node.label,
                    detail=node.detail,
                    node_type=node.node_type,
                    sort_order=index,
                )
                for index, node in enumerate(source.architecture_nodes)
            ])
            for index, screenshot in enumerate(getattr(source, 'screenshots', [])):
                ProjectScreenshot.objects.update_or_create(
                    project=project,
                    sort_order=index,
                    defaults={
                        'image_url': screenshot.image_url,
                        'alt_text': screenshot.alt_text,
                        'caption': screenshot.caption,
                        'is_active': True,
                    },
                )
            project_count += 1

        blog_count = 0
        for source in get_default_blog_posts():
            BlogPost.objects.update_or_create(
                slug=source.slug,
                defaults={
                    'category': source.category,
                    'title': source.title,
                    'excerpt': source.excerpt,
                    'read_time': source.read_time,
                    'tags': ', '.join(source.tags),
                    'body': '\n'.join(source.body),
                    'published': True,
                },
            )
            blog_count += 1

        experience_count = 0
        for index, source in enumerate(get_default_experiences()):
            Experience.objects.update_or_create(
                company=source.company,
                position=source.position,
                defaults={
                    'duration': source.duration,
                    'location': source.location,
                    'description': source.description,
                    'technologies': source.technologies,
                    'sort_order': index,
                    'published': True,
                },
            )
            experience_count += 1

        skill_count = 0
        for category, skills in get_default_skills().items():
            for index, source in enumerate(skills):
                Skill.objects.update_or_create(
                    category=category,
                    name=source.name,
                    defaults={'sort_order': index, 'published': True},
                )
                skill_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Seeded {project_count} projects, {blog_count} blog posts, '
            f'{experience_count} experience entries, and {skill_count} skills.'
        ))
