from app import app
from flask import render_template,request,redirect, url_for, flash, session
from controllers.rbac import  user_required
from models import db, ParkingLot, ParkingSpot, Reservation,User
from sqlalchemy import or_, func
from zoneinfo import ZoneInfo
from datetime import datetime, timezone


IST = ZoneInfo("Asia/Kolkata") 




@app.route('/user_dashboard', methods=['GET','POST'])
@user_required
def user_dashboard():
    user_id = session.get('id')
    current_user=User.query.get(user_id)

    # user's reservation history 
    parking_history = (
        db.session.query(Reservation)
        .join(ParkingSpot)
        .join(ParkingLot)
        .filter(Reservation.user_id == user_id)
        .order_by(Reservation.start_time.desc())
        .all()
    )

    for reservation in parking_history:

        start_time_from_db = reservation.start_time

        if start_time_from_db.tzinfo is None:
            start_time_utc = start_time_from_db.replace(tzinfo=timezone.utc)
        else:
            start_time_utc = start_time_from_db

        reservation.start_time_ist = start_time_utc.astimezone(IST)

        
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
                    ParkingLot.city.ilike(f"%{search_query}%"),
                    ParkingLot.state.ilike(f"%{search_query}%")
                )
            )
            .all()
        )

        # Adding available_spots attribute to each lot
        for lot in filtered_lots:
            available_spots = ParkingSpot.query.filter_by(parking_lot_id=lot.id, is_available=True).count()
            lot.available_spots = available_spots
        if not filtered_lots:
            flash(f'No parking lots found for "{search_query}".Please try a different location.','warning')

    available_lots = (
        db.session.query(ParkingLot)
        .join(ParkingSpot)
        .filter(ParkingSpot.is_available == True)
        .distinct()
        .all()
    )

    return render_template(
        'user_templates/user_dashboard.html',
        current_user=current_user,
        parking_history=parking_history,
        filtered_lots=filtered_lots,
        search_query=search_query,
        available_lots=available_lots,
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
        now = datetime.now(timezone.utc)
        reservation = Reservation(
            user_id=user_id,
            parking_spot_id=spot.id,
            vehicle_no=request.form['vehicle_no'],
            start_time=now,
            end_time=now,  #placeholder , updated on release              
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
        user_id=user_id,current_year=datetime.now().year
    )


@app.route('/release/<int:reservation_id>', methods=['GET', 'POST'])
@user_required
def release_spot(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)

    
    start_time_from_db = reservation.start_time
    if start_time_from_db.tzinfo is None:
        start_time_utc = start_time_from_db.replace(tzinfo=timezone.utc)
    else:
        start_time_utc = start_time_from_db
    
    
    now_utc = datetime.now(timezone.utc)
    release_time_utc = now_utc

    duration = release_time_utc - start_time_utc   
    
    duration_in_hours = duration.total_seconds() / 3600

    rate = float(reservation.parking_spot.parking_lot.price)
    total_cost = round(duration_in_hours * rate, 2)


    if request.method == 'POST':

        reservation.end_time = now_utc      
        reservation.parking_spot.is_available = True        
        reservation.status = "Completed"
        reservation.total_cost = total_cost   
    
        db.session.commit()
        flash("Spot successfully released.", "success")
        return redirect(url_for('user_dashboard'))    
    
    

    release_time_ist = release_time_utc.astimezone(IST)
    start_time_ist = start_time_utc.astimezone(IST)

    return render_template(
        'user_templates/release_spot.html',
        reservation=reservation,
        release_time=release_time_ist,
        start_time=start_time_ist,
        total_cost=total_cost,current_year=datetime.now().year
    )



@app.route("/user_summary")
@user_required
def user_summary():
    user_id = session.get('id')

    usage_data = (
        db.session.query(ParkingLot.name, func.count(Reservation.id))
        .join(ParkingSpot, Reservation.parking_spot_id == ParkingSpot.id)
        .join(ParkingLot, ParkingSpot.parking_lot_id == ParkingLot.id)
        .filter(Reservation.user_id == user_id)
        .group_by(ParkingLot.name)
        .order_by(ParkingLot.name)
        .all()
    )

    labels = [row[0] for row in usage_data]
    data = [row[1] for row in usage_data]

    return render_template("user_templates/user_summary.html",labels=labels, data=data,current_year=datetime.now().year)
