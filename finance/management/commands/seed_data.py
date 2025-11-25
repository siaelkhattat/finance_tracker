"""
Management command to seed sample data
"""
from django.core.management.base import BaseCommand
from finance.db import create_news, get_collection
from datetime import datetime, timedelta


class Command(BaseCommand):
    help = 'Seed sample news data'

    def handle(self, *args, **options):
        news = get_collection('news')
        
        # Check if news already exists
        if news.count_documents({}) > 0:
            self.stdout.write(self.style.WARNING('News data already exists. Skipping...'))
            return
        
        sample_news = [
            {
                'title': '5 Smart Money Habits to Build Wealth in 2024',
                'content': 'Building wealth requires discipline and smart financial decisions. Start by creating a budget, automating your savings, investing early, avoiding debt, and continuously educating yourself about personal finance.',
                'date': datetime.now() - timedelta(days=1)
            },
            {
                'title': 'Understanding Compound Interest: Your Best Friend',
                'content': 'Compound interest is the eighth wonder of the world. The earlier you start investing, the more time your money has to grow. Even small amounts invested regularly can grow significantly over time.',
                'date': datetime.now() - timedelta(days=2)
            },
            {
                'title': 'Emergency Fund: Why You Need 6 Months of Expenses',
                'content': 'An emergency fund provides financial security and peace of mind. Aim to save at least 6 months of living expenses in a high-yield savings account. This fund should be easily accessible but separate from your regular checking account.',
                'date': datetime.now() - timedelta(days=3)
            },
            {
                'title': 'Debt Management Strategies That Actually Work',
                'content': 'Effective debt management involves prioritizing high-interest debt, making more than minimum payments, and considering debt consolidation. The snowball and avalanche methods are popular strategies for paying off debt systematically.',
                'date': datetime.now() - timedelta(days=4)
            },
            {
                'title': 'Investment Basics: Stocks, Bonds, and Mutual Funds',
                'content': 'Understanding different investment vehicles is crucial for building a diversified portfolio. Stocks offer growth potential, bonds provide stability, and mutual funds offer diversification. Consider your risk tolerance and investment timeline.',
                'date': datetime.now() - timedelta(days=5)
            },
        ]
        
        for article in sample_news:
            create_news(article['title'], article['content'], article['date'])
        
        self.stdout.write(self.style.SUCCESS(f'Successfully seeded {len(sample_news)} news articles'))

