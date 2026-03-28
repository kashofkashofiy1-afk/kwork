from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, Sum, Count, Avg
from django.utils import timezone
from functools import wraps
from decimal import Decimal
from datetime import timedelta
from django.http import JsonResponse
from .models import (
    Profile, Category, Service, ServicePackage,
    Order, Review, Message, Notification,
    WalletTransaction, Favorite, Brief, Referral, Achievement,
    PortfolioItem, Dispute, CustomOffer
)


# ─── Decorators ─────────────────────────────────────────────────────────────

def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            try:
                if request.user.profile.role not in roles:
                    messages.error(request, "Bu sahifaga kirishga ruxsat yo'q.")
                    return redirect('home')
            except Profile.DoesNotExist:
                return redirect('home')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def _redirect_by_role(user):
    try:
        role = user.profile.role
    except Profile.DoesNotExist:
        return redirect('home')
    if role == 'admin':
        return redirect('admin_dashboard')
    elif role == 'freelancer':
        return redirect('freelancer_dashboard')
    return redirect('client_dashboard')


# ─── AUTH ────────────────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user and user.is_active:
            login(request, user)
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return _redirect_by_role(user)
        else:
            messages.error(request, "Username yoki parol noto'g'ri!")

    return render(request, 'login.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username   = request.POST.get('username', '').strip()
        email      = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name  = request.POST.get('last_name', '').strip()
        password1  = request.POST.get('password1', '')
        password2  = request.POST.get('password2', '')
        role       = request.POST.get('role', 'client')
        ref_code   = request.POST.get('ref_code', '').strip().upper()

        if password1 != password2:
            messages.error(request, "Parollar mos kelmadi!")
        elif len(password1) < 6:
            messages.error(request, "Parol kamida 6 ta belgidan iborat bo'lishi kerak!")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "Bu username band, boshqa nom tanlang!")
        elif email and User.objects.filter(email=email).exists():
            messages.error(request, "Bu email allaqachon ro'yxatdan o'tgan!")
        else:
            user = User.objects.create_user(
                username=username, email=email, password=password1,
                first_name=first_name, last_name=last_name
            )
            profile = user.profile
            profile.role = role
            profile.save()

            if ref_code:
                try:
                    referrer_profile = Profile.objects.get(referral_code=ref_code)
                    Referral.objects.create(referrer=referrer_profile.user, referred=user)
                    referrer_profile.referral_count += 1
                    referrer_profile.xp_points += 100
                    referrer_profile.wallet_balance += 10
                    referrer_profile.save()
                    WalletTransaction.objects.create(
                        user=referrer_profile.user, tx_type='referral',
                        amount=10, balance_after=referrer_profile.wallet_balance,
                        description=f'{user.username} referal bonusi'
                    )
                    Notification.objects.create(
                        user=referrer_profile.user, notif_type='system',
                        title='Referal bonus!',
                        body=f"{user.username} sizning referal kodingiz orqali ro'yxatdan o'tdi. +$10 bonus!"
                    )
                except Profile.DoesNotExist:
                    pass

            Notification.objects.create(
                user=user, notif_type='system',
                title="FreelanceHub'ga xush kelibsiz! 🎉",
                body="Profilingizni to'ldiring va birinchi xizmat yoki buyurtmangizni yozing."
            )

            login(request, user)
            messages.success(request, f"Xush kelibsiz, {first_name or username}! 🎉")
            return _redirect_by_role(user)

    return render(request, 'register.html')


def logout_view(request):
    logout(request)
    messages.success(request, "Tizimdan muvaffaqiyatli chiqdingiz.")
    return redirect('home')


# ─── HOME ────────────────────────────────────────────────────────────────────

def home(request):
    categories = Category.objects.annotate(svc_count=Count('services')).order_by('order')
    featured   = Service.objects.filter(is_active=True).select_related(
        'freelancer', 'category', 'freelancer__profile'
    ).order_by('-views_count')[:8]

    top_freelancers = Profile.objects.filter(
        role='freelancer', is_active=True
    ).select_related('user').order_by('-xp_points')[:6]

    stats = {
        'freelancers': Profile.objects.filter(role='freelancer').count() or 500,
        'completed'  : Order.objects.filter(status='completed').count() or 1200,
        'satisfaction': 98,
        'countries'  : 50,
    }
    return render(request, 'index.html', {
        'categories'     : categories,
        'featured'       : featured,
        'top_freelancers': top_freelancers,
        'stats'          : stats,
    })


# ─── ADMIN PANEL ─────────────────────────────────────────────────────────────

@role_required('admin')
def admin_dashboard(request):
    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0)

    stats = {
        'total_users'      : User.objects.count(),
        'total_freelancers': Profile.objects.filter(role='freelancer').count(),
        'total_clients'    : Profile.objects.filter(role='client').count(),
        'total_services'   : Service.objects.count(),
        'active_services'  : Service.objects.filter(is_active=True).count(),
        'total_orders'     : Order.objects.count(),
        'pending_orders'   : Order.objects.filter(status='pending').count(),
        'active_orders'    : Order.objects.filter(status='active').count(),
        'completed_orders' : Order.objects.filter(status='completed').count(),
        'disputed_orders'  : Order.objects.filter(status='disputed').count(),
        'total_revenue'    : Order.objects.filter(status='completed').aggregate(t=Sum('amount'))['t'] or 0,
        'month_revenue'    : Order.objects.filter(
            status='completed', created_at__gte=month_start
        ).aggregate(t=Sum('amount'))['t'] or 0,
        'new_users_today'  : User.objects.filter(date_joined__date=now.date()).count(),
        'open_briefs'      : Brief.objects.filter(status='open').count(),
    }

    recent_orders = Order.objects.select_related(
        'client', 'freelancer', 'service', 'client__profile', 'freelancer__profile'
    ).order_by('-created_at')[:10]

    recent_users = User.objects.select_related('profile').order_by('-date_joined')[:8]

    top_freelancers = Profile.objects.filter(role='freelancer').select_related('user').order_by(
        '-total_earnings'
    )[:5]

    chart_labels = []
    chart_orders = []
    chart_revenue = []
    for i in range(6, -1, -1):
        day = (now - timedelta(days=i)).date()
        chart_labels.append(day.strftime('%d-%b'))
        day_orders = Order.objects.filter(created_at__date=day)
        chart_orders.append(day_orders.count())
        rev = day_orders.filter(status='completed').aggregate(t=Sum('amount'))['t'] or 0
        chart_revenue.append(float(rev))

    return render(request, 'admin_panel/dashboard.html', {
        'stats'          : stats,
        'recent_orders'  : recent_orders,
        'recent_users'   : recent_users,
        'top_freelancers': top_freelancers,
        'chart_labels'   : chart_labels,
        'chart_orders'   : chart_orders,
        'chart_revenue'  : chart_revenue,
    })


@role_required('admin')
def admin_users(request):
    q           = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '')
    status      = request.GET.get('status', '')

    qs = User.objects.select_related('profile').order_by('-date_joined')

    if q:
        qs = qs.filter(
            Q(username__icontains=q) | Q(email__icontains=q) |
            Q(first_name__icontains=q) | Q(last_name__icontains=q)
        )
    if role_filter:
        qs = qs.filter(profile__role=role_filter)
    if status == 'active':
        qs = qs.filter(is_active=True)
    elif status == 'inactive':
        qs = qs.filter(is_active=False)

    if request.method == 'POST':
        action = request.POST.get('action')
        uid    = request.POST.get('user_id')
        target = get_object_or_404(User, id=uid)

        if action == 'toggle_active':
            target.is_active = not target.is_active
            target.save()
            state = "faollashtirildi" if target.is_active else "bloklandi"
            messages.success(request, f"{target.username} {state}.")
        elif action == 'change_role':
            new_role = request.POST.get('new_role')
            if new_role in ['admin', 'freelancer', 'client']:
                target.profile.role = new_role
                target.profile.save()
                messages.success(request, f"{target.username} roli {new_role} ga o'zgartirildi.")
        elif action == 'delete':
            if target != request.user:
                uname = target.username
                target.delete()
                messages.success(request, f"{uname} o'chirildi.")
            else:
                messages.error(request, "O'zingizni o'chira olmaysiz!")
        elif action == 'verify':
            target.profile.is_verified = True
            target.profile.save()
            messages.success(request, f"{target.username} tasdiqlanmış belgilandi.")
        return redirect('admin_users')

    counts = {
        'all'       : User.objects.count(),
        'admin'     : Profile.objects.filter(role='admin').count(),
        'freelancer': Profile.objects.filter(role='freelancer').count(),
        'client'    : Profile.objects.filter(role='client').count(),
    }
    return render(request, 'admin_panel/users.html', {
        'users'      : qs,
        'query'      : q,
        'role_filter': role_filter,
        'status'     : status,
        'counts'     : counts,
    })


@role_required('admin')
def admin_services(request):
    q   = request.GET.get('q', '').strip()
    cat = request.GET.get('cat', '')

    qs = Service.objects.select_related(
        'freelancer', 'category', 'freelancer__profile'
    ).annotate(
        order_count=Count('orders'),
        avg_rating=Avg('reviews__rating')
    ).order_by('-created_at')

    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(freelancer__username__icontains=q))
    if cat:
        qs = qs.filter(category__id=cat)

    if request.method == 'POST':
        action = request.POST.get('action')
        sid    = request.POST.get('service_id')
        svc    = get_object_or_404(Service, id=sid)
        if action == 'toggle':
            svc.is_active = not svc.is_active
            svc.save()
            state = 'faollashtirildi' if svc.is_active else "o'chirildi"
            messages.success(request, f"Xizmat {state}.")
        elif action == 'delete':
            svc.delete()
            messages.success(request, "Xizmat o'chirildi.")
        return redirect('admin_services')

    categories = Category.objects.all()
    return render(request, 'admin_panel/services.html', {
        'services'  : qs,
        'categories': categories,
        'query'     : q,
        'cat_filter': cat,
    })


@role_required('admin')
def admin_orders(request):
    status_f = request.GET.get('status', '')
    q        = request.GET.get('q', '').strip()

    qs = Order.objects.select_related(
        'client', 'freelancer', 'service',
        'client__profile', 'freelancer__profile'
    ).order_by('-created_at')

    if status_f:
        qs = qs.filter(status=status_f)
    if q:
        qs = qs.filter(
            Q(order_number__icontains=q) |
            Q(client__username__icontains=q) |
            Q(freelancer__username__icontains=q) |
            Q(service__title__icontains=q)
        )

    if request.method == 'POST':
        oid        = request.POST.get('order_id')
        new_status = request.POST.get('new_status')
        order      = get_object_or_404(Order, id=oid)
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
            order.save()
            Notification.objects.create(
                user=order.client, notif_type='order',
                title=f"Buyurtma #{order.order_number} holati o'zgartirildi",
                body=f'Admin buyurtmangiz holatini "{order.get_status_display()}" ga o\'zgartirdi.'
            )
            messages.success(request, f"#{order.order_number} holati yangilandi.")
        return redirect('admin_orders')

    order_counts = {}
    for s, _ in Order.STATUS_CHOICES:
        order_counts[s] = Order.objects.filter(status=s).count()

    return render(request, 'admin_panel/orders.html', {
        'orders'        : qs,
        'status_filter' : status_f,
        'query'         : q,
        'order_counts'  : order_counts,
        'status_choices': Order.STATUS_CHOICES,
    })


# ═══════════════════════════════════════════════
#  PUBLIC SERVICES
# ═══════════════════════════════════════════════

def services_view(request):
    q        = request.GET.get('q', '').strip()
    cat_slug = request.GET.get('cat', '')
    sort     = request.GET.get('sort', 'popular')
    min_p    = request.GET.get('min', '')
    max_p    = request.GET.get('max', '')

    qs = Service.objects.filter(is_active=True).select_related(
        'freelancer', 'category', 'freelancer__profile'
    ).prefetch_related('packages', 'reviews')

    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(tags__icontains=q))
    if cat_slug:
        qs = qs.filter(Q(category__slug=cat_slug) | Q(category__name__iexact=cat_slug))
    if min_p:
        try:
            qs = qs.filter(packages__price__gte=float(min_p))
        except Exception:
            pass
    if max_p:
        try:
            qs = qs.filter(packages__price__lte=float(max_p))
        except Exception:
            pass

    if sort == 'newest':
        qs = qs.order_by('-created_at')
    elif sort == 'price_lo':
        qs = qs.order_by('packages__price')
    elif sort == 'price_hi':
        qs = qs.order_by('-packages__price')
    else:
        qs = qs.order_by('-views_count')

    qs         = qs.distinct()
    categories = Category.objects.all()
    return render(request, 'services/list.html', {
        'services'  : qs,
        'categories': categories,
        'query'     : q,
        'cat_slug'  : cat_slug,
        'sort'      : sort,
    })


def service_detail_view(request, pk):
    service = get_object_or_404(Service, pk=pk, is_active=True)
    service.views_count += 1
    service.save(update_fields=['views_count'])

    packages = service.packages.order_by('price')
    reviews  = service.reviews.select_related('reviewer', 'reviewer__profile').order_by('-created_at')
    related  = Service.objects.filter(
        category=service.category, is_active=True
    ).exclude(pk=pk).select_related('freelancer', 'freelancer__profile')[:4]

    is_favorited = False
    if request.user.is_authenticated:
        is_favorited = Favorite.objects.filter(user=request.user, service=service).exists()

    return render(request, 'services/detail.html', {
        'service'     : service,
        'packages'    : packages,
        'reviews'     : reviews,
        'related'     : related,
        'is_favorited': is_favorited,
    })


# ═══════════════════════════════════════════════
#  CLIENT PANEL
# ═══════════════════════════════════════════════

@role_required('client')
def client_dashboard(request):
    user             = request.user
    active_orders    = Order.objects.filter(
        client=user, status__in=['pending', 'active', 'revision']
    ).select_related('service', 'freelancer', 'freelancer__profile')[:5]
    completed_orders = Order.objects.filter(client=user, status='completed').count()
    total_spent      = Order.objects.filter(
        client=user, status='completed'
    ).aggregate(t=Sum('amount'))['t'] or 0
    open_briefs      = Brief.objects.filter(client=user, status='open').count()
    offers           = CustomOffer.objects.filter(
        client=user, status='pending'
    ).select_related('freelancer', 'freelancer__profile')[:3]
    recent_notifs    = Notification.objects.filter(user=user, is_read=False)[:5]
    saved_count      = Favorite.objects.filter(user=user).count()

    return render(request, 'client/dashboard.html', {
        'active_orders'   : active_orders,
        'completed_orders': completed_orders,
        'total_spent'     : total_spent,
        'open_briefs'     : open_briefs,
        'offers'          : offers,
        'recent_notifs'   : recent_notifs,
        'saved_count'     : saved_count,
    })


@role_required('client')
def client_orders(request):
    status_f = request.GET.get('status', '')
    qs = Order.objects.filter(client=request.user).select_related(
        'service', 'freelancer', 'freelancer__profile', 'package'
    ).order_by('-created_at')
    if status_f:
        qs = qs.filter(status=status_f)

    if request.method == 'POST':
        action   = request.POST.get('action')
        order_id = request.POST.get('order_id')
        order    = get_object_or_404(Order, id=order_id, client=request.user)

        if action == 'review':
            rating  = int(request.POST.get('rating', 5))
            comment = request.POST.get('comment', '').strip()
            if comment and not Review.objects.filter(order=order).exists():
                Review.objects.create(
                    service=order.service, order=order,
                    reviewer=request.user, rating=rating, comment=comment
                )
                try:
                    fp = order.freelancer.profile
                    fp.xp_points += 50
                    fp.save()
                except Exception:
                    pass
                messages.success(request, "Bahoyingiz qabul qilindi! ⭐")

        elif action == 'complete':
            if order.status == 'active':
                order.status = 'completed'
                order.save()
                try:
                    fp = order.freelancer.profile
                    fp.wallet_balance += order.amount * Decimal('0.9')
                    fp.total_earnings += order.amount
                    fp.completed_orders += 1
                    fp.xp_points += 100
                    fp.save()
                    WalletTransaction.objects.create(
                        user=order.freelancer, order=order, tx_type='escrow_out',
                        amount=order.amount * Decimal('0.9'),
                        balance_after=fp.wallet_balance,
                        description=f"#{order.order_number} buyurtma to'lovi"
                    )
                except Exception:
                    pass
                Notification.objects.create(
                    user=order.freelancer, notif_type='payment',
                    title=f"#{order.order_number} buyurtma to'lovi",
                    body=f"Client buyurtmani tasdiqladi. ${order.amount * Decimal('0.9'):.2f} hisobingizga o'tkazildi."
                )
                messages.success(request, "Buyurtma tugallandi! To'lov freelancerga o'tkazildi.")

        elif action == 'dispute':
            reason = request.POST.get('reason', '').strip()
            if reason and order.status in ['active', 'revision']:
                Dispute.objects.get_or_create(order=order, defaults={
                    'opened_by': request.user, 'reason': reason
                })
                order.status = 'disputed'
                order.save()
                messages.warning(request, "Nizo holati yaratildi. Admin ko'rib chiqadi.")

        return redirect('client_orders')

    counts = {}
    for s, _ in Order.STATUS_CHOICES:
        counts[s] = Order.objects.filter(client=request.user, status=s).count()

    return render(request, 'client/orders.html', {
        'orders'        : qs,
        'status_filter' : status_f,
        'counts'        : counts,
        'status_choices': Order.STATUS_CHOICES,
    })


@role_required('client')
def create_order(request, service_id):
    service      = get_object_or_404(Service, pk=service_id, is_active=True)
    packages     = service.packages.order_by('price')
    pkg_id       = request.GET.get('pkg') or (packages.first().id if packages.exists() else None)
    selected_pkg = packages.filter(id=pkg_id).first() if pkg_id else packages.first()

    if request.method == 'POST':
        pkg_id_post  = request.POST.get('package_id')
        requirements = request.POST.get('requirements', '').strip()
        pkg          = get_object_or_404(ServicePackage, id=pkg_id_post, service=service)

        try:
            cp = request.user.profile
            if cp.wallet_balance < pkg.price:
                messages.error(request, f"Hisobingizda yetarli mablag' yo'q. Kerakli summa: ${pkg.price}")
                return redirect('create_order', service_id=service.id)
            cp.wallet_balance -= pkg.price
            cp.total_orders   += 1
            cp.save()
            WalletTransaction.objects.create(
                user=request.user, tx_type='escrow_in',
                amount=pkg.price, balance_after=cp.wallet_balance,
                description=f'{service.title} — {pkg.get_tier_display()} paketi'
            )
        except Exception:
            pass

        order = Order.objects.create(
            service=service, client=request.user,
            freelancer=service.freelancer, package=pkg,
            amount=pkg.price, status='pending',
            requirements=requirements,
            delivery_date=timezone.now() + timedelta(days=pkg.delivery_days)
        )
        Notification.objects.create(
            user=service.freelancer, notif_type='order',
            title=f'Yangi buyurtma: {service.title}',
            body=f"{request.user.get_full_name() or request.user.username} dan yangi buyurtma keldi. #{order.order_number}",
            link='/client/orders/'
        )
        messages.success(request, f"Buyurtma #{order.order_number} muvaffaqiyatli joylashtirildi! 🎉")
        return redirect('client_orders')

    return render(request, 'client/create_order.html', {
        'service'     : service,
        'packages'    : packages,
        'selected_pkg': selected_pkg,
    })


@role_required('client')
def client_favorites(request):
    if request.method == 'POST':
        svc_id = request.POST.get('service_id')
        svc    = get_object_or_404(Service, id=svc_id)
        fav, created = Favorite.objects.get_or_create(user=request.user, service=svc)
        if not created:
            fav.delete()
            if request.POST.get('ajax'):
                return JsonResponse({'saved': False})
        else:
            if request.POST.get('ajax'):
                return JsonResponse({'saved': True})
        return redirect(request.POST.get('next', 'client_favorites'))

    favs = Favorite.objects.filter(user=request.user).select_related(
        'service', 'service__freelancer', 'service__freelancer__profile', 'service__category'
    ).order_by('-created_at')
    return render(request, 'client/favorites.html', {'favorites': favs})


@role_required('client')
def client_wallet(request):
    profile = request.user.profile
    txs     = WalletTransaction.objects.filter(user=request.user).order_by('-created_at')[:20]

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'deposit':
            try:
                amount = Decimal(request.POST.get('amount', '0'))
                if amount >= 5:
                    profile.wallet_balance += amount
                    profile.save()
                    WalletTransaction.objects.create(
                        user=request.user, tx_type='deposit',
                        amount=amount, balance_after=profile.wallet_balance,
                        description="Hisobni to'ldirish"
                    )
                    messages.success(request, f"${amount} hisobingizga qo'shildi! 💰")
                else:
                    messages.error(request, "Minimal miqdor $5")
            except Exception:
                messages.error(request, "Noto'g'ri summa")
        return redirect('client_wallet')

    return render(request, 'client/wallet.html', {
        'profile': profile,
        'txs'    : txs,
    })


@role_required('client')
def client_briefs(request):
    briefs = Brief.objects.filter(client=request.user).order_by('-created_at')
    if request.method == 'POST':
        action   = request.POST.get('action')
        brief_id = request.POST.get('brief_id')
        if action == 'close' and brief_id:
            b = get_object_or_404(Brief, id=brief_id, client=request.user)
            b.status = 'closed'
            b.save()
            messages.success(request, "Brief yopildi.")
        elif action == 'delete' and brief_id:
            get_object_or_404(Brief, id=brief_id, client=request.user).delete()
            messages.success(request, "Brief o'chirildi.")
        return redirect('client_briefs')
    return render(request, 'client/briefs.html', {'briefs': briefs})


@role_required('client')
def create_brief(request):
    categories = Category.objects.all()
    if request.method == 'POST':
        title    = request.POST.get('title', '').strip()
        desc     = request.POST.get('description', '').strip()
        cat_id   = request.POST.get('category', '')
        budget_mn = request.POST.get('budget_min', '')
        budget_mx = request.POST.get('budget_max', '')
        deadline = request.POST.get('deadline', '') or None

        if title and desc:
            cat = Category.objects.filter(id=cat_id).first() if cat_id else None
            Brief.objects.create(
                client=request.user, title=title, description=desc,
                category=cat,
                budget_min=Decimal(budget_mn) if budget_mn else None,
                budget_max=Decimal(budget_mx) if budget_mx else None,
                deadline=deadline,
            )
            messages.success(request, "Loyiha e'loni joylashtirildi! Freelancerlar ko'ra oladi. 🎯")
            return redirect('client_briefs')
        else:
            messages.error(request, "Sarlavha va tavsif to'ldirish shart.")

    return render(request, 'client/create_brief.html', {'categories': categories})


def toggle_favorite(request, service_id):
    if not request.user.is_authenticated:
        return redirect('login')
    svc  = get_object_or_404(Service, id=service_id)
    fav, created = Favorite.objects.get_or_create(user=request.user, service=svc)
    if not created:
        fav.delete()
        saved = False
    else:
        saved = True
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'saved': saved})
    return redirect(request.META.get('HTTP_REFERER', 'services'))


# ═══════════════════════════════════════════════
#  FREELANCER PANEL
# ═══════════════════════════════════════════════

@role_required('freelancer')
def freelancer_dashboard(request):
    user        = request.user
    now         = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    orders_qs = Order.objects.filter(freelancer=user)
    stats = {
        'active'   : orders_qs.filter(status='active').count(),
        'pending'  : orders_qs.filter(status='pending').count(),
        'completed': orders_qs.filter(status='completed').count(),
        'month_rev': orders_qs.filter(
            status='completed', updated_at__gte=month_start
        ).aggregate(t=Sum('amount'))['t'] or Decimal('0'),
        'services' : Service.objects.filter(freelancer=user, is_active=True).count(),
        'reviews'  : Review.objects.filter(service__freelancer=user).count(),
    }

    recent_orders = orders_qs.select_related(
        'client', 'client__profile', 'service', 'package'
    ).order_by('-created_at')[:5]

    unread_offers = CustomOffer.objects.filter(
        freelancer=user, status='pending'
    ).select_related('client', 'client__profile')[:3]

    chart_labels, chart_rev, chart_ord = [], [], []
    for i in range(6, -1, -1):
        day = (now - timedelta(days=i)).date()
        chart_labels.append(day.strftime('%d %b'))
        day_orders = orders_qs.filter(updated_at__date=day, status='completed')
        chart_rev.append(float(day_orders.aggregate(t=Sum('amount'))['t'] or 0))
        chart_ord.append(orders_qs.filter(created_at__date=day).count())

    top_services = Service.objects.filter(freelancer=user, is_active=True).annotate(
        ord_cnt=Count('orders')
    ).order_by('-ord_cnt')[:5]

    try:
        profile = user.profile
    except Profile.DoesNotExist:
        profile = Profile.objects.create(user=user, role='freelancer')

    xp_pct = int((profile.xp_points / profile.xp_to_next_level()) * 100) if profile.xp_to_next_level() else 100

    return render(request, 'freelancer/dashboard.html', {
        'stats'        : stats,
        'recent_orders': recent_orders,
        'unread_offers': unread_offers,
        'chart_labels' : chart_labels,
        'chart_rev'    : chart_rev,
        'chart_ord'    : chart_ord,
        'top_services' : top_services,
        'xp_pct'       : xp_pct,
    })


@role_required('freelancer')
def freelancer_services(request):
    services = Service.objects.filter(freelancer=request.user).annotate(
        ord_cnt=Count('orders'),
        avg_rat=Avg('reviews__rating')
    ).order_by('-created_at')

    if request.method == 'POST':
        action = request.POST.get('action')
        sid    = request.POST.get('service_id')
        svc    = get_object_or_404(Service, id=sid, freelancer=request.user)
        if action == 'toggle':
            svc.is_active = not svc.is_active
            svc.save()
        elif action == 'delete':
            svc.delete()
            messages.success(request, "Xizmat o'chirildi.")
        return redirect('freelancer_services')

    return render(request, 'freelancer/services.html', {'services': services})


@role_required('freelancer')
def service_create(request):
    categories = Category.objects.all()
    if request.method == 'POST':
        title  = request.POST.get('title', '').strip()
        desc   = request.POST.get('description', '').strip()
        cat_id = request.POST.get('category', '')
        tags   = request.POST.get('tags', '').strip()
        cover  = request.FILES.get('cover_image')

        if not title or not desc:
            messages.error(request, "Sarlavha va tavsif majburiy.")
        else:
            cat = Category.objects.filter(id=cat_id).first() if cat_id else None
            svc = Service.objects.create(
                title=title, description=desc, freelancer=request.user,
                category=cat, tags=tags,
                cover_image=cover if cover else None,
                is_active=True,
            )
            for tier in ('basic', 'standard', 'premium'):
                p_title = request.POST.get(f'{tier}_title', '').strip()
                p_price = request.POST.get(f'{tier}_price', '')
                p_days  = request.POST.get(f'{tier}_days', '7')
                p_rev   = request.POST.get(f'{tier}_revisions', '1')
                p_desc  = request.POST.get(f'{tier}_desc', '').strip()
                if p_price:
                    try:
                        ServicePackage.objects.create(
                            service=svc, tier=tier,
                            title=p_title or tier.capitalize(),
                            description=p_desc,
                            price=Decimal(p_price),
                            delivery_days=int(p_days),
                            revisions=int(p_rev) if p_rev != '999' else 999,
                        )
                    except Exception:
                        pass
            try:
                fp = request.user.profile
                fp.xp_points += 30
                fp.save()
            except Exception:
                pass

            messages.success(request, f"✅ '{svc.title}' xizmati yaratildi!")
            return redirect('freelancer_services')

    return render(request, 'freelancer/create_service.html', {'categories': categories})


@role_required('freelancer')
def service_edit(request, pk):
    svc        = get_object_or_404(Service, pk=pk, freelancer=request.user)
    categories = Category.objects.all()
    packages   = {p.tier: p for p in svc.packages.all()}

    if request.method == 'POST':
        svc.title       = request.POST.get('title', svc.title).strip()
        svc.description = request.POST.get('description', svc.description).strip()
        cat_id          = request.POST.get('category', '')
        svc.category    = Category.objects.filter(id=cat_id).first() if cat_id else svc.category
        svc.tags        = request.POST.get('tags', svc.tags).strip()
        if request.FILES.get('cover_image'):
            svc.cover_image = request.FILES['cover_image']
        svc.is_active = request.POST.get('is_active') == 'on'
        svc.save()

        for tier in ('basic', 'standard', 'premium'):
            p_price = request.POST.get(f'{tier}_price', '')
            if p_price:
                defaults = {
                    'title'        : request.POST.get(f'{tier}_title', tier.capitalize()),
                    'description'  : request.POST.get(f'{tier}_desc', ''),
                    'price'        : Decimal(p_price),
                    'delivery_days': int(request.POST.get(f'{tier}_days', '7')),
                    'revisions'    : int(request.POST.get(f'{tier}_revisions', '1')),
                }
                ServicePackage.objects.update_or_create(
                    service=svc, tier=tier, defaults=defaults
                )
        messages.success(request, "Xizmat yangilandi ✅")
        return redirect('freelancer_services')

    return render(request, 'freelancer/edit_service.html', {
        'svc': svc, 'categories': categories, 'packages': packages
    })


@role_required('freelancer')
def freelancer_orders(request):
    status_f = request.GET.get('status', '')
    qs = Order.objects.filter(freelancer=request.user).select_related(
        'client', 'client__profile', 'service', 'package'
    ).order_by('-created_at')
    if status_f:
        qs = qs.filter(status=status_f)

    if request.method == 'POST':
        action   = request.POST.get('action')
        order_id = request.POST.get('order_id')
        order    = get_object_or_404(Order, id=order_id, freelancer=request.user)

        if action == 'accept' and order.status == 'pending':
            order.status = 'active'
            order.save()
            Notification.objects.create(
                user=order.client, notif_type='order',
                title=f'#{order.order_number} buyurtma qabul qilindi!',
                body=f"{request.user.get_full_name() or request.user.username} buyurtmangizni qabul qildi va ishni boshladi."
            )
            messages.success(request, "Buyurtma qabul qilindi! Ish boshlandi. 🚀")

        elif action == 'deliver' and order.status == 'active':
            order.status = 'revision'
            order.save()
            Notification.objects.create(
                user=order.client, notif_type='order',
                title=f'#{order.order_number} topshirildi!',
                body="Freelancer ish natijasini topshirdi. Ko'rib chiqing va tasdiqlang."
            )
            messages.success(request, "Ish topshirildi! Client tasdiqlashini kuting.")

        elif action == 'decline' and order.status == 'pending':
            order.status = 'cancelled'
            order.save()
            try:
                cp = order.client.profile
                cp.wallet_balance += order.amount
                cp.save()
                WalletTransaction.objects.create(
                    user=order.client, order=order, tx_type='refund',
                    amount=order.amount, balance_after=cp.wallet_balance,
                    description=f'#{order.order_number} bekor qilindi — qaytarildi'
                )
            except Exception:
                pass
            messages.warning(request, "Buyurtma rad etildi. Client hisobiga qaytarildi.")

        return redirect('freelancer_orders')

    counts = {s: Order.objects.filter(freelancer=request.user, status=s).count()
              for s, _ in Order.STATUS_CHOICES}
    return render(request, 'freelancer/orders.html', {
        'orders'        : qs,
        'status_filter' : status_f,
        'counts'        : counts,
        'status_choices': Order.STATUS_CHOICES,
    })


@role_required('freelancer')
def freelancer_portfolio(request):
    items = PortfolioItem.objects.filter(freelancer=request.user).order_by('-created_at')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add':
            title  = request.POST.get('title', '').strip()
            image  = request.FILES.get('image')
            desc   = request.POST.get('description', '').strip()
            svc_id = request.POST.get('service', '')
            if title and image:
                svc = Service.objects.filter(id=svc_id, freelancer=request.user).first() if svc_id else None
                PortfolioItem.objects.create(
                    freelancer=request.user, title=title,
                    image=image, description=desc, service=svc
                )
                messages.success(request, "Portfolio elementi qo'shildi! 🎨")
            else:
                messages.error(request, "Sarlavha va rasm majburiy.")
        elif action == 'delete':
            pid = request.POST.get('item_id')
            get_object_or_404(PortfolioItem, id=pid, freelancer=request.user).delete()
            messages.success(request, "O'chirildi.")
        return redirect('freelancer_portfolio')

    my_services = Service.objects.filter(freelancer=request.user, is_active=True)
    return render(request, 'freelancer/portfolio.html', {
        'items': items, 'my_services': my_services
    })


@role_required('freelancer')
def freelancer_offers(request):
    offers = CustomOffer.objects.filter(
        freelancer=request.user
    ).select_related('client', 'client__profile').order_by('-created_at')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            client_id = request.POST.get('client_id', '')
            title     = request.POST.get('title', '').strip()
            desc      = request.POST.get('description', '').strip()
            price     = request.POST.get('price', '')
            days      = request.POST.get('delivery_days', '7')
            exp_days  = int(request.POST.get('expires_in', '3'))
            svc_id    = request.POST.get('service', '')

            if client_id and title and price:
                client = get_object_or_404(User, id=client_id)
                svc    = Service.objects.filter(id=svc_id, freelancer=request.user).first() if svc_id else None
                CustomOffer.objects.create(
                    freelancer=request.user, client=client,
                    service=svc, title=title, description=desc,
                    price=Decimal(price),
                    delivery_days=int(days),
                    expires_at=timezone.now() + timedelta(days=exp_days),
                )
                Notification.objects.create(
                    user=client, notif_type='offer',
                    title=f'Yangi shaxsiy taklif: {title}',
                    body=f"{request.user.get_full_name() or request.user.username} sizga ${price} narxda shaxsiy taklif yubordi."
                )
                messages.success(request, "Taklif yuborildi! ✅")
            else:
                messages.error(request, "Barcha maydonlarni to'ldiring.")
        return redirect('freelancer_offers')

    clients     = User.objects.filter(profile__role='client').select_related('profile')
    my_services = Service.objects.filter(freelancer=request.user, is_active=True)
    return render(request, 'freelancer/offers.html', {
        'offers': offers, 'clients': clients, 'my_services': my_services
    })


@role_required('freelancer')
def freelancer_wallet(request):
    try:
        profile = request.user.profile
    except Profile.DoesNotExist:
        profile = Profile.objects.create(user=request.user, role='freelancer')

    txs = WalletTransaction.objects.filter(user=request.user).order_by('-created_at')[:30]

    if request.method == 'POST':
        amount_str = request.POST.get('amount', '')
        try:
            amount = Decimal(amount_str)
            if amount >= 10 and amount <= profile.wallet_balance:
                profile.wallet_balance -= amount
                profile.save()
                WalletTransaction.objects.create(
                    user=request.user, tx_type='withdrawal',
                    amount=amount, balance_after=profile.wallet_balance,
                    description="Pul chiqarish"
                )
                messages.success(request, f"${amount} muvaffaqiyatli chiqarildi! 💸")
            elif amount > profile.wallet_balance:
                messages.error(request, "Hisobda yetarli mablag' yo'q.")
            else:
                messages.error(request, "Minimal miqdor $10.")
        except Exception:
            messages.error(request, "Noto'g'ri summa.")
        return redirect('freelancer_wallet')

    return render(request, 'freelancer/wallet.html', {'profile': profile, 'txs': txs})


def freelancer_public_profile(request, username):
    freelancer_user = get_object_or_404(User, username=username)
    try:
        fp = freelancer_user.profile
        if fp.role != 'freelancer':
            from django.http import Http404
            raise Http404
    except Profile.DoesNotExist:
        from django.http import Http404
        raise Http404

    services  = Service.objects.filter(
        freelancer=freelancer_user, is_active=True
    ).prefetch_related('packages')
    reviews   = Review.objects.filter(
        service__freelancer=freelancer_user
    ).select_related('reviewer', 'reviewer__profile').order_by('-created_at')[:10]
    portfolio = PortfolioItem.objects.filter(
        freelancer=freelancer_user
    ).order_by('-created_at')[:12]

    return render(request, 'freelancer/public_profile.html', {
        'fp'       : fp,
        'fl'       : freelancer_user,
        'services' : services,
        'reviews'  : reviews,
        'portfolio': portfolio,
    })


# ═══════════════════════════════════════════════
#  CHAT
# ═══════════════════════════════════════════════

@login_required
def chat_view(request):
    user     = request.user
    sent     = Message.objects.filter(sender=user).values_list('receiver_id', flat=True)
    received = Message.objects.filter(receiver=user).values_list('sender_id', flat=True)
    contact_ids = set(list(sent) + list(received))
    contacts    = User.objects.filter(id__in=contact_ids).select_related('profile')

    selected_user = None
    chat_messages = []
    uid = request.GET.get('u')
    if uid:
        selected_user = get_object_or_404(User, id=uid)
        chat_messages = Message.objects.filter(
            Q(sender=user, receiver=selected_user) |
            Q(sender=selected_user, receiver=user)
        ).order_by('created_at')
        Message.objects.filter(
            sender=selected_user, receiver=user, is_read=False
        ).update(is_read=True)

    if request.method == 'POST' and selected_user:
        content  = request.POST.get('content', '').strip()
        if content:
            order_id = request.POST.get('order_id')
            order    = Order.objects.filter(id=order_id).first() if order_id else None
            Message.objects.create(
                sender=user, receiver=selected_user,
                content=content, order=order
            )
            return redirect(f'{request.path}?u={selected_user.id}')

    suggested = []
    try:
        role = user.profile.role
        if role == 'freelancer':
            suggested = User.objects.filter(
                bought_orders__freelancer=user,
                bought_orders__status__in=['active', 'pending']
            ).exclude(id__in=contact_ids).distinct().select_related('profile')[:5]
        elif role == 'client':
            suggested = User.objects.filter(
                performed_orders__client=user,
                performed_orders__status__in=['active', 'pending']
            ).exclude(id__in=contact_ids).distinct().select_related('profile')[:5]
    except Exception:
        pass

    return render(request, 'chat/chat.html', {
        'contacts'     : contacts,
        'selected_user': selected_user,
        'chat_messages': chat_messages,
        'suggested'    : suggested,
    })
