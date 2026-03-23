from rest_framework import serializers

from .models import Symbol, SymbolSet


class SymbolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Symbol
        fields = ("id", "symbol_set", "code", "label", "category", "asset_url", "legal_note", "is_active")
        read_only_fields = ("id",)


class SymbolSetSerializer(serializers.ModelSerializer):
    symbols = SymbolSerializer(many=True, read_only=True)

    class Meta:
        model = SymbolSet
        fields = (
            "id",
            "tenant",
            "name",
            "authority",
            "license_type",
            "allowed_use",
            "proof_url",
            "valid_from",
            "valid_to",
            "is_active",
            "symbols",
        )
        read_only_fields = ("id",)
