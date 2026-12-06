"""Order numbers derived from the order's own primary key, so two requests at the same moment cannot collide."""
import uuid

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.clinical.models import DiagnosticOrder


def create_numbered_order(**fields):
    """Return (order, n). The order number is ORD-<year>-<n>, barcodes and the invoice number reuse n."""
    order = DiagnosticOrder.objects.create(order_number=f'TMP-{uuid.uuid4().hex}', **fields)
    n = 10000 + order.id
    year = timezone.now().year
    for _ in range(20):
        try:
            with transaction.atomic():
                order.order_number = f'ORD-{year}-{n}'
                order.save(update_fields=['order_number'])
            return order, n
        except IntegrityError:  # a number from the old count based scheme is already taken
            n += 1
    raise RuntimeError('Could not allocate an order number.')
