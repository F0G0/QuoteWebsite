from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Quote, Reaction


User = get_user_model()


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    """
    Админка для цитат:
    - список цитат
    - фильтр по типу источника и автору
    - поиск по тексту и названию источника
    """
    list_display = (
        'id',
        'quote_content',
        'source_name',
        'source_type',
        'author',
        'weight',
        'views',
    )
    list_filter = ('source_type', 'author')
    search_fields = ('quote_content', 'source_name', 'author__username')
    readonly_fields = ('views',)  # чтобы руками не править
    list_per_page = 25


@admin.register(Reaction)
class ReactionAdmin(admin.ModelAdmin):
    """
    Админка для реакций (лайк/дизлайк):
    - видно, кто какую реакцию поставил
    - можно фильтровать по типу реакции
    """
    list_display = ('id', 'quote', 'user', 'value')
    list_filter = ('value',)
    search_fields = ('user__username', 'quote__quote_content')
    list_select_related = ('user', 'quote')
    list_per_page = 50


class CustomUserAdmin(BaseUserAdmin):
    """
    Кастомная админка для пользователей:
    - просмотр всех пользователей
    - редактирование данных
    - бан/разбан через поле is_active
    - массовые действия: забанить / разбанить
    """
    list_display = (
        'username',
        'email',
        'is_active',
        'is_staff',
        'is_superuser',
        'last_login',
        'date_joined',
    )
    list_filter = ('is_active', 'is_staff', 'is_superuser')
    search_fields = ('username', 'email')
    ordering = ('username',)
    actions = ['ban_users', 'unban_users']

    def ban_users(self, request, queryset):
        """Пометить выбранных пользователей как забаненных (is_active=False)."""
        updated = queryset.update(is_active=False)
        self.message_user(request, f"Забанено пользователей: {updated}")
    ban_users.short_description = "Забанить выбранных пользователей"

    def unban_users(self, request, queryset):
        """Снять бан (is_active=True)."""
        updated = queryset.update(is_active=True)
        self.message_user(request, f"Разбанено пользователей: {updated}")
    unban_users.short_description = "Разбанить выбранных пользователей"


# перерегистрируем модель пользователя с нашим админом
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)
