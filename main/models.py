import uuid
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


# ═══════════════════════════════════════════════
#  PROFILE  (Feature 1: role, gamification, wallet, referral, 2FA)
# ═══════════════════════════════════════════════
class Profile(models.Model):
    ROLE_CHOICES = [
        ('admin',       'Admin'),
        ('freelancer',  'Freelancer'),
        ('client',      'Client'),
    ]
    BADGE_CHOICES = [
        ('',              '—'),
        ('new',           'Yangi'),
        ('rising_star',   'Rising Star'),
        ('top_rated',     'Top Rated'),
        ('pro_seller',    'Pro Seller'),
        ('verified',      'Verified Expert'),
    ]

    user        = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role        = models.CharField(max_length=20, choices=ROLE_CHOICES, default='client')
    avatar      = models.ImageField(upload_to='avatars/', null=True, blank=True)
    phone       = models.CharField(max_length=20, blank=True)
    bio         = models.TextField(blank=True)
    skills      = models.CharField(max_length=500, blank=True)
    location    = models.CharField(max_length=100, blank=True)
    is_verified = models.BooleanField(default=False)
    is_active   = models.BooleanField(default=True)

    # Feature 10 – Gamification
    xp_points   = models.PositiveIntegerField(default=0)
    level       = models.PositiveIntegerField(default=1)
    badge       = models.CharField(max_length=30, choices=BADGE_CHOICES, blank=True, default='')

    # Feature 4 – Virtual Wallet / Escrow
    wallet_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Feature 19 – Referral System
    referral_code  = models.CharField(max_length=12, unique=True, blank=True)
    referred_by    = models.ForeignKey(
        'self', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='referrals'
    )
    referral_count = models.PositiveIntegerField(default=0)

    # Stats (denormalized for speed)
    total_orders      = models.PositiveIntegerField(default=0)
    completed_orders  = models.PositiveIntegerField(default=0)
    total_earnings    = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    response_rate     = models.PositiveSmallIntegerField(default=100)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Profil'
        verbose_name_plural = 'Profillar'

    def __str__(self):
        return f'{self.user.username} ({self.role})'

    def save(self, *args, **kwargs):
        if not self.referral_code:
            self.referral_code = uuid.uuid4().hex[:8].upper()
        # Auto-level by XP
        if   self.xp_points >= 5000: self.level = 5
        elif self.xp_points >= 2000: self.level = 4
        elif self.xp_points >= 800:  self.level = 3
        elif self.xp_points >= 200:  self.level = 2
        else:                         self.level = 1
        super().save(*args, **kwargs)

    def get_initials(self):
        name = self.user.get_full_name() or self.user.username
        parts = name.split()
        return (parts[0][0] + parts[1][0]).upper() if len(parts) >= 2 else name[:2].upper()

    def get_avatar_url(self):
        return self.avatar.url if self.avatar else None

    def badge_label(self):
        return dict(self.BADGE_CHOICES).get(self.badge, '')

    def xp_to_next_level(self):
        thresholds = [200, 800, 2000, 5000, 99999]
        return thresholds[self.level - 1]

    def get_skills_list(self):
        """Skills satrini vergul bo'yicha bo'lib, ro'yxat ko'rinishida qaytaradi"""
        if self.skills:
            return [s.strip() for s in self.skills.split(',') if s.strip()]
        return []


# ═══════════════════════════════════════════════
#  CATEGORY
# ═══════════════════════════════════════════════
class Category(models.Model):
    name        = models.CharField(max_length=100)
    icon        = models.CharField(max_length=10, default='💼')
    description = models.CharField(max_length=255, blank=True)
    slug        = models.SlugField(unique=True, blank=True)
    order       = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name_plural = 'Kategoriyalar'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def service_count(self):
        return self.services.filter(is_active=True).count()


# ═══════════════════════════════════════════════
#  SERVICE  (Feature 20: image upload, Feature 3: packages)
# ═══════════════════════════════════════════════
class Service(models.Model):
    title       = models.CharField(max_length=255)
    slug        = models.SlugField(blank=True)
    category    = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='services')
    freelancer  = models.ForeignKey(User, on_delete=models.CASCADE, related_name='services')
    description = models.TextField()
    cover_image = models.ImageField(upload_to='services/covers/', null=True, blank=True)
    tags        = models.CharField(max_length=300, blank=True, help_text='Vergul bilan ajrating')
    is_active   = models.BooleanField(default=True)
    views_count = models.PositiveIntegerField(default=0)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Xizmat'
        verbose_name_plural = 'Xizmatlar'

    def __str__(self):
        return self.title

    def rating_avg(self):
        revs = self.reviews.all()
        return round(sum(r.rating for r in revs) / revs.count(), 1) if revs.exists() else 0

    def review_count(self):
        return self.reviews.count()

    def starting_price(self):
        pkg = self.packages.order_by('price').first()
        return pkg.price if pkg else 0

    def get_tags_list(self):
        return [t.strip() for t in self.tags.split(',') if t.strip()]


# Feature 3 – Service Packages (Basic / Standard / Premium)
class ServicePackage(models.Model):
    TIER_CHOICES = [
        ('basic',    'Basic'),
        ('standard', 'Standard'),
        ('premium',  'Premium'),
    ]
    service       = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='packages')
    tier          = models.CharField(max_length=20, choices=TIER_CHOICES)
    title         = models.CharField(max_length=100)
    description   = models.TextField(blank=True)
    price         = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    delivery_days = models.PositiveIntegerField(default=7)
    revisions     = models.PositiveSmallIntegerField(default=1)

    class Meta:
        unique_together = ('service', 'tier')
        ordering = ['price']

    def __str__(self):
        return f'{self.service.title} – {self.tier}'


# Feature 5 – Portfolio Gallery
class PortfolioItem(models.Model):
    service     = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='portfolio', null=True, blank=True)
    freelancer  = models.ForeignKey(User, on_delete=models.CASCADE, related_name='portfolio')
    title       = models.CharField(max_length=200)
    image       = models.ImageField(upload_to='portfolio/')
    description = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.freelancer.username} – {self.title}'


# ═══════════════════════════════════════════════
#  ORDER  (Feature 6: dispute)
# ═══════════════════════════════════════════════
class Order(models.Model):
    STATUS_CHOICES = [
        ('pending',    'Kutilmoqda'),
        ('active',     'Faol'),
        ('revision',   'Tahrirlash'),
        ('completed',  'Tugallangan'),
        ('cancelled',  'Bekor'),
        ('disputed',   'Nizoli'),
    ]
    order_number  = models.CharField(max_length=20, unique=True, editable=False)
    package       = models.ForeignKey(ServicePackage, on_delete=models.SET_NULL, null=True, blank=True)
    service       = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='orders')
    client        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bought_orders')
    freelancer    = models.ForeignKey(User, on_delete=models.CASCADE, related_name='performed_orders')
    amount        = models.DecimalField(max_digits=10, decimal_places=2)
    status        = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    requirements  = models.TextField(blank=True)
    delivery_date = models.DateTimeField(null=True, blank=True)
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Buyurtma'
        verbose_name_plural = 'Buyurtmalar'

    def __str__(self):
        return f'{self.order_number} — {self.service.title}'

    def save(self, *args, **kwargs):
        if not self.order_number:
            last = Order.objects.order_by('id').last()
            new_id = (last.id + 1) if last else 1
            self.order_number = f'ORD-{new_id:04d}'
        super().save(*args, **kwargs)

    def status_color(self):
        return {
            'pending': 'yellow', 'active': 'blue',
            'revision': 'purple', 'completed': 'green',
            'cancelled': 'red', 'disputed': 'orange',
        }.get(self.status, 'gray')


# Feature 6 – Dispute System
class Dispute(models.Model):
    STATUS_CHOICES = [('open','Ochiq'), ('in_review','Ko\'rib chiqilmoqda'), ('resolved','Hal etildi'), ('closed','Yopildi')]
    order      = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='dispute')
    opened_by  = models.ForeignKey(User, on_delete=models.CASCADE)
    reason     = models.TextField()
    status     = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    admin_note = models.TextField(blank=True)
    resolved_at= models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Nizo: {self.order.order_number}'


# Feature 11 – Custom Offer
class CustomOffer(models.Model):
    STATUS_CHOICES = [('pending','Kutilmoqda'), ('accepted','Qabul'), ('declined','Rad etildi'), ('expired','Muddati o\'tdi')]
    freelancer    = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_offers')
    client        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_offers')
    service       = models.ForeignKey(Service, on_delete=models.CASCADE, null=True, blank=True)
    title         = models.CharField(max_length=255)
    description   = models.TextField()
    price         = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_days = models.PositiveIntegerField()
    status        = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    expires_at    = models.DateTimeField()
    created_at    = models.DateTimeField(auto_now_add=True)

    def is_expired(self):
        return timezone.now() > self.expires_at


# ═══════════════════════════════════════════════
#  REVIEW & RATING  (Feature 2)
# ═══════════════════════════════════════════════
class Review(models.Model):
    service    = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='reviews')
    order      = models.OneToOneField(Order, on_delete=models.CASCADE, null=True, blank=True)
    reviewer   = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_reviews')
    rating     = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment    = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.reviewer.username} → {self.service.title} ({self.rating}★)'

    def stars_range(self):
        return range(self.rating)

    def empty_stars_range(self):
        return range(5 - self.rating)


# ═══════════════════════════════════════════════
#  MESSAGE / CHAT  (Feature – Chat)
# ═══════════════════════════════════════════════
class Message(models.Model):
    sender    = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver  = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    order     = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True, related_name='messages')
    content   = models.TextField()
    is_read   = models.BooleanField(default=False)
    created_at= models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.sender} → {self.receiver}: {self.content[:40]}'


# Feature 1 – Notifications
class Notification(models.Model):
    TYPE_CHOICES = [
        ('order',     '📦 Buyurtma'),
        ('message',   '💬 Xabar'),
        ('review',    '⭐ Baho'),
        ('payment',   '💰 To\'lov'),
        ('system',    '🔔 Tizim'),
        ('badge',     '🏆 Badge'),
        ('offer',     '📋 Taklif'),
    ]
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notif_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    title      = models.CharField(max_length=200)
    body       = models.TextField(blank=True)
    link       = models.CharField(max_length=200, blank=True)
    is_read    = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username}: {self.title}'


# Feature 4 – Wallet Transactions
class WalletTransaction(models.Model):
    TYPE_CHOICES = [
        ('deposit',    'Kirim'),
        ('withdrawal', 'Chiqim'),
        ('escrow_in',  'Escrow kirim'),
        ('escrow_out', 'Escrow chiqim'),
        ('refund',     'Qaytarish'),
        ('referral',   'Referral bonus'),
    ]
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    order       = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True)
    tx_type     = models.CharField(max_length=20, choices=TYPE_CHOICES)
    amount      = models.DecimalField(max_digits=12, decimal_places=2)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=255, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} {self.tx_type} {self.amount}'


# Feature 7 – Favorites / Saved
class Favorite(models.Model):
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    service    = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'service')

    def __str__(self):
        return f'{self.user.username} ❤ {self.service.title}'


# Feature 10 – Badge / Achievement
class Achievement(models.Model):
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='achievements')
    code       = models.CharField(max_length=50)
    title      = models.CharField(max_length=100)
    icon       = models.CharField(max_length=10, default='🏆')
    xp_reward  = models.PositiveIntegerField(default=50)
    earned_at  = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user.username} → {self.title}'


# Feature 13 – Brief / Project Post (reverse marketplace)
class Brief(models.Model):
    STATUS_CHOICES = [('open','Ochiq'), ('in_progress','Jarayonda'), ('closed','Yopildi')]
    client      = models.ForeignKey(User, on_delete=models.CASCADE, related_name='briefs')
    category    = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    title       = models.CharField(max_length=255)
    description = models.TextField()
    budget_min  = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    budget_max  = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    deadline    = models.DateField(null=True, blank=True)
    status      = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    views_count = models.PositiveIntegerField(default=0)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


# Feature 19 – Referral tracking
class Referral(models.Model):
    referrer   = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referred_users')
    referred   = models.OneToOneField(User, on_delete=models.CASCADE, related_name='referral_info')
    bonus_paid = models.BooleanField(default=False)
    bonus_amount = models.DecimalField(max_digits=8, decimal_places=2, default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.referrer.username} → {self.referred.username}'
