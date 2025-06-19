from app import app
from flask import render_template,request,redirect, url_for, flash, session
from controllers.rbac import  user_required,adminlogin_required
from models import db, ParkingLot, ParkingSpot, Reservation
from datetime import datetime





# @app.route('/user_dashboard') 

# def user_dashboard():
  
#     try:
        
#         current_user_id = session.get('user_id')

#         if not current_user_id:
#             # This case might be handled by userlogin_required, but a double-check is fine.
#             flash('User not identified. Please log in again.', 'danger')
#             return redirect(url_for('login')) # Redirect to your login endpoint

#         # Fetch parking history specific to the logged-in user from the database.
#         # This assumes a 'UserParking' model exists with a 'user_id' foreign key.
#         # Order by entry time to get recent history first.
#         # Replace 'db.session.query(...)' with your actual ORM query.
#         recent_reservations = db.session.query(Reservation).filter_by(
#             user_id=current_user_id
#         ).order_by(
#             Reservation.entry_time.desc() # Assuming an 'entry_time' column
#         ).limit(10).all() # Limit to, say, the 10 most recent entries

#         # current_year is provided by the context processor, so no need to pass it explicitly here.
#         return render_template('user_templates/user_dashboard.html',parking_history=recent_reservations)

#     except Exception as e:
#         # If any database error or other exception occurs, show an error message.
#         flash('An error occurred while loading your dashboard. Please try again later.', 'danger')
#         # Log the error for debugging purposes.
#         print(f"Error loading user dashboard: {e}")
#         # Render the template with an empty list to avoid crashing the page.
#         return render_template('user_templates/user_dashboard.html', parking_history=[])


@app.route('/user_dashboard')
def user_dashboard():
    return render_template('user_templates/user_dashboard.html', current_year=datetime.now().year)