# Student Management System

A simple web-based system for managing educational institutions, students, teachers, and parents.

## Features

- User Roles: Admin, Teacher, Student, Parent
- Student Registration & Profile Management
- Attendance Management
- Grade Tracking & Report Generation
- Timetable & Class Scheduling
- Communication Module (Messages, Notifications, Email Alerts)
- Fee Management & Payment Tracking
- Document Storage (Certificates, ID Cards, Reports)
- Parent-Teacher Interaction Portal

## Tech Stack

- Backend: Python (Flask)
- Frontend: HTML, CSS, JavaScript
- Database: SQLite

## Setup Instructions

1. Clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the application:
   ```bash
   python app.py
   ```

## Project Structure

```
student_management/
├── app.py              # Main application file
├── templates/          # HTML templates
├── static/             # CSS and JavaScript files
├── models/             # Database models
└── routes/             # Application routes
```

## Contributing

Please read CONTRIBUTING.md for details on our code of conduct and the process for submitting pull requests.

## License

This project is licensed under the MIT License - see the LICENSE file for details. 