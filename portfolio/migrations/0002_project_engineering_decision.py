from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="project",
            name="decision_title",
            field=models.CharField(blank=True, max_length=180),
        ),
        migrations.AddField(
            model_name="project",
            name="decision_summary",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="project",
            name="decision_tradeoff",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="project",
            name="decision_contribution",
            field=models.TextField(blank=True),
        ),
    ]
