from django.urls import path
from . import views

urlpatterns = [
    path('blog/suggest/', views.BlogSuggestView.as_view(), name='blog-suggest'),
]
