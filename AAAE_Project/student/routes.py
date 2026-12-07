from flask import Blueprint, render_template
from auth.routes import login_required

student_bp = Blueprint('student', __name__, url_prefix='/student')


@student_bp.route('/home')
@login_required('student')
def home():
    return render_template('student/home.html')