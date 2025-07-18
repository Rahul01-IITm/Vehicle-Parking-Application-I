from app import app
from flask import render_template, request, redirect, url_for, flash
from controllers.rbac import adminlogin_required
from models import db, ParkingLot, ParkingSpot, Reservation, User
from sqlalchemy import func, case,  or_
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


@app.route("/admin_dashboard")
@adminlogin_required
def admin_dashboard():
    try:
        parking_lots = ParkingLot.query.order_by(ParkingLot.id).all()

        lots_with_active_reservations = {}

        for lot in parking_lots:
            active_found = False
            for spot in lot.spots:
                latest_reservation = None
                if spot.reservations:
                    latest_reservation = max(
                        spot.reservations, key=lambda r: r.start_time, default=None
                    )
                spot.active_reservation = latest_reservation

                if (
                    latest_reservation
                    and latest_reservation.start_time == latest_reservation.end_time
                ):
                    active_found = True
                    break

            lots_with_active_reservations[lot.id] = active_found

        return render_template(
            "admin_templates/admin_dashboard.html",
            parking_lots=parking_lots,
            lots_with_active_reservations=lots_with_active_reservations,
            current_year=datetime.now().year,
        )

    except Exception as e:
        app.logger.error(f"Error loading admin dashboard: {e}")
        flash("An error occurred while loading the dashboard. Please try again later.")
        return render_template(
            "admin_templates/admin_dashboard.html",
            parking_lots=[],
            current_year=datetime.now().year,
        )


@app.route("/add_parkinglot", methods=["GET", "POST"])
@adminlogin_required
def add_parkinglot():
    if request.method == "POST":
        # Get data from the form
        name = request.form["name"]
        address = request.form["address"]
        city = request.form["city"]
        state = request.form.get("state")
        zip_code = request.form.get("zip_code")
        capacity = int(request.form["capacity"])
        price = float(request.form["price"])

        # Basic validation (add more robust validation as needed)
        if not name or not address or not city or capacity < 0 or price < 0:
            flash(
                "Please fill in all required fields and ensure values are valid.",
                "danger",
            )
            return redirect(url_for("add_parkinglot"))

        # Check for unique name
        if ParkingLot.query.filter_by(name=name).first():
            flash("A parking lot with this name already exists.", "danger")
            return redirect(url_for("add_parkinglot"))

        try:
            # new ParkingLot object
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
                    spot_number=f"S{i}",
                    parking_lot_id=new_lot.id,
                    spot_type="Regular",
                    is_available=True,
                )
                spot_list.append(spot)

            db.session.bulk_save_objects(spot_list)
            db.session.commit()
            flash(f'Parking Lot "{name}" added successfully!', "success")
            return redirect(url_for("admin_dashboard"))

        except Exception as e:
            db.session.rollback()
            flash(f"An error occurred while adding the parking lot: {e}", "danger")
            print(f"Error adding parking lot: {e}")
            # You might want to re-render the form with existing data here
            return redirect(url_for("add_parkinglot"))

    # For GET requests, simply render the form
    return render_template("admin_templates/add_parkinglot.html")


@app.route("/edit_parkinglot/<int:lot_id>", methods=["GET", "POST"])
@adminlogin_required
def edit_parkinglot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)

    if request.method == "POST":
        #  old capacity for comparison
        old_capacity = lot.capacity

        
        lot.name = request.form["name"]
        lot.address = request.form["address"]
        lot.city = request.form["city"]
        lot.state = request.form.get("state")
        lot.zip_code = request.form.get("zip_code")
        lot.price = float(request.form["price"])
        lot.latitude = request.form.get("latitude")
        lot.longitude = request.form.get("longitude")
        new_capacity = int(request.form["capacity"])

        active_reservations = (Reservation.query.join(ParkingSpot).filter(ParkingSpot.parking_lot_id == lot.id).count())

        
        if new_capacity < active_reservations:
            flash(
                f"Cannot set capacity to {new_capacity}. There are currently {active_reservations} active reservations.",
                "danger",
            )
            return redirect(url_for("edit_parkinglot", lot_id=lot.id))

        try:
            lot.capacity = new_capacity

            if new_capacity > old_capacity:
                # Fetching existing spot numbers in the lot
                existing_spots = ParkingSpot.query.filter_by(
                    parking_lot_id=lot.id
                ).all()
                existing_numbers = {spot.spot_number for spot in existing_spots}

                num_new_spots = new_capacity - old_capacity
                added = 0
                i = 1
                while added < num_new_spots:
                    new_spot_number = f"S{i}"
                    if new_spot_number not in existing_numbers:
                        new_spot = ParkingSpot(
                            spot_number=new_spot_number,
                            parking_lot_id=lot.id,
                            is_available=True,
                            spot_type="Regular",
                        )
                        db.session.add(new_spot)
                        existing_numbers.add(new_spot_number)
                        added += 1
                    i += 1

            elif new_capacity < old_capacity:
                # Removing extra spots if they exist and are available
                removable_spots = (
                    ParkingSpot.query.filter_by(parking_lot_id=lot.id)
                    .order_by(ParkingSpot.spot_number.desc())
                    .all()
                )
                to_remove = old_capacity - new_capacity
                removed = 0
                for spot in reversed(removable_spots):
                    if removed == to_remove:
                        break
                    if spot.is_available:
                        db.session.delete(spot)
                        removed += 1

            db.session.commit()
            flash("Parking lot updated successfully!", "success")
            return redirect(url_for("admin_dashboard"))

        except Exception as e:
            db.session.rollback()
            flash(f"Error updating lot: {e}", "danger")

    return render_template("admin_templates/edit_parkinglot.html", lot=lot)


@app.route("/delete_parkinglot/<int:lot_id>", methods=["POST"])
@adminlogin_required
def delete_parkinglot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)

    has_occupied_spots = ParkingSpot.query.filter_by(
        parking_lot_id=lot.id, is_available=False
    ).first()
    if has_occupied_spots:
        flash("Cannot delete parking lot. It has occupied spots.", "danger")
        return redirect(url_for("admin_dashboard"))

    for spot in lot.spots:
        if spot.reservations:
            flash("Cannot delete parking lot. It has reservation history.", "warning")
            return redirect(url_for("admin_dashboard"))

    try:
        db.session.delete(lot)
        db.session.commit()
        flash(f"Paking lot '{lot.name} deleted successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting parking lot: {str(e)}", "danger")
    return redirect(url_for("admin_dashboard"))


@app.route("/view_delete_parkingspot/<int:spot_id>")
@adminlogin_required
def view_delete_parkingspot(spot_id):
    spot = ParkingSpot.query.get_or_404(spot_id)
    return render_template("admin_templates/view_delete_parkingspot.html", spot=spot)


@app.route("/delete_parkingspot/<int:spot_id>/delete", methods=["POST"])
@adminlogin_required
def delete_parkingspot(spot_id):
    spot = ParkingSpot.query.get_or_404(spot_id)
    lot = ParkingLot.query.get(spot.parking_lot_id)

    if not spot.is_available:
        flash(
            f"Spot {spot.spot_number} is currently occupied and cannot be deleted.",
            "danger",
        )
        return redirect(url_for("view_delete_parkingspot", spot_id=spot.id))

    if lot:
        # Delete the spot
        db.session.delete(spot)

        # Update lot capacity
        lot.capacity = ParkingSpot.query.filter_by(parking_lot_id=lot.id).count()

        db.session.commit()
        flash(f"Spot {spot.spot_number} deleted and capacity updated.", "success")
    else:
        flash("Associated parking lot not found.", "danger")

    return redirect(url_for("admin_dashboard"))


@app.route("/occupied_details/<int:spot_id>")
@adminlogin_required
def occupied_details(spot_id):
    spot = ParkingSpot.query.get_or_404(spot_id)

    if spot.is_available:
        flash("This spot is currently available, no reservation to show.", "info")
        return redirect(url_for("view_delete_parkingspot", spot_id=spot_id))

    reservation = (
        Reservation.query.filter_by(parking_spot_id=spot_id)
        .order_by(Reservation.start_time.desc())
        .first()
    )

    if not reservation:
        flash("No reservation found for this occupied spot.", "warning")
        return redirect(url_for("view_delete_parkingspot", spot_id=spot_id))
    if reservation.start_time:
        if reservation.start_time.tzinfo is None:
            reservation.start_time_ist = reservation.start_time.replace(
                tzinfo=timezone.utc
            ).astimezone(IST)
        else:
            reservation.start_time_ist = reservation.start_time.astimezone(IST)

    return render_template(
        "admin_templates/occupied_details.html", reservation=reservation, spot=spot
    )


@app.route("/view_parking_records")
@adminlogin_required
def view_parking_records():
    search_query = request.args.get("search", "").strip()

    if search_query:
        reservations = Reservation.query.join(User).join(ParkingSpot).join(ParkingLot).filter(
            or_(
                User.full_name.ilike(f"%{search_query}%"),
                User.email.ilike(f"%{search_query}%"),
                Reservation.vehicle_no.ilike(f"%{search_query}%"),
                ParkingLot.name.ilike(f"%{search_query}%")
            
            )
        ).order_by(Reservation.start_time.desc()).all()
    else:
        reservations = Reservation.query.order_by(Reservation.start_time.desc()).all()

    for reservation in reservations:
        if reservation.start_time:
            if reservation.start_time.tzinfo is None:
                reservation.start_time_ist = reservation.start_time.replace(
                    tzinfo=timezone.utc
                ).astimezone(IST)
            else:
                reservation.start_time_ist = reservation.start_time.astimezone(IST)
        if reservation.end_time:
            if reservation.end_time.tzinfo is None:
                reservation.end_time_ist = reservation.end_time.replace(
                    tzinfo=timezone.utc
                ).astimezone(IST)
            else:
                reservation.end_time_ist = reservation.end_time.astimezone(IST)

    return render_template(
        "admin_templates/view_parking_records.html",
        reservations=reservations,
        search_query=search_query
    )


@app.route("/users_information")
@adminlogin_required
def users_information():
    search_query = request.args.get("search", "").strip()

    if search_query:
        users = User.query.filter(
            or_(
                User.username.ilike(f"%{search_query}%"),
                User.email.ilike(f"%{search_query}%"),
                User.full_name.ilike(f"%{search_query}%")
            )
        ).all()
    else:
        users = User.query.all()

    for user in users:
        if user.registration_date:
            if user.registration_date.tzinfo is None:
                user.registration_date_ist = user.registration_date.replace(
                    tzinfo=timezone.utc
                ).astimezone(IST)
            else:
                user.registration_date_ist = user.registration_date.astimezone(IST)

    return render_template(
        "admin_templates/users_information.html",
        users=users,
        search_query=search_query,
        current_year=datetime.now().year,
    )


@app.route("/admin_summary")
@adminlogin_required
def admin_summary():
    total_revenue = db.session.query(
        func.coalesce(func.sum(Reservation.total_cost), 0)
    ).scalar()
    total_reservations = db.session.query(func.count(Reservation.id)).scalar()
    total_users = db.session.query(func.count(User.id)).scalar()
    total_parking_lots = db.session.query(func.count(ParkingLot.id)).scalar()

    earnings_by_lot = (
        db.session.query(
            ParkingLot.name,
            func.coalesce(func.sum(Reservation.total_cost), 0).label("revenue"),
        )
        .select_from(ParkingLot)
        .join(ParkingLot.spots)
        .join(ParkingSpot.reservations)
        .group_by(ParkingLot.id)
        .all()
    )

    spot_summary = (
        db.session.query(
            ParkingLot.name,
            func.count(ParkingSpot.id).label("total_spots"),
            func.sum(case((ParkingSpot.is_available == True, 1), else_=0)).label(
                "available_spots"
            ),
            func.sum(case((ParkingSpot.is_available == False, 1), else_=0)).label(
                "occupied_spots"
            ),
        )
        .join(ParkingLot.spots)
        .group_by(ParkingLot.id)
        .all()
    )

    return render_template(
        "admin_templates/admin_summary.html",
        total_revenue=total_revenue,
        total_reservations=total_reservations,
        total_users=total_users,
        total_parking_lots=total_parking_lots,
        earnings_by_lot=earnings_by_lot,
        spot_summary=spot_summary,
        current_year=datetime.now().year,
    )
