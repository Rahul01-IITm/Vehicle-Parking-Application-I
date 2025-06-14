from app import app
from flask import render_template,request,redirect, url_for, flash, session
from controllers.rbac import  user_required,adminlogin_required
from models import db, ParkingLot, ParkingSpot, Reservation
import datetime



@app.route('/admin_dashboard')
@adminlogin_required
def admin_dashboard():
    
    try:
        
        parking_lots_from_db = ParkingLot.query.order_by(ParkingLot.name).all()

        # It's more efficient to process the data here in Python than in the template.
        # We will loop through each lot and add the spot counts to the object.
        for lot in parking_lots_from_db:
            # For each lot, count the number of spots that are NOT available (occupied).
            # We query the ParkingSpot table, filtering by the current lot's ID and
            # the 'is_available' status.
            occupied_count = db.session.query(ParkingSpot).filter(
                ParkingSpot.parking_lot_id == lot.id,
                ParkingSpot.is_available == False
            ).count()

            # Attach the calculated counts directly to the lot object.
            # This makes it very easy to access in the Jinja2 template (e.g., lot.occupied_spots).
            lot.occupied_spots = occupied_count
            lot.available_spots = lot.capacity - occupied_count

        current_year = datetime.datetime.now().year    

        
        return render_template('admin_templates/admin_dashboard.html', parking_lots=parking_lots_from_db,current_year=current_year)

    except Exception as e:
        # If any database error or other exception occurs, show an error message.
        flash('An error occurred while loading the dashboard. Please try again later.', 'danger')
        # Log the error for debugging purposes.
        print(f"Error loading admin dashboard: {e}")
        # Render the template with an empty list to avoid crashing the page.
        return render_template('admin_templates/admin_dashboard.html', parking_lots=[])
    


@app.route('/delete_parking_lot/<int:lot_id>', methods=['POST'])
@adminlogin_required
def delete_parking_lot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)

    try:
        db.session.delete(lot)
        db.session.commit()
        flash(f"Parking lot'{lot.name}' deleted successfully.", "success")
    except Exception as e:
        db.session.rollback()    
        flash(f"Error deleting parking lot: {str(e)}" )
    
    return redirect(url_for('admin_dashboard'))

    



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
    return render_template('user_templates/user_dashboard.html')