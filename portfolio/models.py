from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Project(models.Model):
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=180, unique=True)
    short_description = models.TextField()
    technologies = models.CharField(max_length=1000)
    github_link = models.URLField(blank=True)
    live_link = models.URLField(blank=True)
    live_verified = models.BooleanField(default=False)
    live_verified_at = models.DateField(blank=True, null=True)
    role = models.CharField(max_length=180, blank=True)
    built = models.TextField(blank=True)
    result = models.TextField(blank=True)
    problem = models.TextField(blank=True)
    architecture = models.TextField(blank=True)
    features = models.TextField(blank=True, help_text="One feature per line")
    challenges = models.TextField(blank=True)
    outcomes = models.TextField(blank=True)
    decision_title = models.CharField(max_length=180, blank=True)
    decision_summary = models.TextField(blank=True)
    decision_tradeoff = models.TextField(blank=True)
    decision_contribution = models.TextField(blank=True)
    is_featured = models.BooleanField(default=True)
    published = models.BooleanField(default=True)
    created_date = models.DateField(default=timezone.localdate)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_date", "title"]

    def __str__(self):
        return self.title

    def clean(self):
        if self.live_verified and not self.live_link:
            raise ValidationError({'live_link': 'A verified live demo must have a URL.'})

    @property
    def description(self):
        return self.short_description

    @property
    def tech_list(self):
        return [item.strip() for item in self.technologies.split(",") if item.strip()]

    @property
    def features_list(self):
        return [item.strip() for item in self.features.splitlines() if item.strip()]

    @property
    def screenshots(self):
        try:
            return list(self.media_screenshots.filter(is_active=True).order_by("sort_order", "id"))
        except Exception:
            return []

    @property
    def architecture_nodes(self):
        try:
            return list(self.diagram_nodes.filter(is_active=True).order_by("sort_order", "id"))
        except Exception:
            return []

    @property
    def metrics_list(self):
        try:
            return list(self.metrics.filter(is_active=True).order_by("sort_order", "id"))
        except Exception:
            return []


class ProjectScreenshot(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="media_screenshots")
    image_url = models.URLField(help_text="Public image URL, for example a GitHub raw or CDN URL")
    alt_text = models.CharField(max_length=180)
    caption = models.CharField(max_length=240, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.project.title} - {self.alt_text}"


class ProjectMetric(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="metrics")
    value = models.CharField(max_length=40)
    label = models.CharField(max_length=160)
    detail = models.CharField(max_length=240, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.project.title} - {self.value} {self.label}"


class ProjectArchitectureNode(models.Model):
    NODE_TYPES = [
        ("client", "Client"),
        ("service", "Service"),
        ("data", "Data store"),
        ("worker", "Worker"),
        ("external", "External service"),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="diagram_nodes")
    label = models.CharField(max_length=120)
    detail = models.CharField(max_length=220, blank=True)
    node_type = models.CharField(max_length=20, choices=NODE_TYPES, default="service")
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.project.title} - {self.label}"


class BlogPost(models.Model):
    slug = models.SlugField(max_length=180, unique=True)
    category = models.CharField(max_length=100)
    title = models.CharField(max_length=180)
    excerpt = models.TextField()
    read_time = models.CharField(max_length=40, default="5 min read")
    tags = models.CharField(max_length=400, help_text="Comma-separated tags")
    body = models.TextField(help_text="One paragraph per line")
    published = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "title"]

    def __str__(self):
        return self.title

    @property
    def tag_list(self):
        return [item.strip() for item in self.tags.split(",") if item.strip()]

    @property
    def body_paragraphs(self):
        return [item.strip() for item in self.body.splitlines() if item.strip()]


class Experience(models.Model):
    company = models.CharField(max_length=180)
    position = models.CharField(max_length=180)
    duration = models.CharField(max_length=100)
    location = models.CharField(max_length=180, blank=True)
    description = models.TextField()
    technologies = models.CharField(max_length=600)
    sort_order = models.PositiveIntegerField(default=0)
    published = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "-id"]

    def __str__(self):
        return f"{self.position} - {self.company}"

    @property
    def tech_list(self):
        return [item.strip() for item in self.technologies.split(",") if item.strip()]


class Skill(models.Model):
    CATEGORIES = [
        ("programming", "Programming"),
        ("backend", "Backend development"),
        ("database", "Databases and caching"),
        ("security", "Security"),
        ("devops", "DevOps and tools"),
        ("architecture", "Architecture and async"),
        ("ai", "AI and LLM integration"),
        ("frontend", "Frontend"),
    ]

    category = models.CharField(max_length=40, choices=CATEGORIES)
    name = models.CharField(max_length=120)
    sort_order = models.PositiveIntegerField(default=0)
    published = models.BooleanField(default=True)

    class Meta:
        ordering = ["category", "sort_order", "name"]
        unique_together = [("category", "name")]

    def __str__(self):
        return f"{self.get_category_display()} - {self.name}"


class PortfolioEvent(models.Model):
    EVENT_TYPES = [
        ('page_view', 'Page view'),
        ('contact_submitted', 'Contact submitted'),
    ]

    event_type = models.CharField(max_length=32, choices=EVENT_TYPES)
    path = models.CharField(max_length=255)
    project_slug = models.CharField(max_length=180, blank=True)
    blog_slug = models.CharField(max_length=180, blank=True)
    visitor_hash = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event_type', 'created_at']),
            models.Index(fields=['project_slug', 'created_at']),
            models.Index(fields=['blog_slug', 'created_at']),
        ]

    def __str__(self):
        return f'{self.event_type} - {self.path}'


class ContactSubmission(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('failed', 'Failed'),
    ]

    name = models.CharField(max_length=180)
    email = models.EmailField()
    subject = models.CharField(max_length=220)
    message = models.TextField()
    inquiry_type = models.CharField(max_length=40, default='general')
    project_type = models.CharField(max_length=180, blank=True)
    budget_range = models.CharField(max_length=120, blank=True)
    timeline = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.subject} - {self.email}'
