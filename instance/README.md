# SplitMint - Expense Sharing Application

A full-stack expense sharing application built for the Karbon Business SDE Internship assignment. It allows users to manage groups, add expenses with various split types (Equal, Exact, Percentage), and automatically calculates simplified debt settlements.

## 🚀 Tech Stack
- **Frontend:** React.js, CSS3
- **Backend:** Python (Flask), SQLAlchemy
- **Database:** SQLite
- **Algorithm:** Greedy algorithm for debt simplification

## 🛠 Features
- **User System:** Mock authentication flow.
- **Group Management:** Create and manage expense groups.
- **Smart Splits:** Support for Equal, Exact Amount, and Percentage splits.
- **Balance Engine:** Automatically calculates "who owes whom" and minimizes transactions.
- **Visual Dashboard:** Real-time updates of net balances and settlements.

## ⚙️ How to Run Locally

### 1. Start the Backend (Brain)
Open a terminal in the root folder:
```bash
pip3 install flask flask-sqlalchemy flask-cors flask-bcrypt
python3 app.py