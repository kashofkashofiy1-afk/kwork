"""
python manage.py seed_data

Demo foydalanuvchilar, kategoriyalar va xizmatlar yaratadi.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from main.models import Profile, Category, Service, ServicePackage, Order, Review, Notification


CATEGORIES = [
    ('💻', 'Web Development',   'Veb-saytlar va ilovalar'),
    ('🎨', 'UI/UX Design',      'Interfeys va tajriba dizayni'),
    ('📱', 'Mobile Dev',        'iOS va Android ilovalar'),
    ('✍️', 'Content Writing',   'Maqola va kontent yozish'),
    ('📈', 'Digital Marketing', 'SMM, SEO va reklama'),
    ('🎬', 'Video & Animation', 'Video tahrirlash va animatsiya'),
    ('🔊', 'Audio & Music',     'Ovoz va musiqa xizmatlari'),
    ('📊', 'Data & Analytics',  'Ma\'lumot tahlili'),
]

DEMO_USERS = [
    # (username, email, password, first, last, role)
    ('admin',       'admin@freelancehub.uz',      'admin123',      'Admin',    'User',     'admin'),
    ('john_dev',    'john@example.com',            'pass123',       'John',     'Smith',    'freelancer'),
    ('sara_design', 'sara@example.com',            'pass123',       'Sara',     'Kim',      'freelancer'),
    ('ali_client',  'ali@example.com',             'pass123',       'Ali',      'Karimov',  'client'),
    ('zara_client', 'zara@example.com',            'pass123',       'Zara',     'Yusupova', 'client'),
    ('mike_dev',    'mike@example.com',            'pass123',       'Mike',     'Johnson',  'freelancer'),
]


class Command(BaseCommand):
    help = 'Demo ma\'lumotlar yaratadi'

    def handle(self, *args, **kwargs):
        self.stdout.write('🌱 Demo ma\'lumotlar yaratilmoqda...')

        # Categories
        cats = {}
        for icon, name, desc in CATEGORIES:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={'icon': icon, 'description': desc, 'slug': name.lower().replace(' ', '-')}
            )
            cats[name] = cat
        self.stdout.write(f'  ✅ {len(cats)} ta kategoriya')

        # Users
        users = {}
        for username, email, password, first, last, role in DEMO_USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email, 'first_name': first,
                    'last_name': last, 'is_staff': role == 'admin',
                    'is_superuser': role == 'admin',
                }
            )
            if created:
                user.set_password(password)
                user.save()
                Profile.objects.filter(user=user).update(
                    role=role,
                    xp_points=500 if role == 'freelancer' else 0,
                    wallet_balance=100 if role == 'client' else 0,
                    badge='top_rated' if username == 'john_dev' else
                          'rising_star' if username == 'sara_design' else '',
                    bio=f'{first} {last} — FreelanceHub platformasidagi tajribali {role}.',
                    is_verified=role in ('admin', 'freelancer'),
                )
            users[username] = user
        self.stdout.write(f'  ✅ {len(users)} ta foydalanuvchi')

        # Services
        service_data = [
            ('john_dev',    'Web Development', 'Professional Django Web Sayt',
             'Django + React bilan to\'liq funksional veb-sayt yozaman. REST API, Auth, Admin panel.'),
            ('john_dev',    'Web Development', 'E-Commerce Platforma',
             'Django Oscar yoki DRF bilan to\'liq onlayn do\'kon tizimi.'),
            ('sara_design', 'UI/UX Design',    'Mobile App UI Design',
             'Figma\'da professional iOS/Android ilova dizayni. Prototype va animatsiyalar.'),
            ('sara_design', 'UI/UX Design',    'Landing Page Dizayn',
             'Konversiyaga mo\'ljallangan zamonaviy landing page dizayn.'),
            ('mike_dev',    'Mobile Dev',      'Flutter Cross-Platform App',
             'Flutter bilan iOS va Android uchun bitta kod bazasida mobil ilova.'),
            ('mike_dev',    'Data & Analytics','Python Data Analysis',
             'Pandas, NumPy va Matplotlib bilan ma\'lumotlar tahlili va vizualizatsiya.'),
        ]

        created_services = []
        for username, cat_name, title, desc in service_data:
            if username in users and cat_name in cats:
                svc, created = Service.objects.get_or_create(
                    title=title,
                    defaults={
                        'freelancer': users[username],
                        'category': cats[cat_name],
                        'description': desc,
                        'is_active': True,
                        'views_count': __import__('random').randint(50, 500),
                        'tags': cat_name.lower(),
                    }
                )
                if created:
                    # Packages
                    for tier, t_title, price, days in [
                        ('basic',    'Asosiy',    50,  7),
                        ('standard', 'Standart', 150, 14),
                        ('premium',  'Premium',  350,  7),
                    ]:
                        ServicePackage.objects.get_or_create(
                            service=svc, tier=tier,
                            defaults={'title': t_title, 'price': price, 'delivery_days': days, 'revisions': tier == 'basic' and 1 or (tier == 'standard' and 3 or 999)}
                        )
                created_services.append(svc)

        self.stdout.write(f'  ✅ {len(created_services)} ta xizmat')

        # Orders
        import random
        statuses = ['pending', 'active', 'completed', 'completed', 'completed']
        orders_created = 0
        for svc in created_services[:4]:
            for client_uname in ('ali_client', 'zara_client'):
                if client_uname in users:
                    pkg = svc.packages.first()
                    order, created = Order.objects.get_or_create(
                        service=svc, client=users[client_uname], freelancer=svc.freelancer,
                        defaults={
                            'package': pkg,
                            'amount': pkg.price if pkg else 100,
                            'status': random.choice(statuses),
                            'requirements': 'Iltimos, zamonaviy va toza dizayn qiling.',
                        }
                    )
                    if created:
                        orders_created += 1
                        if order.status == 'completed':
                            Review.objects.get_or_create(
                                service=svc, reviewer=users[client_uname],
                                defaults={
                                    'order': order,
                                    'rating': random.randint(4, 5),
                                    'comment': 'Juda yaxshi ish! Vaqtida topshirdi va sifat a\'lo darajada.',
                                }
                            )

        self.stdout.write(f'  ✅ {orders_created} ta buyurtma')

        # Notifications
        for uname, user in users.items():
            if not user.notifications.exists():
                Notification.objects.create(
                    user=user, notif_type='system',
                    title='FreelanceHub\'ga xush kelibsiz! 🎉',
                    body='Profilingizni to\'ldiring va boshlang.'
                )

        self.stdout.write(self.style.SUCCESS(
            '\n✅ Demo ma\'lumotlar muvaffaqiyatli yaratildi!\n'
            '\n📋 Login ma\'lumotlari:\n'
            '  Admin:      admin / admin123\n'
            '  Freelancer: john_dev / pass123\n'
            '  Client:     ali_client / pass123\n'
        ))
