
from django.urls import path
from . import views
from django.contrib.auth import views as auth_views


urlpatterns = [
    path('', views.home, name='home'),
     path('explore/', views.explore, name='explore'),
     path('how-it-works/', views.how_it_works, name='how_it_works'),
     path('about/', views.about, name='about'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('forgot-password/', auth_views.PasswordResetView.as_view(
    template_name='core/password.html'), name='password_reset'),
    path('forgot-password/sent/', auth_views.PasswordResetDoneView.as_view(
    template_name='core/password.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
    template_name='core/password.html'), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(
    template_name='core/password.html'), name='password_reset_complete'),
    path('profile/', views.my_profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('skills/add/', views.add_skill, name='add_skill'),
    path('skill/<int:pk>/edit/', views.edit_skill, name='edit_skill'),
    path('profile/delete/', views.delete_account, name='delete_account'),
    path('skill/<int:pk>/delete/', views.delete_skill, name='delete_skill'),
    path('skill/<int:pk>/', views.skill_detail, name='skill_detail'),
    path('requests/', views.my_requests, name='my_requests'),
    path('requests/<int:pk>/cancel/', views.cancel_request, name='cancel_request'),
    path('requests/<int:pk>/complete/', views.complete_request, name='complete_request'),
    path('user/<str:username>/', views.public_profile, name='public_profile'),
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/toggle-user/<int:pk>/', views.admin_toggle_user, name='admin_toggle_user'),
    path('dashboard/delete-skill/<int:pk>/', views.admin_delete_skill, name='admin_delete_skill'),
    path('requests/all/', views.all_requests, name='all_requests'),
    path('requests/<int:pk>/schedule/', views.schedule_request, name='schedule_request'),
    path('requests/<int:pk>/certificate/', views.certificate, name='certificate'),
    path('review/<int:pk>/', views.add_review, name='add_review'),
    path('requests/<int:pk>/<str:action>/', views.respond_request, name='respond_request'),

]
