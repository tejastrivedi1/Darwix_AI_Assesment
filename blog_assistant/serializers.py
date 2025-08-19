from rest_framework import serializers
from .models import BlogSuggestionTask

class BlogSuggestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlogSuggestionTask
        fields = '__all__'

class BlogSuggestionRequestSerializer(serializers.Serializer):
    body_markdown = serializers.CharField()
    tone = serializers.ChoiceField(choices=['formal', 'casual', 'clickbait'], default='formal')

class BlogSuggestionResponseSerializer(serializers.Serializer):
    titles = serializers.ListField(child=serializers.CharField())
    meta_description = serializers.CharField()
    tags = serializers.ListField(child=serializers.CharField())
    estimated_reading_time = serializers.IntegerField()