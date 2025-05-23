from app import app
from models import Admin,User,db
from controllers.rbac import user_required, adminlogin_required
from werkzeug.security import check_password_hash , generate_password_hash
from flask import render_template , request, redirect , url_for, flash , session






@app.route('/login', methods=['GET', 'POST'])
def login():
    
    # If the user is already logged in based on session, redirect them
    if "id" in session and "role" in session:
        flash('You are already logged in.', 'info')
        if session.get("role") == "admin":
            return redirect(url_for('admin_dashboard'))
        elif session.get("role") == "user":
            return redirect(url_for('user_dashboard')) # Or your general user dashboard
        else:
            return redirect(url_for('index')) # Fallback for unknown role

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember_me') == 'on' # Check if 'remember me' checkbox was checked

        user_found = None
        user_role = None

        # --- Attempt to authenticate as a regular User ---
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            user_found = user
            user_role = 'user' # Lowercase for consistency with your 'role' check

        # --- If not a regular User, attempt to authenticate as an Admin ---
        if not user_found: # Only check admin if not found in User
            admin = Admin.query.filter_by(username=username).first()
            if admin and admin.check_password(password):
                user_found = admin
                user_role = 'admin' # Lowercase for consistency

        if user_found:
            # Manually store user ID and role in Flask's session
            session['id'] = user_found.id
            session['role'] = user_role
            session.permanent = remember # Make session permanent if 'remember me' is checked

            flash(f'Logged in successfully as {user_role.capitalize()}!', 'success')

            # Redirect based on role or 'next' parameter
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            elif user_role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user_role == 'user':
                return redirect(url_for('user_dashboard')) # Or your general user dashboard
            else:
                return redirect(url_for('index')) # Default redirect

        # If neither user nor admin credentials matched
        flash('Invalid username or password. Please try again.', 'danger')

    # For GET requests or failed POST requests, render the login form
    return render_template('login.html')
