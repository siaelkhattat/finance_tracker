# Finance Tracker App

A comprehensive web-based finance tracking application built with Django and MongoDB. Track income, expenses, debts, savings goals, and stay updated with financial news.

## Features

### Core Functionality
- **Authentication & Role Selection**: Login/signup with Student or Employee role selection
- **Dashboard**: Overview of balance, income, savings, expenses, and debt summary
- **Money Flow Visualization**: Interactive line chart showing income and expenses over time
- **Expenses Management**: Add, edit, delete expenses with category-wise breakdown and pie chart
- **Debt Tracking**: Track debts you owe and debts owed to you with status management
- **Savings Goals**: Create and track savings goals with progress bars
- **Financial News**: View finance-related articles and updates

### User Modes
- **Student Mode**: Simplified interface focused on daily expenses, allowance, and saving goals
- **Employee Mode**: Full features including salary input, monthly summaries, debts, and savings goals

## Technology Stack

- **Backend**: Django 4.2.7
- **Database**: MongoDB (via PyMongo)
- **Frontend**: HTML, CSS, JavaScript
- **Charts**: Chart.js 4.4.0
- **Icons**: Font Awesome 6.4.0

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- MongoDB installed and running
- pip (Python package manager)

### Step 1: Clone/Download the Project
```bash
cd tracker_v3
```

### Step 2: Create Virtual Environment (Recommended)
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure MongoDB
Ensure MongoDB is running on your system:
```bash
# Check if MongoDB is running
mongosh  # or mongo (depending on your MongoDB version)

# MongoDB should be running on localhost:27017 by default
```

The app is configured to connect to:
- Host: `localhost`
- Port: `27017`
- Database: `finance_tracker`

You can modify these settings in `tracker/settings.py` under `MONGODB_SETTINGS`.

### Step 5: Run Database Migrations
```bash
python manage.py migrate
```

This sets up Django's session management (required for authentication).

### Step 6: Seed Sample Data (Optional)
```bash
python manage.py seed_data
```

This will add sample financial news articles to the database.

### Step 7: Run the Development Server
```bash
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`

## Usage

### Creating an Account
1. Navigate to the signup page
2. Enter a username and password (minimum 6 characters)
3. Select your role: Student or Employee
4. Click "Create Account"

### Adding Transactions
1. Go to the Expenses page
2. Fill in the transaction form:
   - Type: Income or Expense
   - Category: Select from available categories
   - Amount: Enter the amount
   - Description: Optional description
3. Click "Add"

### Tracking Debts
1. Go to the Debts page
2. Add a debt by selecting:
   - Type: "I Owe" or "Owed to Me"
   - Person: Name of the person
   - Amount: Debt amount
3. Mark debts as paid when settled

### Setting Savings Goals
1. Go to the Goals page
2. Add a new goal:
   - Goal Name: e.g., "New PC"
   - Target Amount: Your savings target
   - Category: Optional category
   - Deadline: Optional deadline
3. Update progress as you save money

## Project Structure

```
tracker_v3/
├── finance/                 # Main application
│   ├── management/         # Management commands
│   ├── templatetags/       # Custom template filters
│   ├── templates/          # HTML templates
│   ├── db.py              # MongoDB utilities
│   ├── views.py           # View functions
│   └── urls.py            # URL routing
├── tracker/               # Django project settings
│   ├── settings.py        # Configuration
│   └── urls.py            # Main URL config
├── static/                # Static files
│   ├── css/               # Stylesheets
│   └── js/                # JavaScript files
├── manage.py              # Django management script
└── requirements.txt       # Python dependencies
```

## MongoDB Collections

The application uses the following MongoDB collections:

- **users**: User accounts with role, balance, income, savings, expenses
- **transactions**: Income and expense records
- **debts**: Debt tracking (owed/owe)
- **goals**: Savings goals with progress tracking
- **news**: Financial news articles

## Features in Detail

### Dashboard
- Real-time balance calculation
- Income and expense summaries
- Savings goals progress
- Interactive money flow chart (last 30 days)
- Debt overview

### Expenses Page
- Add income and expense transactions
- Category-wise breakdown with pie chart
- Transaction history with filtering
- Delete transactions

### Debts Page
- Track debts you owe
- Track debts owed to you
- Mark debts as paid
- View debt summaries

### Goals Page
- Create savings goals
- Update progress
- Visual progress bars
- Set deadlines

### News Page
- View financial news articles
- Stay updated with finance tips

## Customization

### Adding New Categories
Edit the `categories` list in `finance/views.py` in the `expenses_view` function.

### Changing MongoDB Connection
Modify `MONGODB_SETTINGS` in `tracker/settings.py`.

### Styling
All styles are in `static/css/style.css`. The design uses CSS variables for easy theming.

## Security Notes

- Passwords are hashed using bcrypt
- Session-based authentication
- CSRF protection enabled
- Input validation on all forms

## Troubleshooting

### MongoDB Connection Error
- Ensure MongoDB is running: `mongosh` or check MongoDB service
- Verify connection settings in `settings.py`
- Check firewall settings if using remote MongoDB

### Static Files Not Loading
- Run `python manage.py collectstatic` (if using production)
- Ensure `STATIC_URL` and `STATICFILES_DIRS` are correctly configured

### Template Errors
- Ensure all template files are in `finance/templates/finance/`
- Check that `finance` app is in `INSTALLED_APPS`

## Development

### Running Tests
```bash
python manage.py test
```

### Creating Superuser (for Django admin)
```bash
python manage.py createsuperuser
```

## License

This project is open source and available for educational purposes.

## Support

For issues or questions, please check the code comments or refer to Django and MongoDB documentation.

---

**Built with ❤️ using Django and MongoDB**

