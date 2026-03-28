from .models import Notification, Message


def global_context(request):
    ctx = {}
    if request.user.is_authenticated:
        ctx['unread_notif_count'] = Notification.objects.filter(
            user=request.user, is_read=False
        ).count()
        ctx['unread_msg_count'] = Message.objects.filter(
            receiver=request.user, is_read=False
        ).count()
        try:
            ctx['user_profile'] = request.user.profile
        except Exception:
            ctx['user_profile'] = None
    return ctx
