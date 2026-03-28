from django.urls import path
from . import views

urlpatterns = [
    # Public
    path('',                           views.home,                      name='home'),
    path('services/',                  views.services_view,             name='services'),
    path('services/<int:pk>/',         views.service_detail_view,       name='service_detail'),
    path('u/<str:username>/',          views.freelancer_public_profile, name='freelancer_profile'),

    # Auth
    path('login/',    views.login_view,    name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/',   views.logout_view,   name='logout'),

    # Admin
    path('panel/',           views.admin_dashboard, name='admin_dashboard'),
    path('panel/users/',     views.admin_users,     name='admin_users'),
    path('panel/services/',  views.admin_services,  name='admin_services'),
    path('panel/orders/',    views.admin_orders,    name='admin_orders'),

    # Client
    path('client/',                        views.client_dashboard, name='client_dashboard'),
    path('client/orders/',                 views.client_orders,    name='client_orders'),
    path('client/order/<int:service_id>/', views.create_order,     name='create_order'),
    path('client/favorites/',              views.client_favorites, name='client_favorites'),
    path('client/wallet/',                 views.client_wallet,    name='client_wallet'),
    path('client/briefs/',                 views.client_briefs,    name='client_briefs'),
    path('client/briefs/new/',             views.create_brief,     name='create_brief'),

    # Freelancer
    path('freelancer/',                        views.freelancer_dashboard, name='freelancer_dashboard'),
    path('freelancer/services/',               views.freelancer_services,  name='freelancer_services'),
    path('freelancer/services/new/',           views.service_create,       name='service_create'),
    path('freelancer/services/<int:pk>/edit/', views.service_edit,         name='service_edit'),
    path('freelancer/orders/',                 views.freelancer_orders,    name='freelancer_orders'),
    path('freelancer/portfolio/',              views.freelancer_portfolio, name='freelancer_portfolio'),
    path('freelancer/offers/',                 views.freelancer_offers,    name='freelancer_offers'),
    path('freelancer/wallet/',                 views.freelancer_wallet,    name='freelancer_wallet'),

    # Chat
    path('chat/', views.chat_view, name='chat'),

    # Utils
    path('favorite/<int:service_id>/', views.toggle_favorite, name='toggle_favorite'),
]
