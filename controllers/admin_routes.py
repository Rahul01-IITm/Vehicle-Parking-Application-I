from app import app
from flask import render_template,request,redirect, url_for, flash, session
from controllers.rbac import  user_required,adminlogin_required
from models import db, ParkingLot, ParkingSpot, Reservation
import datetime



@app.route('/admin_dashboard')
@adminlogin_required
def admin_dashboard():
    try:
        # Fetch all parking lots with their spots (assuming relationship is set up)
        parking_lots_from_db = ParkingLot.query.order_by(ParkingLot.id).all()

        # Format data for Jinja2 template
        parking_lots = []
        for lot in parking_lots_from_db:
            lot_data = {
                'name': lot.name,
                'spots': [
                    {
                        'spot_number': spot.spot_number,
                        'is_available': spot.is_available
                    } for spot in lot.spots  # assumes .spots is a relationship
                ]
            }
            parking_lots.append(lot_data)

        return render_template('admin_templates/admin_dashboard.html', parking_lots=parking_lots_from_db)

    except Exception as e:
        app.logger.error(f"Error loading admin dashboard: {e}")
        flash('An error occurred while loading the dashboard. Please try again later.')
        return render_template('admin_templates/admin_dashboard.html', parking_lots=[])





@app.route('/add_parkinglot', methods=['GET', 'POST'])
@adminlogin_required 
def add_parkinglot():
 
    if request.method == 'POST':
        # Get data from the form
        name = request.form['name']
        address = request.form['address']
        city = request.form['city']
        state = request.form.get('state') # .get() for optional fields
        zip_code = request.form.get('zip_code')
        capacity = int(request.form['capacity'])
        price = float(request.form['price'])
        

        

        # Basic validation (add more robust validation as needed)
        if not name or not address or not city or capacity < 0 or price < 0:
            flash('Please fill in all required fields and ensure values are valid.', 'danger')
            return redirect(url_for('add_parkinglot'))

        # Check for unique name
        if ParkingLot.query.filter_by(name=name).first():
            flash('A parking lot with this name already exists.', 'danger')
            return redirect(url_for('add_parkinglot'))

        try:
            # Create a new ParkingLot object
            new_lot = ParkingLot(
                name=name,
                address=address,
                city=city,
                state=state,
                zip_code=zip_code,
                capacity=capacity,
                price=price,
                
            )
            db.session.add(new_lot)
            db.session.commit()

            spot_list = []
            for i in range(1, capacity + 1):
                spot = ParkingSpot(
                    spot_number=f"Spot-{i}",
                    parking_lot_id=new_lot.id,
                    spot_type='Regular',
                    is_available=True
                )
                spot_list.append(spot)

            db.session.bulk_save_objects(spot_list)
            db.session.commit()
            flash(f'Parking Lot "{name}" added successfully!', 'success')
            return redirect(url_for('admin_dashboard')) # Redirect to admin dashboard after success

        except Exception as e:
            db.session.rollback() # Rollback changes on error
            flash(f'An error occurred while adding the parking lot: {e}', 'danger')
            print(f"Error adding parking lot: {e}")
            # You might want to re-render the form with existing data here
            return redirect(url_for('add_parkinglot'))

    # For GET requests, simply render the form
    return render_template('admin_templates/add_parkinglot.html')


@app.route('/edit_parkinglot/<int:lot_id>', methods=['GET', 'POST'])
@adminlogin_required
def edit_parkinglot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)

    if request.method == 'POST':
        try:
            lot.name = request.form['name']
            lot.address = request.form['address']
            lot.city = request.form['city']
            lot.state = request.form.get('state')
            lot.zip_code = request.form.get('zip_code')
            lot.capacity = int(request.form['capacity'])
            lot.price = float(request.form['price'])

        
            db.session.commit()
            flash('Parking lot updated successfully!', 'success')
            return redirect(url_for('admin_dashboard'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating lot: {e}', 'danger')

    return render_template('admin_templates/edit_parkinglot.html', lot=lot)




@app.route('/delete_parkinglot/<int:lot_id>', methods=['POST'])
@adminlogin_required
def delete_parkinglot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)

    try:
        db.session.delete(lot)
        db.session.commit()
        flash(f"Parking lot'{lot.name}' deleted successfully.", "success")
    except Exception as e:
        db.session.rollback()    
        flash(f"Error deleting parking lot: {str(e)}" )
    
    return redirect(url_for('admin_dashboard'))


    

@app.route('/user_dashboard')
def user_dashboard():
    return render_template('user_templates/user_dashboard.html')
