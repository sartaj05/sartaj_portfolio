import datetime

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from portfolio.models import ContactSubmission, PortfolioEvent


class Command(BaseCommand):
    help = 'Preview or delete old portfolio analytics and contact records.'

    def add_arguments(self, parser):
        parser.add_argument('--commit', action='store_true', help='Actually delete records; default is a dry run.')
        parser.add_argument('--events-days', type=int, default=settings.PORTFOLIO_EVENT_RETENTION_DAYS)
        parser.add_argument('--contacts-days', type=int, default=settings.CONTACT_SUBMISSION_RETENTION_DAYS)

    def handle(self, *args, **options):
        now = timezone.now()
        event_cutoff = now - datetime.timedelta(days=options['events_days'])
        contact_cutoff = now - datetime.timedelta(days=options['contacts_days'])
        old_events = PortfolioEvent.objects.filter(created_at__lt=event_cutoff)
        old_contacts = ContactSubmission.objects.filter(created_at__lt=contact_cutoff)
        event_count = old_events.count()
        contact_count = old_contacts.count()

        if not options['commit']:
            self.stdout.write(self.style.WARNING(
                f'Dry run: {event_count} events and {contact_count} contact submissions would be deleted.'
            ))
            self.stdout.write('Pass --commit after reviewing the counts to apply the retention policy.')
            return

        deleted_events, _ = old_events.delete()
        deleted_contacts, _ = old_contacts.delete()
        self.stdout.write(self.style.SUCCESS(
            f'Deleted {deleted_events} events and {deleted_contacts} contact submissions.'
        ))
