from rest_framework import serializers
from django.contrib.auth.models import User
from .models import UserProfile, Transaction, FinancialInsight

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'password')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user

class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = '__all__'

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = '__all__'
        read_only_fields = ('user', 'predicted_category')

class FinancialInsightSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancialInsight
        fields = '__all__'
