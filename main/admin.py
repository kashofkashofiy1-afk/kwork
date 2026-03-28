from django.contrib import admin
from .models import (
    Profile, Category, Service, ServicePackage,
    Order, Review, Message, Notification,
    WalletTransaction, Favorite, Brief, Dispute,
    CustomOffer, PortfolioItem, Achievement, Referral
)

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display  = ['user', 'role', 'badge', 'xp_points', 'level', 'wallet_balance', 'is_verified']
    list_filter   = ['role', 'badge', 'is_verified']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['referral_code']

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon', 'order']
    prepopulated_fields = {'slug': ('name',)}

class ServicePackageInline(admin.TabularInline):
    model = ServicePackage
    extra = 3

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display  = ['title', 'freelancer', 'category', 'is_active', 'views_count', 'created_at']
    list_filter   = ['is_active', 'category']
    search_fields = ['title', 'freelancer__username']
    inlines       = [ServicePackageInline]

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display  = ['order_number', 'service', 'client', 'freelancer', 'status', 'amount', 'created_at']
    list_filter   = ['status']
    search_fields = ['order_number', 'client__username', 'freelancer__username']

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['reviewer', 'service', 'rating', 'created_at']

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'notif_type', 'title', 'is_read', 'created_at']
    list_filter  = ['notif_type', 'is_read']

@admin.register(WalletTransaction)
class WalletTxAdmin(admin.ModelAdmin):
    list_display = ['user', 'tx_type', 'amount', 'balance_after', 'created_at']

@admin.register(Brief)
class BriefAdmin(admin.ModelAdmin):
    list_display = ['title', 'client', 'status', 'budget_min', 'budget_max', 'created_at']

@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = ['order', 'opened_by', 'status', 'created_at']

admin.site.register(Message)
admin.site.register(Favorite)
admin.site.register(Achievement)
admin.site.register(Referral)
admin.site.register(CustomOffer)
admin.site.register(PortfolioItem)

admin.site.site_header  = 'FreelanceHub Admin'
admin.site.site_title   = 'FreelanceHub'
admin.site.index_title  = 'Boshqaruv paneli'
