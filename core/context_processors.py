from .models import ExchangeRequest


def request_notifications(request):
    if not request.user.is_authenticated or request.user.is_staff:
        return {}

    # new requests waiting for your answer
    new_received = ExchangeRequest.objects.filter(
        receiver=request.user, status='PENDING'
    ).count()

    # requests you sent that got accepted (not completed yet)
    accepted_sent = ExchangeRequest.objects.filter(
        sender=request.user, status='ACCEPTED'
    ).count()

    return {'nav_request_count': new_received + accepted_sent}