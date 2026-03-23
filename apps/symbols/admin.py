from django.contrib import admin

from .models import Symbol, SymbolSet


class SymbolInline(admin.TabularInline):
    model = Symbol
    extra = 0


@admin.register(SymbolSet)
class SymbolSetAdmin(admin.ModelAdmin):
    list_display = ("name", "authority", "license_type", "is_active")
    inlines = [SymbolInline]


@admin.register(Symbol)
class SymbolAdmin(admin.ModelAdmin):
    list_display = ("code", "label", "category", "symbol_set", "is_active")
    search_fields = ("code", "label")
    list_filter = ("category", "is_active")
