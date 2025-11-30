"""
Finance Tracker Views - Complete CRUD Operations
Reflects a Calculated Balance Model (Balance = Income - Expenses)
User document only stores historical data, not current totals.
"""

from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse, HttpResponseForbidden
from finance.db import (get_category_summary,
    create_user, authenticate_user, get_user_by_id,
    create_transaction, get_user_transactions, delete_transaction,
    create_debt, get_user_debts, update_debt_status, delete_debt,
    create_goal, get_user_goals, update_goal_progress, delete_goal,
    get_news, create_news, update_user_balance, get_user_by_username,
    get_advanced_debt_stats,
    change_user_password  
)
from datetime import datetime, timedelta
from collections import defaultdict
import json
import io
import base64
import numpy as np
import matplotlib.pyplot as plt
# =============================
# CONSTANTS: CLASSIFICATION LISTS
# =============================

EXPENSE_CATEGORIES = [
    'Shopping', 'Food', 'Transport', 'Workspace', 'Entertainment', 'Bills', 'Education', 'Other'
]

INCOME_SOURCES = [
    'Salary', 'Side Gig', 'Investment Return', 'Gift', 'Loan Repayment', 'Allowance', 'Other'
]


# =============================
# DECORATORS & HELPERS
# =============================

def login_required_decorator(view_func):
    """Custom login required decorator using session (for HTML views)"""
    def wrapper(request, *args, **kwargs):
        if view_func.__name__ in ['login_view', 'signup_view']:
            return view_func(request, *args, **kwargs)
            
        if 'user_id' not in request.session:
            if request.path.startswith('/api/'):
                return JsonResponse({'error': 'Authentication required'}, status=403)
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper


def login_required_api(view_func):
    """Decorator for API endpoints that require an active session"""
    def wrapper(request, *args, **kwargs):
        if 'user_id' not in request.session:
            return JsonResponse({'error': 'Authentication required. Log in via web first.'}, status=403)
        return view_func(request, *args, **kwargs)
    return wrapper

def load_json_body(request):
    try:
        return json.loads(request.body)
    except json.JSONDecodeError:
        return {'error': 'Invalid JSON body'}

# --- Calculation Helper Functions ---

def calculate_change_percentage(current, previous):
    """Calculates percentage change, safely handling zero division."""
    if previous is None or previous == 0:
        return 0.0 if current == 0 else 100.0 * (1 if current > 0 else -1)
    try:
        return ((current - previous) / previous) * 100
    except (ZeroDivisionError, TypeError):
        return 0.0

def get_monthly_summary(transactions, months=6):
    """Aggregates income and expenses by month for charting."""
    monthly_data = defaultdict(lambda: {'income': 0.0, 'expense': 0.0})
    
    today = datetime.now()
    current_month_iter = today.replace(day=1)
    for _ in range(months - 1):
        current_month_iter = (current_month_iter - timedelta(days=1)).replace(day=1)
    cutoff_date = current_month_iter
        
    for t in transactions:
        try:
            t_date = t.get('date', datetime.min)
            if isinstance(t_date, str):
                t_date = datetime.strptime(t_date.split('T')[0], '%Y-%m-%d')
        except (ValueError, KeyError, TypeError):
            continue

        if t_date >= cutoff_date.replace(hour=0, minute=0, second=0, microsecond=0):
            month_key = t_date.strftime('%Y-%m')
            
            if t['type'] == 'income':
                monthly_data[month_key]['income'] += t['amount']
            elif t['type'] == 'expense':
                monthly_data[month_key]['expense'] += t['amount']
    
    labels = []
    income_data = []
    expense_data = []
    
    temp_month_iter = cutoff_date.replace(day=1)
    for _ in range(months):
        key = temp_month_iter.strftime('%Y-%m')
        labels.append(key)
        income_data.append(monthly_data[key]['income'])
        expense_data.append(monthly_data[key]['expense'])
        
        if temp_month_iter.month == 12:
            temp_month_iter = temp_month_iter.replace(year=temp_month_iter.year + 1, month=1)
        else:
            temp_month_iter = temp_month_iter.replace(month=temp_month_iter.month + 1)
            
    return {'labels': labels, 'income': income_data, 'expense': expense_data}

def get_category_summary(transactions, for_chart=False):
    """Aggregates expenses by classification."""
    category_totals = defaultdict(float)
    
    for t in transactions:
        if t['type'] == 'expense':
            classification = t.get('classification', 'Uncategorized')
            amount = t['amount']
            category_totals[classification] += amount
            
    sorted_totals = sorted(category_totals.items(), key=lambda item: item[1], reverse=True)
    
    if for_chart:
        # Format for Chart.js
        top_categories = sorted_totals[:4]
        other_total = sum(amount for _, amount in sorted_totals[4:])
        
        labels = [cat for cat, _ in top_categories]
        data = [amount for _, amount in top_categories]
        
        if other_total > 0:
            labels.append('Other')
            data.append(other_total)
            
        return {'labels': labels, 'data': data}
    else:
        # Format for text list
        breakdown_list = []
        for label, amount in sorted_totals:
            breakdown_list.append({'label': label, 'amount': amount})
        return breakdown_list

def create_goal_transfer_transaction(user_id, amount, goal_name):
    """Logs the goal contribution as a separate expense transaction."""
    classification = "Goal Transfer" 
    description = f"Transfer to: {goal_name}"
    return create_transaction(user_id, 'expense', classification, amount, description)


# =============================
# AUTHENTICATION VIEWS 
# =============================

@require_http_methods(["GET", "POST"])
def login_view(request):
    """User login"""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        if not username or not password:
            messages.error(request, 'Please fill in all fields')
            return render(request, 'finance/login.html', {})
        
        user = authenticate_user(username, password)
        if user:
            request.session['user_id'] = user['_id']
            request.session['username'] = user['username']
            request.session['role'] = user['role']
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password')
    
    return render(request, 'finance/login.html', {})


@require_http_methods(["GET", "POST"])
def signup_view(request):
    """User signup"""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        role = request.POST.get('role', 'Student')
        
        if not username or not password:
            messages.error(request, 'Please fill in all fields')
            return render(request, 'finance/signup.html', {})
        
        if len(password) < 6:
            messages.error(request, 'Password must be at least 6 characters')
            return render(request, 'finance/signup.html', {})
        
        user, error = create_user(username, password, role)
        if user:
            messages.success(request, 'Account created successfully! Please login.')
            return redirect('login')
        else:
            messages.error(request, error or 'Failed to create account')
    
    return render(request, 'finance/signup.html', {})


def logout_view(request):
    """User logout"""
    request.session.flush()
    messages.success(request, 'You have been logged out')
    return redirect('login')


# =============================
# MAIN PAGE VIEWS (HTML)
# =============================

@login_required_decorator
def dashboard_view(request):
    """Dashboard overview: Recalculates all financial metrics from sources."""
    user_id = request.session['user_id']
    
    # 1. Fetch Data
    user = get_user_by_id(user_id) 
    if not user:
        return redirect('logout') 
        
    transactions = get_user_transactions(user_id)
    goals = get_user_goals(user_id)
    debts = get_user_debts(user_id)

    # 2. Clean/Normalize IDs
    for t in transactions:
        if '_id' in t: t['id'] = str(t.pop('_id'))
    for g in goals:
        if '_id' in g: g['id'] = str(g.pop('_id'))
        
        current = g.get('currentAmount', 0.0)
        target = g.get('targetAmount', 0.0)
        
        if target > 0:
            percent = (current / target) * 100
        else:
            percent = 0 # Avoid ZeroDivisionError if target is 0
            
        g['progress_percent'] = percent # Add the new value to the dictionary
    for d in debts:
        if '_id' in d: d['id'] = str(d.pop('_id'))
    
    # 3. Calculate CORE Metrics (Balance is derived from transactions)
    total_income = sum(t['amount'] for t in transactions if t['type'] == 'income')
    total_expenses = sum(t['amount'] for t in transactions if t['type'] == 'expense')
    total_savings = sum(g.get('currentAmount', 0.0) for g in goals) 
    
    balance = total_income - total_expenses

    # 4. Handle Historical Data (Percentages)
    prev_income = user.get('last_month_income', 0.0) 
    prev_expenses = user.get('last_month_expenseTotal', 0.0)
    prev_savings = user.get('last_savings', 0.0)
    prev_balance = user.get('last_balance', 0.0)
    
    income_change = calculate_change_percentage(total_income, prev_income)
    expense_change = calculate_change_percentage(total_expenses, prev_expenses)
    savings_change = calculate_change_percentage(total_savings, prev_savings)
    balance_change = calculate_change_percentage(balance, prev_balance)
    
    balance_income_change = balance_change 
    balance_expense_change = balance_change 
    
    # 5. Debt Metrics
    total_owed = sum(d['amount'] for d in debts if d['type'] == 'owe' and d['status'] != 'paid')
    total_owed_to_me = sum(d['amount'] for d in debts if d['type'] == 'owed' and d['status'] != 'paid')
    
    prev_total_owed = user.get('last_total_owed', 0.0)
    prev_total_owed_to_me = user.get('last_total_owed_to_me', 0.0)
    
    debt_owed_change = calculate_change_percentage(total_owed, prev_total_owed)
    debt_owed_to_me_change = calculate_change_percentage(total_owed_to_me, prev_total_owed_to_me)
    
    debt_owed_change_abs = abs(debt_owed_change)
    debt_owed_to_me_change_abs = abs(debt_owed_to_me_change)

    money_flow_data = get_monthly_summary(transactions, months=6)
    recent_expenses = sorted(
        transactions, 
        key=lambda x: x.get('date', datetime.min), 
        reverse=True
    )[:3]

    print("Transactions for chart:", transactions)

    
    category_data = get_category_summary(transactions)
    print("Category summary:", category_data)

    # Ensure we extract labels and amounts safely
    labels = category_data.get('labels', []) if isinstance(category_data, dict) else []
    amounts = np.array(category_data.get('data', [])) if isinstance(category_data, dict) else np.array([])

    if len(labels) > 0 and amounts.sum() > 0:
        fig, ax = plt.subplots(figsize=(4, 4))
        colors = plt.get_cmap('tab20').colors
        ax.pie(amounts, labels=labels, autopct='%1.1f%%', startangle=90, colors=colors[:len(labels)])
        ax.axis('equal')

        buf = io.BytesIO()
        plt.savefig(buf, format='png', bbox_inches='tight')
        buf.seek(0)
        pie_chart_base64 = base64.b64encode(buf.read()).decode('utf-8')
        buf.close()
        plt.close(fig)
    else:
        pie_chart_base64 = None


                

    today = datetime.now()
    month_start = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    week_start = today - timedelta(days=(today.weekday() + 1) % 7)
    
    daily_expenses = sum(t['amount'] for t in transactions 
                         if t['type'] == 'expense' and isinstance(t.get('date'), datetime) and t['date'].date() == today.date())
    weekly_expenses = sum(t['amount'] for t in transactions 
                          if t['type'] == 'expense' and isinstance(t.get('date'), datetime) and t['date'] >= week_start)
    monthly_expenses = sum(t['amount'] for t in transactions 
                           if t['type'] == 'expense' and isinstance(t.get('date'), datetime) and t['date'] >= month_start)
    
    # 7. Update DB (Store current values for next period's comparison)
    update_user_balance(
        user_id, 
        current_balance=balance, 
        income=total_income, 
        savings=total_savings, 
        expense_total=total_expenses,
        total_owed=total_owed,
        total_owed_to_me=total_owed_to_me
    )

    context = {
        'user': user,
        'balance': balance,
        'income': total_income,
        'expenses': total_expenses,
        'savings': total_savings,
        'total_owed': total_owed,
        'total_owed_to_me': total_owed_to_me,
        'debt_owed_change': debt_owed_change,
        'debt_owed_to_me_change': debt_owed_to_me_change,
        'debt_owed_change_abs': debt_owed_change_abs,
        'debt_owed_to_me_change_abs': debt_owed_to_me_change_abs,
        'balance_income_change': balance_income_change,
        'balance_expense_change': balance_expense_change,
        'income_change': income_change,
        'savings_change': savings_change,
        'goals': goals,
        'recent_expenses': recent_expenses,
        'money_flow_data': json.dumps(money_flow_data),
        'category_data': json.dumps(category_data),
        'pie_chart': pie_chart_base64,
        'daily_expenses': daily_expenses,
        'weekly_expenses': weekly_expenses,
        'monthly_expenses': monthly_expenses,
    }
    
    return render(request, 'finance/dashboard.html', context)


# =============================
# TRANSACTION VIEWS
# =============================
@login_required_decorator
def expenses_view(request):
    """Expenses page - READ all transactions and handle form submissions (DELETE only)."""
    user_id = request.session['user_id']
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'delete':
            transaction_id = request.POST.get('transaction_id')
            if delete_transaction(transaction_id, user_id):
                messages.success(request, 'Transaction deleted successfully')
            else:
                messages.error(request, 'Failed to delete transaction')
        
        return redirect('expenses')
    
    # --- GET request logic (Data Retrieval) ---
    transactions = get_user_transactions(user_id)
    
    for t in transactions:
        if '_id' in t: t['id'] = str(t.pop('_id'))
    
    expenses = [t for t in transactions if t['type'] == 'expense']
    income_transactions = [t for t in transactions if t['type'] == 'income']
    
    today = datetime.now()
    month_start = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    week_start = today - timedelta(days=(today.weekday() + 1) % 7)
    
    daily_expenses = sum(t['amount'] for t in expenses 
                         if isinstance(t.get('date'), datetime) and t['date'].date() == today.date())
    weekly_expenses = sum(t['amount'] for t in expenses 
                          if isinstance(t.get('date'), datetime) and t['date'] >= week_start)
    monthly_expenses = sum(t['amount'] for t in expenses 
                           if isinstance(t.get('date'), datetime) and t['date'] >= month_start)
                           
    breakdown_list = get_category_summary(transactions, for_chart=False) # Get text list
    
    context = {
        'user': get_user_by_id(user_id),
        'expenses': expenses,
        'income_transactions': income_transactions,
        'all_transactions': sorted(transactions, key=lambda x: x.get('date', datetime.min), reverse=True),
        'category_breakdown_list': breakdown_list, 
        'expense_categories': EXPENSE_CATEGORIES, 
        'income_sources': INCOME_SOURCES,
        
        # Summary Metrics
        'daily_expenses': daily_expenses,
        'weekly_expenses': weekly_expenses,
        'monthly_expenses': monthly_expenses,
    }
    
    return render(request, 'finance/expenses.html', context)

@login_required_decorator
def add_transaction_page(request):
    """Dedicated view to display and process the Add Transaction form."""
    user_id = request.session['user_id']
    
    context = {
        'user': get_user_by_id(user_id),
        'expense_categories': EXPENSE_CATEGORIES,
        'income_sources': INCOME_SOURCES,
    }

    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'add':
            transaction_type = request.POST.get('type', 'expense')
            amount = request.POST.get('amount', '0')
            description = request.POST.get('description', '')
            
            if transaction_type == 'expense':
                classification = request.POST.get('expense_category', 'Other')
            elif transaction_type == 'income':
                classification = request.POST.get('income_source', 'Other')
            else:
                messages.error(request, 'Invalid transaction type')
                return render(request, 'finance/add_transaction.html', context)
            
            try:
                amount = float(amount)
                if amount <= 0:
                    messages.error(request, 'Amount must be greater than 0')
                else:
                    create_transaction(user_id, transaction_type, classification, amount, description)
                    messages.success(request, f'Transaction of ${amount:.2f} ({transaction_type}) recorded successfully!')
                    return redirect('expenses') 
            except ValueError:
                messages.error(request, 'Invalid amount')
        
        return render(request, 'finance/add_transaction.html', context)

    return render(request, 'finance/add_transaction.html', context)


# =============================
# DEBT VIEWS
# =============================
@login_required_decorator
def debts_view(request):
    """Debts page - READ all debts (Index View) and fetch advanced stats"""
    user_id = request.session['user_id']
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'update_status':
            debt_id = request.POST.get('debt_id')
            status = request.POST.get('status', 'pending')
            if update_debt_status(debt_id, user_id, status):
                messages.success(request, 'Debt status updated')
            else:
                messages.error(request, 'Failed to update debt')
        
        elif action == 'delete':
            debt_id = request.POST.get('debt_id')
            if delete_debt(debt_id, user_id):
                messages.success(request, 'Debt deleted successfully')
            else:
                messages.error(request, 'Failed to delete debt')
                
        return redirect('debts') 
    
    # GET request logic
    debt_stats = get_advanced_debt_stats(user_id) 
    net_debt_absolute = abs(debt_stats['net_debt'])
    
    debts = get_user_debts(user_id)
    now = datetime.now()
    
    for debt in debts:
        if '_id' in debt: debt['id'] = str(debt.pop('_id'))
        
        is_overdue = False
        debt['days_left'] = None 
        
        if debt['status'] == 'pending' and debt.get('deadline') and isinstance(debt['deadline'], datetime):
            time_difference = debt['deadline'].date() - now.date()
            days_difference = time_difference.days
            
            if days_difference < 0:
                 is_overdue = True
                 debt['days_overdue'] = abs(days_difference)
            elif days_difference >= 0:
                 debt['days_left'] = days_difference + 1
                 
        debt['is_overdue'] = is_overdue

    debts_owed_all = [d for d in debts if d['type'] == 'owe']
    debts_owed_to_me_all = [d for d in debts if d['type'] == 'owed']
    
    pending_debts_owed = [d for d in debts_owed_all if d['status'] == 'pending']
    pending_debts_owed_to_me = [d for d in debts_owed_to_me_all if d['status'] == 'pending']
    
    all_pending_debts_with_deadlines = [
        d for d in pending_debts_owed + pending_debts_owed_to_me if d.get('deadline')
    ]
    all_pending_debts_with_deadlines.sort(key=lambda x: x['deadline'])
    
    context = {
        'user': get_user_by_id(user_id),
        'net_debt': debt_stats['net_debt'],
        'net_debt_absolute': net_debt_absolute,
        'total_owed': debt_stats['total_owed'],
        'total_owed_to_me': debt_stats['total_owed_to_me'],
        'top_debtors': debt_stats['top_debtors'],
        'top_creditors': debt_stats['top_creditors'],
        'debts_owed': pending_debts_owed,
        'debts_owed_to_me': pending_debts_owed_to_me,
        'all_pending_debts_with_deadlines': all_pending_debts_with_deadlines,
    }
    
    return render(request, 'finance/debts.html', context)

@login_required_decorator
def add_debt_page(request):
    """Dedicated view to handle displaying and submitting the Add Debt form."""
    user_id = request.session['user_id']

    if request.method == 'POST':
        debt_type = request.POST.get('type', 'owe')
        person = request.POST.get('person', '').strip()
        amount = request.POST.get('amount', '0')
        deadline_str = request.POST.get('deadline', '') 
        
        if not person:
            messages.error(request, 'Please enter a person name')
        else:
            try:
                amount = float(amount)
                if amount <= 0:
                    messages.error(request, 'Amount must be greater than 0')
                else:
                    deadline_date = None
                    if deadline_str:
                        try:
                            deadline_date = datetime.strptime(deadline_str, '%Y-%m-%d')
                        except ValueError:
                            messages.error(request, 'Invalid deadline format. Use YYYY-MM-DD.')
                            return redirect('add_debt_page')
                    
                    create_debt(user_id, debt_type, person, amount, deadline=deadline_date)
                    messages.success(request, 'Debt added successfully')
            except ValueError:
                messages.error(request, 'Invalid amount')
        
        return redirect('debts') 

    context = {
        'user': get_user_by_id(user_id),
    }
    return render(request, 'finance/add_debt.html', context)


# =============================
# GOAL VIEWS
# =============================
@login_required_decorator
def goals_view(request):
    user_id = request.session['user_id']
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'update_progress':
            goal_id = request.POST.get('goal_id')
            contribution = request.POST.get('contribution_amount', '0')
            
            goals = get_user_goals(user_id)
            
            for goal in goals:
                if '_id' in goal: 
                    goal['id'] = str(goal.pop('_id'))
            target_goal = next((g for g in goals if g.get('id') == goal_id), None)
            
            if not target_goal:
                messages.error(request, 'Goal not found.')
                return redirect('goals')

            try:
                contribution = float(contribution)
                
                # Check balance
                transactions = get_user_transactions(user_id)
                total_income = sum(t['amount'] for t in transactions if t['type'] == 'income')
                total_expenses = sum(t['amount'] for t in transactions if t['type'] == 'expense')
                current_balance = total_income - total_expenses
                
                if contribution <= 0:
                    messages.error(request, 'Contribution amount must be greater than 0.')
                elif contribution > current_balance:
                    messages.error(request, f'Contribution exceeds current available balance (${current_balance:.2f}).')
                else:
                    new_current_amount = target_goal['currentAmount'] + contribution
                    current_savings = sum(g.get('currentAmount', 0.0) for g in goals if g.get('id') != goal_id) + new_current_amount

                    # Log the transaction FIRST
                    create_goal_transfer_transaction(user_id, contribution, target_goal['goalName'])
                    
                    # --- CRITICAL FIX: Added missing 'contribution' argument ---
                    # The db.py function expects 5 args, we were passing 4
                    if update_goal_progress(goal_id, user_id, contribution, new_current_amount, current_savings):
                        messages.success(request, f'${contribution:.2f} successfully moved to {target_goal["goalName"]}!')
                    else:
                        messages.error(request, 'Failed to update goal.')
            
            except ValueError:
                messages.error(request, 'Invalid contribution amount.')

        elif action == 'delete':
            goal_id = request.POST.get('goal_id')
            
            goals_list_for_deletion = get_user_goals(user_id)
            for g in goals_list_for_deletion:
                if '_id' in g: g['id'] = str(g.pop('_id'))
            goal_to_delete = next((g for g in goals_list_for_deletion if g.get('id') == goal_id), None)
            
            if delete_goal(goal_id, user_id):
                messages.success(request, 'Goal deleted successfully')
                
                if goal_to_delete:
                    deleted_amount = goal_to_delete.get('currentAmount', 0.0)
                    all_goals_after_delete = [g for g in goals_list_for_deletion if g.get('id') != goal_id]
                    new_savings_total = sum(g.get('currentAmount', 0.0) for g in all_goals_after_delete)
                    
                    # Update historical savings (no balance impact)
                    update_user_balance(user_id, savings=new_savings_total) 
            else:
                messages.error(request, 'Failed to delete goal')
                
        return redirect('goals')
    
    # --- GET REQUEST LOGIC ---
    user = get_user_by_id(user_id) 
    goals = get_user_goals(user_id)
    
    transactions = get_user_transactions(user_id)
    total_income = sum(t['amount'] for t in transactions if t['type'] == 'income')
    total_expenses = sum(t['amount'] for t in transactions if t['type'] == 'expense')
    current_balance = total_income - total_expenses
    
    for goal in goals: 
        if '_id' in goal: goal['id'] = str(goal.pop('_id'))
        
        target = goal.get('targetAmount', 0.0)
        current = goal.get('currentAmount', 0.0)
        goal['amount_needed'] = max(0.0, target - current)
        
    
    context = {
        'user': user,
        'goals': goals,
        'current_balance': current_balance, 
    }
    
    return render(request, 'finance/goals.html', context)

@login_required_decorator
def create_goal_page(request):
    """Dedicated view to display and process the Add Goal form."""
    user_id = request.session['user_id']
    
    if request.method == 'POST':
        goal_name = request.POST.get('goal_name', '').strip()
        target_amount = request.POST.get('target_amount', '0')
        category = request.POST.get('category', '')
        deadline = request.POST.get('deadline', '')
        
        if not goal_name:
            messages.error(request, 'Please enter a goal name')
        else:
            try:
                target_amount = float(target_amount)
                if target_amount <= 0:
                    messages.error(request, 'Target amount must be greater than 0')
                else:
                    deadline_date = None
                    if deadline:
                        try:
                            deadline_date = datetime.strptime(deadline, '%Y-%m-%d')
                        except ValueError:
                            messages.error(request, 'Invalid deadline format. Use YYYY-MM-DD.')
                            return redirect('create_goal_page')
                    
                    create_goal(user_id, goal_name, target_amount, category, deadline_date)
                    messages.success(request, 'Goal added successfully')
            except ValueError:
                messages.error(request, 'Invalid target amount')
        
        return redirect('goals') 
    
    context = {
        'user': get_user_by_id(user_id),
    }
    return render(request, 'finance/add_goal.html', context)


# =============================
# NEWS & API VIEWS
# =============================
@login_required_decorator
def news_view(request):
    user_id = request.session['user_id']
    context = {
        'user': get_user_by_id(user_id),
        'news': [] # Data will be injected by JavaScript in the template
    }
    return render(request, 'finance/news.html', context)

# --- NEW VIEW FOR SETTINGS ---
@login_required_decorator
def settings_view(request):
    """Displays the user settings page and handles password change."""
    user_id = request.session['user_id']
    
    if request.method == 'POST':
        old_password = request.POST.get('old_password')
        new_password1 = request.POST.get('new_password1')
        new_password2 = request.POST.get('new_password2')

        # --- Validation ---
        if not old_password or not new_password1 or not new_password2:
            messages.error(request, 'Please fill in all password fields.')
            return redirect('settings')
        
        if new_password1 != new_password2:
            messages.error(request, 'New passwords do not match.')
            return redirect('settings')
        
        if len(new_password1) < 6:
            messages.error(request, 'New password must be at least 6 characters.')
            return redirect('settings')

        # --- Attempt to change the password ---
        success, message = change_user_password(user_id, old_password, new_password1)
        
        if success:
            messages.success(request, message)
        else:
            messages.error(request, message)
        
        return redirect('settings')

    # --- GET request ---
    context = {
        'user': get_user_by_id(user_id),
    }
    return render(request, 'finance/settings.html', context)
# --- END NEW VIEW ---


# --- ALL API ENDPOINTS ---

@csrf_exempt
@require_http_methods(["POST"])
@login_required_api
def add_transaction_api(request):
    """API endpoint to CREATE transaction"""
    try:
        user_id = request.session['user_id']
        data = load_json_body(request)
        if 'error' in data: return JsonResponse(data, status=400)

        transaction_type = data.get('type', 'expense')
        amount = data.get('amount', 0)
        description = data.get('description', '')
        
        if transaction_type == 'expense':
            classification = data.get('category', 'Other')
        elif transaction_type == 'income':
            classification = data.get('source', data.get('classification', 'Other'))
        else:
            return JsonResponse({'error': 'Invalid transaction type'}, status=400)
        
        transaction = create_transaction(user_id, transaction_type, classification, amount, description)
        return JsonResponse({'success': True, 'transaction': transaction})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
@login_required_api
def get_transactions_api(request):
    """API endpoint to READ transactions"""
    try:
        user_id = request.session['user_id']
        limit = request.GET.get('limit', None)
        
        if limit:
            limit = int(limit)
        
        transactions = get_user_transactions(user_id, limit)
        for t in transactions:
             if '_id' in t: t['id'] = str(t.pop('_id'))
        
        return JsonResponse({'success': True, 'transactions': transactions})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["DELETE", "POST"])
@login_required_api
def delete_transaction_api(request):
    """API endpoint to DELETE transaction"""
    try:
        user_id = request.session['user_id']
        data = load_json_body(request)
        if 'error' in data: return JsonResponse(data, status=400)
        
        transaction_id = data.get('transaction_id')
        
        success = delete_transaction(transaction_id, user_id)
        if success:
            return JsonResponse({'success': True, 'message': 'Transaction deleted'})
        else:
            return JsonResponse({'error': 'Failed to delete transaction or ID not found'}, status=400)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
@login_required_api
def add_debt_api(request):
    """API endpoint to CREATE debt"""
    try:
        user_id = request.session['user_id']
        data = load_json_body(request)
        if 'error' in data: return JsonResponse(data, status=400)

        debt_type = data.get('type', 'owe')
        person = data.get('person')
        amount = data.get('amount')
        status = data.get('status', 'pending')
        
        if not person or not amount:
            return JsonResponse({'error': 'Missing person or amount fields'}, status=400)
            
        debt = create_debt(user_id, debt_type, person, amount, status=status)
        return JsonResponse({'success': True, 'debt': debt})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
@login_required_api
def get_debts_api(request):
    try:
        user_id = request.session['user_id']
        
        debts = get_user_debts(user_id)
        for d in debts:
            if '_id' in d: d['id'] = str(d.pop('_id'))

        return JsonResponse({'success': True, 'debts': debts})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["PUT", "POST"])
@login_required_api
def update_debt_api(request):
    try:
        user_id = request.session['user_id']
        data = load_json_body(request)
        if 'error' in data: return JsonResponse(data, status=Warning)

        debt_id = data.get('debt_id')
        status = data.get('status')
        
        if not debt_id or not status:
            return JsonResponse({'error': 'Missing debt_id or status fields'}, status=400)
            
        success = update_debt_status(debt_id, user_id, status)
        if success:
            return JsonResponse({'success': True, 'message': 'Debt status updated'})
        else:
            return JsonResponse({'error': 'Failed to update debt'}, status=400)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["DELETE", "POST"])
@login_required_api
def delete_debt_api(request):
    try:
        user_id = request.session['user_id']
        data = load_json_body(request)
        if 'error' in data: return JsonResponse(data, status=400)
        
        debt_id = data.get('debt_id')
        
        success = delete_debt(debt_id, user_id)
        if success:
            return JsonResponse({'success': True, 'message': 'Debt deleted'})
        else:
            return JsonResponse({'error': 'Failed to delete debt or ID not found'}, status=400)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
@login_required_api
def add_goal_api(request):
    try:
        user_id = request.session['user_id']
        data = load_json_body(request)
        if 'error' in data: return JsonResponse(data, status=400)

        goal_name = data.get('goal_name')
        target_amount = data.get('target_amount')
        category = data.get('category', '')
        deadline = data.get('deadline', None)

        if not goal_name or not target_amount:
            return JsonResponse({'error': 'Missing goal_name or target_amount'}, status=400)

        if deadline:
            try:
                deadline = datetime.strptime(deadline, '%Y-%m-%d')
            except ValueError:
                return JsonResponse({'error': 'Invalid deadline format. Use YYYY-MM-DD.'}, status=400)

        goal = create_goal(user_id, goal_name, target_amount, category, deadline)
        return JsonResponse({'success': True, 'goal': goal})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
@login_required_api
def get_goals_api(request):
    try:
        user_id = request.session['user_id']
        
        goals = get_user_goals(user_id)
        for g in goals:
            if '_id' in g: g['id'] = str(g.pop('_id'))

        return JsonResponse({'success': True, 'goals': goals})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["PUT", "POST"])
@login_required_api
def update_goal_api(request):
    """API endpoint to UPDATE goal progress (handles contribution)"""
    try:
        user_id = request.session['user_id']
        data = load_json_body(request)
        if 'error' in data: return JsonResponse(data, status=400)
        
        goal_id = data.get('goal_id')
        contribution = data.get('current_amount') 
        
        if not goal_id or contribution is None:
            return JsonResponse({'error': 'Missing goal_id or contribution amount'}, status=400)
        
        goals = get_user_goals(user_id)
        for goal in goals:
            if '_id' in goal: goal['id'] = str(goal.pop('_id'))
        target_goal = next((g for g in goals if g.get('id') == goal_id), None)
        
        if not target_goal:
            return JsonResponse({'error': 'Goal not found'}, status=Choose)
        
        new_current_amount = target_goal['currentAmount'] + float(contribution)
        current_savings = sum(g.get('currentAmount', 0.0) for g in goals if g.get('id') != goal_id) + new_current_amount
        
        create_goal_transfer_transaction(user_id, float(contribution), target_goal['goalName'])
        
        # --- CRITICAL FIX: Added missing 'contribution' argument ---
        success = update_goal_progress(goal_id, user_id, float(contribution), new_current_amount, current_savings)
        
        if success:
            return JsonResponse({'success': True, 'message': 'Goal progress updated'})
        else:
            return JsonResponse({'error': 'Failed to update goal'}, status=400)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["DELETE", "POST"])
@login_required_api
def delete_goal_api(request):
    try:
        user_id = request.session['user_id']
        data = load_json_body(request)
        if 'error' in data: return JsonResponse(data, status=400)
        
        goal_id = data.get('goal_id')
        
        success = delete_goal(goal_id, user_id)
        if success:
            return JsonResponse({'success': True, 'message': 'Goal deleted'})
        else:
            return JsonResponse({'error': 'Failed to delete goal or ID not found'}, status=400)
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def add_news_api(request):
    try:
        data = load_json_body(request)
        if 'error' in data: return JsonResponse(data, status=400)

        title = data.get('title')
        content = data.get('content')
        date = data.get('date', None)
        
        if date:
            try:
                date = datetime.strptime(date, '%Y-%m-%d')
            except ValueError:
                date = None
        
        article = create_news(title, content, date)
        return JsonResponse({'success': True, 'article': article})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_news_api(request):
    try:
        limit = request.GET.get('limit', 10)
        limit = int(limit)
        
        news_articles = get_news(limit)
        for a in news_articles:
             if '_id' in a: a['id'] = str(a.pop('_id'))
             
        return JsonResponse({'success': True, 'news': news_articles})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500) 


@csrf_exempt
@require_http_methods(["GET"])
def get_user_api(request):
    try:
        username = request.GET.get('username')
        
        user = get_user_by_username(username)
        if not user:
            return JsonResponse({'error': 'User not found'}, status=404)
        
        if 'password' in user: del user['password']
        if '_id' in user: del user['_id']

        return JsonResponse({'success': True, 'user': user})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["PUT", "POST"])
@login_required_api
def update_user_balance_api(request):
    """
    DEPRECATED: This API only updates historical data stored in the user doc.
    """
    try:
        user_id = request.session['user_id']
        data = load_json_body(request)
        
        income = data.get('income', None)
        savings = data.get('savings', None)
        expense_total = data.get('expense_total', None)
        
        update_user_balance(user_id, income=income, savings=savings, expense_total=expense_total)
        return JsonResponse({'success': True, 'message': 'User historicals updated'})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)