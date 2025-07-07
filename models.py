from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone 
from sqlalchemy import DateTime

db = SQLAlchemy()




class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    full_name = db.Column(db.String(150), nullable=True)
    pin_code = db.Column(db.String(20), nullable=True, unique=True)
    registration_date = db.Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)) 

    is_admin = db.Column(db.Boolean, default=False, nullable=False)

    reservations = db.relationship('Reservation', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'



class ParkingLot(db.Model):
    __tablename__ = 'parking_lots'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, unique=True)
    address = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(100), nullable=True)
    zip_code = db.Column(db.String(20), nullable=True)
    capacity = db.Column(db.Integer, nullable=False, default=0)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)

    price = db.Column(db.Numeric(precision=10,scale=2), nullable=False,default=0.00)

    spots = db.relationship('ParkingSpot', backref='parking_lot', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f'<ParkingLot {self.name}>'

class ParkingSpot(db.Model):
    __tablename__ = 'parking_spots'
    id = db.Column(db.Integer, primary_key=True)
    spot_number = db.Column(db.String(50), nullable=False)
    parking_lot_id = db.Column(db.Integer, db.ForeignKey('parking_lots.id'), nullable=False)
    spot_type = db.Column(db.String(50), default='Regular')
    is_available = db.Column(db.Boolean, default=True, nullable=False)

    reservations = db.relationship('Reservation', backref='parking_spot', lazy=True)
    __table_args__ = (db.UniqueConstraint('parking_lot_id', 'spot_number', name='_parking_lot_spot_uc'),)

    def __repr__(self):
        return f'<ParkingSpot {self.spot_number} in Lot ID {self.parking_lot_id}>'

class Reservation(db.Model):
    __tablename__ = 'reservations'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    parking_spot_id = db.Column(db.Integer, db.ForeignKey('parking_spots.id'), nullable=False)
    vehicle_no = db.Column(db.String(20), nullable=False)
    start_time = db.Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    end_time = db.Column(DateTime(timezone=True), nullable=True)   # Should be timezone-aware when set
    status = db.Column(db.String(50), default='Confirmed')
    total_cost = db.Column(db.Float, nullable=True)

    
    @property
    def duration(self):
        
        if not self.start_time:
            return None
        effective_end_time = self.end_time or datetime.now(timezone.utc)
        start = self.start_time.astimezone(timezone.utc)
        end = effective_end_time.astimezone(timezone.utc)
        return end - start

    @property
    def duration_display(self):
        
        d = self.duration
        if not d:
            return "N/A"
        total_seconds = int(d.total_seconds())
        days, remainder = divmod(total_seconds, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, _ = divmod(remainder, 60)
        if days > 0:
            return f"{days} d {hours} hr {minutes} min"
        elif hours > 0:
            return f"{hours} hr {minutes} min"
        else:
            return f"{minutes} min"

    def __repr__(self):
        return f'<Reservation {self.id} for Spot ID {self.parking_spot_id} by User ID {self.user_id}>'



def setup_database(app_instance, db_instance):
    
    with app_instance.app_context():
        # Create all database tables based on the defined models
        db_instance.create_all()
        print("Database tables checked/created.")

        # Check if the predefined admin user already exists
        admin_user = User.query.filter_by(username="admin", is_admin=True).first()
        if not admin_user:
            # If not, create a new admin user
            predefined_admin = User(
                username="admin",
                email="admin@example.com", # Changed to example.com for clarity
                full_name="Administrator",
                is_admin=True # Set the is_admin flag to True
            )
            predefined_admin.set_password("admin") 
            db_instance.session.add(predefined_admin)
            try:
                db_instance.session.commit()
                print("Predefined Admin user created successfully.")
            except Exception as e:
                db_instance.session.rollback()
                print(f"Error creating predefined admin user: {e}")
        else:
            print("Predefined Admin user already exists.")


