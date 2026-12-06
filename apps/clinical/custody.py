"""Chain of custody helper. Call it wherever a tube changes hands or place."""
from apps.clinical.models import SpecimenEvent


def record_event(specimen, event, user=None, location='', note=''):
    return SpecimenEvent.objects.create(specimen=specimen, event=event, actor=user if getattr(user, 'is_authenticated', False) else None,
                                        location=location[:60], note=note[:250])
