from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField
from wtforms.validators import DataRequired, Length, Email
import os
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Database Models
# Parent-Student association table
parent_student = db.Table('parent_student',
    db.Column('parent_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('student_id', db.Integer, db.ForeignKey('user.id'), primary_key=True)
)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'admin', 'teacher', 'student', 'parent'
    status = db.Column(db.String(20), default='active')  # 'active' or 'inactive'
    last_login = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    students = db.relationship('User', 
                             secondary='parent_student',
                             primaryjoin='User.id==parent_student.c.parent_id',
                             secondaryjoin='User.id==parent_student.c.student_id',
                             backref=db.backref('parents', lazy='dynamic'),
                             lazy='dynamic')
    
    # Student profile relationship
    student_profile = db.relationship('Student', foreign_keys='Student.user_id', backref='user', uselist=False)
    
    @property
    def is_admin(self):
        return self.role == 'admin'
    
    @property
    def is_teacher(self):
        return self.role == 'teacher'
    
    @property
    def is_student(self):
        return self.role == 'student'
    
    @property
    def is_parent(self):
        return self.role == 'parent'
    
    def __repr__(self):
        return f'<User {self.email}>'

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    grade = db.Column(db.String(10), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('user.id'))

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)  # present, absent, late

class Grade(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    subject = db.Column(db.String(50), nullable=False)
    score = db.Column(db.Float, nullable=False)
    semester = db.Column(db.String(20), nullable=False)

class Teacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', backref=db.backref('teacher_profile', uselist=False))
    schedules = db.relationship('Schedule', backref='teacher', lazy=True)

class Schedule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teacher.id'), nullable=False)
    subject = db.Column(db.String(50), nullable=False)
    day_of_week = db.Column(db.String(10), nullable=False)  # Monday, Tuesday, etc.
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    grade = db.Column(db.String(20), nullable=False)  # e.g., "10th Grade"
    room_number = db.Column(db.String(10), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=80)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    role = SelectField('Role', choices=[('student', 'Student'), ('teacher', 'Teacher'), ('parent', 'Parent')], validators=[DataRequired()])
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        user = User.query.filter_by(email=email).first()
        
        if not user or not check_password_hash(user.password, password):
            flash('Please check your login details and try again.', 'danger')
            return redirect(url_for('login'))
        
        if user.status != 'active':
            flash('Your account is inactive. Please contact the administrator.', 'warning')
            return redirect(url_for('login'))
        
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        login_user(user, remember=remember)
        return redirect(url_for('dashboard'))
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
@login_required
def register():
    if current_user.role != 'admin':
        flash('Only administrators can register new users.')
        return redirect(url_for('login'))
        
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, role=form.role.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('User registered successfully!')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        # Get all users for admin dashboard
        users = User.query.all()
        student_count = User.query.filter_by(role='student').count()
        teacher_count = User.query.filter_by(role='teacher').count()
        parent_count = User.query.filter_by(role='parent').count()
        active_users = User.query.filter_by(status='active').count()
        
        return render_template('admin_dashboard.html', 
                             users=users,
                             student_count=student_count,
                             teacher_count=teacher_count,
                             parent_count=parent_count,
                             active_users=active_users)
    elif current_user.role == 'teacher':
        # Get teacher's schedule and classes
        teacher_profile = Teacher.query.filter_by(user_id=current_user.id).first()
        schedules = Schedule.query.filter_by(teacher_id=teacher_profile.id).all() if teacher_profile else []
        
        # Get today's schedule
        today = datetime.now().strftime('%A')
        today_schedule = [s for s in schedules if s.day_of_week == today]
        
        return render_template('teacher_dashboard.html', 
                             schedules=schedules,
                             today_schedule=today_schedule)
    elif current_user.role == 'student':
        # Get student's schedule, attendance, and grades
        student_profile = Student.query.filter_by(user_id=current_user.id).first()
        schedules = Schedule.query.filter_by(grade=student_profile.grade).all() if student_profile else []
        
        # Get recent attendance (last 5 records)
        attendances = Attendance.query.filter_by(student_id=student_profile.id)\
            .order_by(Attendance.date.desc())\
            .limit(5).all()
        
        # Get grades
        grades = Grade.query.filter_by(student_id=student_profile.id)\
            .order_by(Grade.semester.desc()).all()
        
        return render_template('student_dashboard.html',
                             schedules=schedules,
                             attendances=attendances,
                             grades=grades)
    else:  # Parent
        # Get children's information
        children = current_user.students.all()
        return render_template('parent_dashboard.html', children=children)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/api/user/<int:user_id>', methods=['GET'])
@login_required
def get_user(user_id):
    if not current_user.is_admin:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    user = User.query.get_or_404(user_id)
    return jsonify({
        'id': user.id,
        'name': user.name,
        'email': user.email,
        'role': user.role,
        'status': user.status
    })

@app.route('/api/user/<int:user_id>', methods=['PUT'])
@login_required
def update_user(user_id):
    if not current_user.is_admin:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    user = User.query.get_or_404(user_id)
    form_data = request.form
    
    user.name = form_data.get('name', user.name)
    user.email = form_data.get('email', user.email)
    user.role = form_data.get('role', user.role)
    
    if form_data.get('password'):
        user.password = generate_password_hash(form_data.get('password'))
    
    try:
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/user/<int:user_id>/status', methods=['PUT'])
@login_required
def update_user_status(user_id):
    if not current_user.is_admin:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    user = User.query.get_or_404(user_id)
    data = request.get_json()
    new_status = data.get('status')
    
    if new_status not in ['active', 'inactive']:
        return jsonify({'success': False, 'message': 'Invalid status'}), 400
    
    user.status = new_status
    
    try:
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/user/<int:user_id>/details', methods=['GET'])
@login_required
def get_user_details(user_id):
    if not current_user.is_admin:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    user = User.query.get_or_404(user_id)
    return jsonify({
        'id': user.id,
        'name': user.name,
        'email': user.email,
        'role': user.role,
        'status': user.status,
        'last_login': user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else None,
        'created_at': user.created_at.strftime('%Y-%m-%d %H:%M:%S')
    })

@app.route('/api/user/register', methods=['POST'])
@login_required
def register_user_api():
    if not current_user.is_admin:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    form_data = request.form
    name = form_data.get('name')
    email = form_data.get('email')
    role = form_data.get('role')
    password = form_data.get('password')
    
    if User.query.filter_by(email=email).first():
        return jsonify({'success': False, 'message': 'Email already registered'}), 400
    
    user = User(
        name=name,
        email=email,
        role=role,
        password=generate_password_hash(password),
        status='active'
    )
    
    try:
        db.session.add(user)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/export-data')
@login_required
def export_data():
    if not current_user.is_admin:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    users = User.query.all()
    data = []
    
    for user in users:
        data.append({
            'id': user.id,
            'name': user.name,
            'email': user.email,
            'role': user.role,
            'status': user.status,
            'last_login': user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else None,
            'created_at': user.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    
    return jsonify(data)

def create_sample_data():
    # Create admin user
    admin = User.query.filter_by(email='admin@school.com').first()
    if not admin:
        admin = User(
            name='Admin User',
            email='admin@school.com',
            password=generate_password_hash('admin123'),
            role='admin',
            status='active'
        )
        db.session.add(admin)
        db.session.commit()

    # Create teacher users with subjects
    teachers = [
        {
            'name': 'John Smith',
            'email': 'john.smith@school.com',
            'password': 'teacher123',
            'subject': 'Mathematics'
        },
        {
            'name': 'Sarah Johnson',
            'email': 'sarah.johnson@school.com',
            'password': 'teacher123',
            'subject': 'Science'
        },
        {
            'name': 'Michael Brown',
            'email': 'michael.brown@school.com',
            'password': 'teacher123',
            'subject': 'English'
        }
    ]
    
    for teacher_data in teachers:
        teacher = User.query.filter_by(email=teacher_data['email']).first()
        if not teacher:
            teacher = User(
                name=teacher_data['name'],
                email=teacher_data['email'],
                password=generate_password_hash(teacher_data['password']),
                role='teacher',
                status='active'
            )
            db.session.add(teacher)
            db.session.commit()
            
            # Create teacher profile
            teacher_profile = Teacher(
                user_id=teacher.id,
                subject=teacher_data['subject']
            )
            db.session.add(teacher_profile)
            db.session.commit()

    # Create student users with profiles
    students = [
        {
            'name': 'Emma Wilson',
            'email': 'emma.wilson@school.com',
            'password': 'student123',
            'first_name': 'Emma',
            'last_name': 'Wilson',
            'dob': '2006-05-15',
            'grade': '10th Grade'
        },
        {
            'name': 'James Davis',
            'email': 'james.davis@school.com',
            'password': 'student123',
            'first_name': 'James',
            'last_name': 'Davis',
            'dob': '2006-08-22',
            'grade': '10th Grade'
        },
        {
            'name': 'Sophia Martinez',
            'email': 'sophia.martinez@school.com',
            'password': 'student123',
            'first_name': 'Sophia',
            'last_name': 'Martinez',
            'dob': '2006-03-10',
            'grade': '10th Grade'
        }
    ]
    
    for student_data in students:
        student = User.query.filter_by(email=student_data['email']).first()
        if not student:
            student = User(
                name=student_data['name'],
                email=student_data['email'],
                password=generate_password_hash(student_data['password']),
                role='student',
                status='active'
            )
            db.session.add(student)
            db.session.commit()
            
            # Create student profile
            profile = Student(
                user_id=student.id,
                first_name=student_data['first_name'],
                last_name=student_data['last_name'],
                date_of_birth=datetime.strptime(student_data['dob'], '%Y-%m-%d').date(),
                grade=student_data['grade']
            )
            db.session.add(profile)
            db.session.commit()

    # Create parent users
    parents = [
        {
            'name': 'Robert Wilson',
            'email': 'robert.wilson@email.com',
            'password': 'parent123',
            'student_email': 'emma.wilson@school.com'
        },
        {
            'name': 'Maria Davis',
            'email': 'maria.davis@email.com',
            'password': 'parent123',
            'student_email': 'james.davis@school.com'
        },
        {
            'name': 'Carlos Martinez',
            'email': 'carlos.martinez@email.com',
            'password': 'parent123',
            'student_email': 'sophia.martinez@school.com'
        }
    ]
    
    for parent_data in parents:
        parent = User.query.filter_by(email=parent_data['email']).first()
        if not parent:
            parent = User(
                name=parent_data['name'],
                email=parent_data['email'],
                password=generate_password_hash(parent_data['password']),
                role='parent',
                status='active'
            )
            db.session.add(parent)
            db.session.commit()
            
            # Link parent to student
            student = User.query.filter_by(email=parent_data['student_email']).first()
            if student:
                parent.students.append(student)
                db.session.commit()

    print("Sample data created successfully!")

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_sample_data()
    app.run(debug=True) 