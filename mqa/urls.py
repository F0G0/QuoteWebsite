from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('home', views.home, name='home'),
    path('sign-up', views.sign_up, name='sign_up'),
    path('create-post', views.create_quote, name='create_quote'),
    path('quotes', views.quotes_list, name='quotes_list'),
    path('my-quotes', views.my_quotes, name='my_quotes'),
    path('quotes/<int:quote_id>/delete', views.delete_quote, name='delete_quote'),
    path('quotes/<int:quote_id>/edit-weight', views.edit_quote_weight, name='edit_quote_weight'),
    path('top', views.top_quotes, name='top_quotes'),
    path('login', views.login_view, name='login'),
    path('users/<int:user_id>/quotes/', views.user_quotes_list, name='user_quotes_list'),
    path('quote/<int:quote_id>/', views.quote_detail, name='quote_detail'),
    path('quote/<int:quote_id>/reaction/', views.quote_reaction, name='quote_reaction'),

    path(
        'quote/<int:quote_id>/reactions/<str:reaction_type>/',
        views.quote_reaction_users,
        name='quote_reaction_users'
    ),

    path('profile', views.my_profile, name='my_profile'),
    path('edit-profile', views.edit_profile, name='edit_profile'),
]
