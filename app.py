from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from datetime import datetime
import enum

app = Flask(__name__)
CORS(app)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///splitmint.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)

# --- MODELS ---

# Association for group members
group_members = db.Table('group_members',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('group_id', db.Integer, db.ForeignKey('group.id'), primary_key=True)
)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(60), nullable=False)

class Group(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    members = db.relationship('User', secondary=group_members, lazy='subquery',
        backref=db.backref('groups', lazy=True))

class SplitType(enum.Enum):
    EQUAL = "EQUAL"
    EXACT = "EXACT"
    PERCENT = "PERCENT"

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    payer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)
    split_type = db.Column(db.Enum(SplitType), nullable=False)
    splits = db.relationship('ExpenseSplit', backref='expense', lazy=True)

class ExpenseSplit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    expense_id = db.Column(db.Integer, db.ForeignKey('expense.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount_owed = db.Column(db.Float, nullable=False)

# --- LOGIC ---

def calculate_group_balances(group_id):
    expenses = Expense.query.filter_by(group_id=group_id).all()
    balances = {}
    for expense in expenses:
        payer = expense.payer_id
        balances[payer] = balances.get(payer, 0) + expense.amount
        for split in expense.splits:
            debtor = split.user_id
            balances[debtor] = balances.get(debtor, 0) - split.amount_owed
    return balances

def simplify_debts(balances):
    debtors = []
    creditors = []
    for user_id, amount in balances.items():
        if amount < -0.01: debtors.append({'user_id': user_id, 'amount': amount})
        elif amount > 0.01: creditors.append({'user_id': user_id, 'amount': amount})
    
    debtors.sort(key=lambda x: x['amount'])
    creditors.sort(key=lambda x: x['amount'], reverse=True)
    
    settlements = []
    i, j = 0, 0
    while i < len(debtors) and j < len(creditors):
        debtor = debtors[i]
        creditor = creditors[j]
        amount = min(abs(debtor['amount']), creditor['amount'])
        settlements.append({'from': debtor['user_id'], 'to': creditor['user_id'], 'amount': round(amount, 2)})
        debtor['amount'] += amount
        creditor['amount'] -= amount
        if abs(debtor['amount']) < 0.01: i += 1
        if creditor['amount'] < 0.01: j += 1
    return settlements

# --- ROUTES ---

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    hashed_pw = bcrypt.generate_password_hash(data['password']).decode('utf-8')
    new_user = User(name=data['name'], email=data['email'], password=hashed_pw)
    db.session.add(new_user)
    db.session.commit()
    return jsonify({"message": "User created", "user_id": new_user.id})

@app.route('/api/groups', methods=['POST'])
def create_group():
    data = request.json
    new_group = Group(name=data['name'])
    member_ids = data.get('members', [])
    for m_id in member_ids:
        user = User.query.get(m_id)
        if user: new_group.members.append(user)
    db.session.add(new_group)
    db.session.commit()
    return jsonify({"message": "Group created", "group_id": new_group.id})

@app.route('/api/expenses', methods=['POST'])
def add_expense():
    data = request.json
    amount = float(data['amount'])
    split_type = data['split_type']
    involved_users = data['splits']
    
    new_expense = Expense(description=data['description'], amount=amount, payer_id=data['payer_id'], group_id=data['group_id'], split_type=SplitType[split_type])
    db.session.add(new_expense)
    db.session.flush()

    if split_type == "EQUAL":
        share = amount / len(involved_users)
        for item in involved_users:
            db.session.add(ExpenseSplit(expense_id=new_expense.id, user_id=item['user_id'], amount_owed=share))
    elif split_type == "EXACT":
        for item in involved_users:
            db.session.add(ExpenseSplit(expense_id=new_expense.id, user_id=item['user_id'], amount_owed=item['amount']))
    elif split_type == "PERCENT":
        for item in involved_users:
            share = (amount * item['percent']) / 100
            db.session.add(ExpenseSplit(expense_id=new_expense.id, user_id=item['user_id'], amount_owed=share))
            
    db.session.commit()
    return jsonify({"message": "Expense added"})

@app.route('/api/groups/<int:group_id>/balance', methods=['GET'])
def get_group_balance(group_id):
    balances = calculate_group_balances(group_id)
    settlements = simplify_debts(balances)
    return jsonify({"net_balances": balances, "settlements": settlements})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5001)