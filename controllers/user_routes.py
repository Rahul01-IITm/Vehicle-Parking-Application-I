from app import app
from flask import render_template,request,redirect, url_for, flash, session
from controllers.rbac import  user_required
from models import db, ParkingLot, ParkingSpot, Reservation, User
from sqlalchemy import or_
from datetime import datetime, timezone





@app.route('/user_dashboard', methods=['GET','POST'])
@user_required
def user_dashboard():
    user_id = session.get('id')

    # Get user's reservation history (latest first)
    parking_history = (
        db.session.query(Reservation)
        .join(ParkingSpot)
        .join(ParkingLot)
        .filter(Reservation.user_id == user_id)
        .order_by(Reservation.start_time.desc())
        .all()
    )

    # Get search query if any
    search_query = request.args.get('search', '').strip()

    filtered_lots = []
    if search_query:
        filtered_lots = (
            db.session.query(ParkingLot)
            .filter(
                or_(
                    ParkingLot.name.ilike(f"%{search_query}%"),
                    ParkingLot.address.ilike(f"%{search_query}%"),
                    ParkingLot.zip_code.ilike(f"%{search_query}%"),
                    ParkingLot.city.ilike(f"%{search_query}%")
                )
            )
            .all()
        )

        # Add available_spots attribute to each lot
        for lot in filtered_lots:
            available_spots = ParkingSpot.query.filter_by(parking_lot_id=lot.id, is_available=True).count()
            lot.available_spots = available_spots

    return render_template(
        'user_templates/user_dashboard.html',
        parking_history=parking_history,
        filtered_lots=filtered_lots,
        search_query=search_query,
        current_year=datetime.now().year

    )




@app.route('/book_spot/<int:lot_id>', methods=['GET', 'POST'])
@user_required
def book_spot(lot_id):
    user_id = session.get('id')
    lot = ParkingLot.query.get_or_404(lot_id)

    # Get the first available spot
    spot = ParkingSpot.query.filter_by(parking_lot_id=lot_id, is_available=True).first()
    if not spot:
        flash('No available spots in this lot.', 'danger')
        return redirect(url_for('user_dashboard'))

    if request.method == 'POST':
        vehicle_no = request.form.get('vehicle_no')

       
        now = datetime.now(timezone.utc)
        reservation = Reservation(
            user_id=user_id,
            parking_spot_id=spot.id,
            vehicle_no=vehicle_no,
            start_time=now,
            end_time=now,  # keep start and end same if you're not handling duration yet
            status='Confirmed'
        )
        spot.is_available = False
        db.session.add(reservation)
        db.session.commit()

        flash('Spot booked successfully!', 'success')
        return redirect(url_for('user_dashboard'))

    return render_template(
        'user_templates/book_spot.html',
        spot_id=spot.id,
        lot_id=lot.id,
        user_id=user_id
    )


