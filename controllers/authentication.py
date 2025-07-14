from app import app 
from models import User,db
from controllers.rbac import user_required
from werkzeug.security import check_password_hash , generate_password_hash 
from flask import render_template , request, redirect , url_for, flash , session 



@app.route('/',methods=['GET','POST'])
def home():
    return render_template('index.html')



@app.route('/login', methods=['GET', 'POST'])
def login():
   
    
    if "id" in session and "role" in session:
        flash('You are already logged in.', 'info')
        if session.get("role") == "admin":
            return redirect(url_for('admin_dashboard'))
        elif session.get("role") == "user":
            return redirect(url_for('user_dashboard')) 
        else:
            return redirect(url_for('index'))

    if request.method == 'POST':
        username_or_email = request.form.get('username') # Assuming 'username' field can also take email
        password = request.form.get('password')
        remember = request.form.get('remember_me') == 'on' # Check if 'remember me' checkbox was checked

        user_found = None
        user_role = None

        
        user = User.query.filter_by(username=username_or_email).first()
        if not user:
            # If not found by username, try finding by email
            user = User.query.filter_by(email=username_or_email).first()

        if user and user.check_password(password):
            user_found = user
            # Determine role based on the is_admin flag
            user_role = 'admin' if user.is_admin else 'user'

        if user_found:
            # Manually store user ID and role in Flask's session
            session['id'] = user_found.id
            session['role'] = user_role
            session.permanent = remember 

            flash(f'Logged in successfully as {user_role.capitalize()}!', 'success')

            # Redirect based on role or 'next' parameter
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            elif user_role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user_role == 'user':
                return redirect(url_for('user_dashboard')) 
            else:
                return redirect(url_for('index')) # Default redirect

        # If no user or admin credentials matched
        flash('Invalid username or password. Please try again.', 'danger') 

    # For GET requests or failed POST requests, render the login form
    return render_template('login.html')




@app.route('/register', methods=['GET', 'POST'])
def register():
   
 
    if session.get('id'):
        flash('You are already logged in.', 'info')
       
        if session.get("role") == "admin": 
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('user_dashboard'))


    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        full_name = request.form.get('full_name')
        pin_code = request.form.get('pin_code')
        password = request.form.get('password')

        if not username or not email or not password:
            flash('Username, Email, and Password are required.','warning')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long.')
            return render_template('register.html')

        
        existing_user_by_username = User.query.filter_by(username=username).first()
        if existing_user_by_username:
            flash('Username already taken. Please choose a different one.')
            return render_template('register.html')

        
        existing_user_by_email = User.query.filter_by(email=email).first()
        if existing_user_by_email:
            flash('Email already registered. Please use a different email or login.')
            return render_template('register.html')

        if pin_code and User.query.filter_by(pin_code=pin_code).first():
            flash('Pin code already registered. Please use a different one.')
            return render_template('register.html')


        new_user = User(
            username=username,
            email=email,
            full_name=full_name if full_name else None,
            pin_code=pin_code if pin_code else None,
            is_admin=False 
        )
        new_user.set_password(password) # Hash the password

        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Registration successful! You can now log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            flash(f'An unexpected error occurred during registration: {e}')
            # Log the full exception for debugging
            print(f"Error during user registration: {e}")
            return render_template('register.html')

    # For GET requests, render the registration form
    return render_template('register.html')



@app.route('/logout', methods=["POST"])
@user_required
def logout():
    if "id" in session:
        session.pop("id")
    if "role" in session:
        session.pop("role")

    return redirect(url_for("login"))


@app.route('/edit_profile',methods=['GET','POST'])
def edit_profile():
    if 'id' not in session:
        flash("you must be logged in to access this page .",'warning')
        return redirect('/login')
    current_user_id = session['id']
    user = User.query.get(current_user_id)

    if not user:
        flash("user not found.","danger")
        return redirect('/login')
    if request.method == 'POST':
       new_name = request.form.get('full_name')
       new_email = request.form.get('email')
       new_password = request.form.get('password')

       user.full_name = new_name
       user.email = new_email

       if new_password:
           user.set_password(new_password)

       try:
           db.session.commit()
           flash("Profile updated successfully.","success")
       except Exception as e:
           db.session.rollback()
           flash(f"Error updating profile: {str(e)}","danger")
       return redirect('/admin_dashboard' if user.is_admin else '/user_dashboard')
    
    return render_template('edit_profile.html',user=user)
           