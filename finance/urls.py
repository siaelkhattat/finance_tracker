"""
Finance Tracker URLs
Organized and corrected to match views.py structure
"""
from django.urls import path
from finance import views

urlpatterns = [
    # =============================
    # Authentication URLs
    # =============================
    path('', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    
    # =============================
    # Main Page URLs (HTML Views)
    # =============================
    path('dashboard/', views.dashboard_view, name='dashboard'),
    
    path('expenses/', views.expenses_view, name='expenses'),
    path('expenses/add/', views.add_transaction_page, name='add_transaction_page'), 
    
    path('debts/', views.debts_view, name='debts'),
    path('debts/add/', views.add_debt_page, name='add_debt_page'),
    
    path('goals/', views.goals_view, name='goals'),
    path('goals/add/', views.create_goal_page, name='create_goal_page'),
    
    path('news/', views.news_view, name='news'),
    
    # =============================
    # Transaction API Endpoints
    # =============================
    path('api/transactions/add/', views.add_transaction_api, name='add_transaction_api'),
    path('api/transactions/get/', views.get_transactions_api, name='get_transactions_api'),
    path('api/transactions/delete/', views.delete_transaction_api, name='delete_transaction_api'),
    
    # =============================
    # Debt API Endpoints
    # =============================
    path('api/debts/add/', views.add_debt_api, name='add_debt_api'), 
    path('api/debts/get/', views.get_debts_api, name='get_debts_api'),
    path('api/debts/update/', views.update_debt_api, name='update_debt_api'),
    path('api/debts/delete/', views.delete_debt_api, name='delete_debt_api'),
    
    # =============================
    # Goal API Endpoints
    # =============================
    path('api/goals/add/', views.add_goal_api, name='add_goal_api'), 
    path('api/goals/get/', views.get_goals_api, name='get_goals_api'),
    path('api/goals/update/', views.update_goal_api, name='update_goal_api'),
    path('api/goals/delete/', views.delete_goal_api, name='delete_goal_api'),
    
    # =============================
    # News API Endpoints
    # =============================
    path('api/news/add/', views.add_news_api, name='add_news_api'),
    path('api/news/get/', views.get_news_api, name='get_news_api'),
    
    # =============================
    # User API Endpoints
    # =============================
    path('api/user/get/', views.get_user_api, name='get_user_api'),
    path('api/user/update-balance/', views.update_user_balance_api, name='update_user_balance_api'),




        path('settings/', views.settings_view, name='settings'), # <-- ADDED THIS

]