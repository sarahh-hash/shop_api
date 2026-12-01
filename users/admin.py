from django.contrib import admin
from users.models import CustomUser
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm


class CustomUserCreationForm(AdminUserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('email', 'hands', 'phone_number', 'birthdate')

# Register your models here.
@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    add_form = CustomUserCreationForm
    search_fields = ('email',)
    list_display = ["id", "email", "is_active"]
    list_editable = ["is_active"]
    ordering = ["email"]
    fieldsets = (
        ("Main", {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("hands", "phone_number", "birthdate")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
    )
    add_fieldsets = (
        (None, {"fields": ("email", "hands", "phone_number", "birthdate", "usable_password", "password1", "password2")}),
    )
