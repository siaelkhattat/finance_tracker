"""
MongoDB connection and database utilities
"""
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime
import bcrypt
from collections import defaultdict
import numpy as np
# -----------------------------
# MongoDB Connection
# -----------------------------
MONGO_URL = "mongodb://localhost:27017"

client = MongoClient(MONGO_URL)

#  database
db = client['expenses_tracker']

# Helper to get collection
def get_collection(name):
    return db[name]

# Convert ObjectId to string
def object_id_to_str(obj):
    if isinstance(obj, ObjectId):
        return str(obj)
    return obj

# Convert string to ObjectId
def str_to_object_id(s):
    if isinstance(s, str) and ObjectId.is_valid(s):
        return ObjectId(s)
    return s


# -----------------------------
# User Operations
# -----------------------------
def get_user_by_username(username):
    users = get_collection('users')
    user = users.find_one({'username': username})
    if user:
        user['_id'] = str(user['_id'])
        user.pop('password', None)
    return user

def create_user(username, password, role):
    users = get_collection('users')
    
    if users.find_one({'username': username}):
        return None, 'Username already exists'
    
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    
    user = {
        'username': username,
        'password': hashed,
        'role': role,
        'created_at': datetime.now()
    }
    
    result = users.insert_one(user)
    user['_id'] = str(result.inserted_id)
    user.pop('password')
    return user, None

def authenticate_user(username, password):
    users = get_collection('users')
    user = users.find_one({'username': username})
    if user and bcrypt.checkpw(password.encode('utf-8'), user['password']):
        user['_id'] = str(user['_id'])
        user.pop('password')
        return user
    return None

def get_user_by_id(user_id):
    users = get_collection('users')
    user = users.find_one({'_id': ObjectId(user_id)})
    if user:
        user['_id'] = str(user['_id'])
        user.pop('password', None)
    return user

def update_user_balance(user_id, income=None, savings=None, expense_total=None,
                        total_owed=None, total_owed_to_me=None,
                        current_balance=None): # Renamed balance to current_balance to reflect its calculation in view
    users = get_collection('users')
    update_data = {}
    
    if income is not None:
        update_data['last_month_income'] = income
    if savings is not None:
        update_data['last_savings'] = savings
    if expense_total is not None:
        update_data['last_month_expenseTotal'] = expense_total
        
    # Store Debt Totals for Historical Comparison
    if total_owed is not None:
        update_data['last_total_owed'] = total_owed
    if total_owed_to_me is not None:
        update_data['last_total_owed_to_me'] = total_owed_to_me
        
    # Store Current Balance for Historical Comparison
    if current_balance is not None:
        update_data['last_balance'] = current_balance

    if update_data:
        users.update_one({'_id': ObjectId(user_id)}, {'$set': update_data})

def change_user_password(user_id, old_password, new_password):
    """
    Checks the user's old password and updates it to the new one.
    """
    users = get_collection('users')
    user = users.find_one({'_id': ObjectId(user_id)})
    
    if not user:
        return False, "User not found."
        
    if bcrypt.checkpw(old_password.encode('utf-8'), user['password']):
        new_hashed = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
        users.update_one({'_id': ObjectId(user_id)}, {'$set': {'password': new_hashed}})
        return True, "Password updated successfully."
    else:
        return False, "Your old password was incorrect."

# -----------------------------
# Transaction Operations 
# -----------------------------
def create_transaction(user_id, transaction_type, classification, amount, description=''):
    transactions = get_collection('transactions')
    transaction = {
        'user_id': user_id,
        'type': transaction_type,
        'classification': classification, 
        'amount': float(amount),
        'description': description,
        'date': datetime.now()
    }
    result = transactions.insert_one(transaction)
    transaction['_id'] = str(result.inserted_id)
    return transaction

def get_user_transactions(user_id, limit=None):
    transactions = get_collection('transactions')
    query = {'user_id': user_id}
    cursor = transactions.find(query).sort('date', -1)
    return [{**doc, '_id': str(doc['_id'])} for doc in cursor]

def delete_transaction(transaction_id, user_id):
    transactions = get_collection('transactions')
    result = transactions.delete_one({'_id': ObjectId(transaction_id), 'user_id': user_id})
    return result.deleted_count > 0

# -----------------------------
# Debt Operations 
# -----------------------------
def create_debt(user_id, debt_type, person, amount, deadline=None, status='pending'):
    debts = get_collection('debts')
    debt = {
        'user_id': user_id,
        'type': debt_type,
        'person': person,
        'amount': float(amount),
        'status': status,
        'date': datetime.now(),
        'deadline': deadline 
    }
    result = debts.insert_one(debt)
    debt['_id'] = str(result.inserted_id)
    return debt

def get_user_debts(user_id):
    debts = get_collection('debts')
    cursor = debts.find({'user_id': user_id}).sort('date', -1)
    return [{**doc, '_id': str(doc['_id'])} for doc in cursor]

def update_debt_status(debt_id, user_id, status):
    debts = get_collection('debts')
    result = debts.update_one({'_id': ObjectId(debt_id), 'user_id': user_id}, {'$set': {'status': status}})
    return result.modified_count > 0

def delete_debt(debt_id, user_id):
    debts = get_collection('debts')
    result = debts.delete_one({'_id': ObjectId(debt_id), 'user_id': user_id})
    return result.deleted_count > 0

def get_advanced_debt_stats(user_id):
    debts = get_collection('debts')
    
    pipeline = [
        {'$match': {'user_id': user_id, 'status': 'pending'}}, 
        {'$facet': {
            'totals': [
                {'$group': {
                    '_id': '$type',
                    'total_amount': {'$sum': '$amount'}
                }}
            ],
            'top_debtors': [
                {'$match': {'type': 'owed'}},
                {'$group': {'_id': '$person', 'amount_owed': {'$sum': '$amount'}}},
                {'$sort': {'amount_owed': -1}},
                {'$limit': 3}
            ],
            'top_creditors': [
                {'$match': {'type': 'owe'}},
                {'$group': {'_id': '$person', 'amount_owed': {'$sum': '$amount'}}},
                {'$sort': {'amount_owed': -1}},
                {'$limit': 3}
            ]
        }}
    ]
    
    results = list(debts.aggregate(pipeline))[0]
    
    stats = {
        'total_owed': 0.0,
        'total_owed_to_me': 0.0,
        'top_debtors': [{'person': r['_id'], 'amount': r['amount_owed']} for r in results['top_debtors']],
        'top_creditors': [{'person': r['_id'], 'amount': r['amount_owed']} for r in results['top_creditors']],
    }
    
    for r in results['totals']:
        if r['_id'] == 'owe':
            stats['total_owed'] = r['total_amount']
        elif r['_id'] == 'owed':
            stats['total_owed_to_me'] = r['total_amount']
            
    stats['net_debt'] = stats['total_owed'] - stats['total_owed_to_me']
    
    return stats    

# -----------------------------
# Goal Operations
# -----------------------------
def create_goal(user_id, goal_name, target_amount, category='', deadline=None):
    goals = get_collection('goals')
    goal = {
        'user_id': user_id,
        'goalName': goal_name,
        'targetAmount': float(target_amount),
        'currentAmount': 0.0,
        'category': category,
        'deadline': deadline,
        'created_at': datetime.now()
    }
    result = goals.insert_one(goal)
    goal['_id'] = str(result.inserted_id)
    return goal

def get_user_goals(user_id):
    goals = get_collection('goals')
    cursor = goals.find({'user_id': user_id}).sort('created_at', -1)
    return [{**doc, '_id': str(doc['_id'])} for doc in cursor]

def update_goal_progress(goal_id, user_id, contribution, new_current_amount, current_savings):
    goals = get_collection('goals')
    
    goal_update_result = goals.update_one(
        {'_id': ObjectId(goal_id), 'user_id': user_id}, 
        {'$set': {'currentAmount': float(new_current_amount)}}
    )
    
    # 2. Update the User's Overall Savings total for historical tracking
    # We update historical fields only. The cash balance transfer is now handled by logging a transaction (in views.py).
    update_user_balance(user_id, savings=current_savings)

    return goal_update_result.modified_count > 0

def delete_goal(goal_id, user_id):
    goals = get_collection('goals')
    result = goals.delete_one({'_id': ObjectId(goal_id), 'user_id': user_id})
    return result.deleted_count > 0

# -----------------------------
# News Operations 
# -----------------------------
def get_news(limit=10):
    news = get_collection('news')
    cursor = news.find().sort('date', -1).limit(limit)
    return [{**doc, '_id': str(doc['_id'])} for doc in cursor]

def create_news(title, content, date=None):
    news = get_collection('news')
    article = {
        'title': title,
        'content': content,
        'date': date if date else datetime.now()
    }
    result = news.insert_one(article)
    article['_id'] = str(result.inserted_id)
    return article


def get_category_summary(transactions):
    summary = defaultdict(float)
    for t in transactions:
        if t['type'] == 'expense':
            category = t.get('classification', 'Other')
            summary[category] += float(t.get('amount', 0.0))
    labels = list(summary.keys())
    data = [summary[label] for label in labels]
    return {'labels': labels, 'data': data}
