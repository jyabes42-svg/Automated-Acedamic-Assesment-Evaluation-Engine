from flask import Blueprint, render_template
from auth.routes import login_required

teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')


@teacher_bp.route('/home')
@login_required('teacher')
def home():
    return render_template('teacher/home.html')