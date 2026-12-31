import csv

from django.contrib import admin
from django.http import HttpResponse

from .models import (
    BlogPost,
    Experience,
    Project,
    ProjectArchitectureNode,
    ProjectMetric,
    ProjectScreenshot,
    ContactSubmission,
    PortfolioEvent,
    Skill,
)


class ProjectScreenshotInline(admin.TabularInline):
    model = ProjectScreenshot
    extra = 0


class ProjectArchitectureNodeInline(admin.TabularInline):
    model = ProjectArchitectureNode
    extra = 0


class ProjectMetricInline(admin.TabularInline):
    model = ProjectMetric
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "is_featured", "published", "created_date", "updated_at")
    list_filter = ("is_featured", "published")
    search_fields = ("title", "short_description", "technologies")
    prepopulated_fields = {"slug": ("title",)}
    inlines = (ProjectScreenshotInline, ProjectArchitectureNodeInline, ProjectMetricInline)
    fieldsets = (
        ("Portfolio card", {"fields": ("title", "slug", "short_description", "technologies", "github_link", "live_link", "live_verified", "live_verified_at", "role", "is_featured", "published", "created_date")}),
        ("Case study", {"fields": ("problem", "architecture", "features", "challenges", "built", "result", "outcomes")}),
        ("Engineering decision", {
            "fields": ("decision_title", "decision_summary", "decision_tradeoff", "decision_contribution"),
            "description": "The summary enables this section. Blank fields on the Furnivo and DocFlow case studies use the portfolio defaults.",
        }),
    )


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "published", "created_at")
    list_filter = ("published", "category")
    search_fields = ("title", "excerpt", "tags", "body")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ("position", "company", "duration", "published", "sort_order")
    list_filter = ("published",)
    search_fields = ("position", "company", "technologies")


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "published", "sort_order")
    list_filter = ("category", "published")
    search_fields = ("name",)


@admin.action(description='Export selected contact submissions as CSV')
def export_contact_submissions(modeladmin, request, queryset):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="portfolio-contact-submissions.csv"'
    writer = csv.writer(response)
    writer.writerow(['created_at', 'name', 'email', 'subject', 'inquiry_type', 'project_type', 'budget_range', 'timeline', 'status', 'message'])
    for submission in queryset.order_by('-created_at'):
        writer.writerow([
            submission.created_at.isoformat(),
            submission.name,
            submission.email,
            submission.subject,
            submission.inquiry_type,
            submission.project_type,
            submission.budget_range,
            submission.timeline,
            submission.status,
            submission.message,
        ])
    return response


@admin.register(ContactSubmission)
class ContactSubmissionAdmin(admin.ModelAdmin):
    list_display = ('subject', 'email', 'inquiry_type', 'status', 'created_at')
    list_filter = ('status', 'inquiry_type', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('created_at',)
    actions = (export_contact_submissions,)


@admin.register(PortfolioEvent)
class PortfolioEventAdmin(admin.ModelAdmin):
    list_display = ('event_type', 'path', 'project_slug', 'blog_slug', 'created_at')
    list_filter = ('event_type', 'created_at')
    search_fields = ('path', 'project_slug', 'blog_slug')
    readonly_fields = ('event_type', 'path', 'project_slug', 'blog_slug', 'visitor_hash', 'created_at')
