from flask import Blueprint, render_template, request, redirect, url_for, session
import sqlite3

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/signup_page')
def signup_page():
    return render_template('signup.html')

@auth_bp.route('/api/signup', methods=['POST'])
def signup():
    # Use .get() to avoid errors if a field is missing
    fname = request.form.get('fname')
    lname = request.form.get('lname')
    email = request.form.get('email')
    phone = request.form.get('phone')
    username = request.form.get('username')
    password = request.form.get('password')

    # DEBUG: See what is actually being sent from the form
    print(f"DEBUG SIGNUP: Received {username} / {password}")

    try:
        with sqlite3.connect('database.db') as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (fname, lname, email, phone, username, password) 
                VALUES (?, ?, ?, ?, ?, ?)
            """, (fname, lname, email, phone, username, password))
            conn.commit()  # MANDATORY: This pushes the data into the file
            print(f"DEBUG SIGNUP: Successfully saved {username} to database.")
        
        # After signup, send them to login page
        return redirect(url_for('index')) 
    except Exception as e:
        print(f"DEBUG SIGNUP ERROR: {e}")
        return f"Error: {e}"

@auth_bp.route('/api/login', methods=['POST'])
def login():
    # 1. Capture the data
    user_input = request.form.get('username')
    pass_input = request.form.get('password')
    
    # 2. DEBUG PRINT (Check your terminal after clicking login)
    print(f"DEBUG: Trying to login with Username: '{user_input}' and Password: '{pass_input}'")

    with sqlite3.connect('database.db') as conn:
        cursor = conn.execute("SELECT * FROM users WHERE username = ? AND password = ?", 
                            (user_input, pass_input))
        user = cursor.fetchone()
    
    if user:
        print("DEBUG: User found in database!")
        session['user'] = user_input
        return redirect(url_for('dashboard_view'))
    else:
        # 3. Check if the user even exists at all
        with sqlite3.connect('database.db') as conn:
            check = conn.execute("SELECT * FROM users WHERE username = ?", (user_input,)).fetchone()
            if check:
                print(f"DEBUG: User '{user_input}' exists, but the password was WRONG.")
            else:
                print(f"DEBUG: User '{user_input}' does not exist in the database.")
        
        return "Invalid Credentials", 401