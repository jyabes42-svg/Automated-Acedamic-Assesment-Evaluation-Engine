import os
import random
from flask import (Blueprint, render_template, request, redirect, url_for,
                   session, flash, abort, current_app, send_from_directory)

from auth.routes import login_required
from models.db import get_db
from utils.codes import generate_class_code
from utils.qr import make_qr_image

teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')

MAX_CELLS = 15

# 15 colours, so every class cell of a teacher can have a different colour
BANNER_COLORS = [
    '#cfe2ff', '#d1e7dd', '#fff3cd', '#f8d7da', '#e2d9f3',
    '#ffe5d0', '#d2f4ea', '#fde2f3', '#e0e0e0', '#cff4fc',
    '#f5f0c1', '#dcedc8', '#ffccbc', '#d7ccc8', '#b2ebf2'
]


def qr_folder():
    return os.path.join(current_app.root_path, 'static', 'uploads', 'qr')


def get_my_cell(cell_id):
    # Returns the cell only if it belongs to the logged in teacher
    db = get_db()
    return db.execute(
        'SELECT * FROM class_cell WHERE cell_id = ? AND user_id = ?',
        (cell_id, session['user_id'])
    ).fetchone()


def pick_banner_color(db, user_id):
    rows = db.execute(
        'SELECT banner_color FROM class_cell WHERE user_id = ?', (user_id,)
    ).fetchall()
    used_colors = [row['banner_color'] for row in rows]

    free_colors = [c for c in BANNER_COLORS if c not in used_colors]
    if free_colors:
        return random.choice(free_colors)
    return random.choice(BANNER_COLORS)


@teacher_bp.route('/home')
@login_required('teacher')
def home():
    db = get_db()
    cells = db.execute(
        'SELECT * FROM class_cell WHERE user_id = ? ORDER BY cell_id DESC',
        (session['user_id'],)
    ).fetchall()

    return render_template('teacher/home.html', cells=cells,
                           total=len(cells), max_cells=MAX_CELLS)


@teacher_bp.route('/cell/create', methods=['GET', 'POST'])
@login_required('teacher')
def create_cell():
    db = get_db()

    total = db.execute(
        'SELECT COUNT(*) FROM class_cell WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()[0]

    if total >= MAX_CELLS:
        flash('You have reached the limit of 15 class cells.')
        return redirect(url_for('teacher.home'))

    if request.method == 'POST':
        cell_name = request.form.get('cell_name', '').strip()

        if cell_name == '':
            flash('Class cell name cannot be empty.')
            return redirect(url_for('teacher.create_cell'))
        if len(cell_name) > 50:
            flash('Class cell name must be 50 characters or less.')
            return redirect(url_for('teacher.create_cell'))

        class_code = generate_class_code(db)
        qr_file = make_qr_image(class_code, qr_folder())
        color = pick_banner_color(db, session['user_id'])

        db.execute(
            'INSERT INTO class_cell '
            '(user_id, cell_name, class_code, qr_code, banner_color) '
            'VALUES (?, ?, ?, ?, ?)',
            (session['user_id'], cell_name, class_code, qr_file, color)
        )
        db.commit()
        return redirect(url_for('teacher.home'))

    return render_template('teacher/create_cell.html')


@teacher_bp.route('/cell/<int:cell_id>/qr')
@login_required('teacher')
def show_qr(cell_id):
    cell = get_my_cell(cell_id)
    if cell is None:
        abort(404)

    # Make sure the image file exists
    make_qr_image(cell['class_code'], qr_folder())
    return render_template('teacher/show_qr.html', cell=cell)


@teacher_bp.route('/cell/<int:cell_id>/qr/download')
@login_required('teacher')
def download_qr(cell_id):
    cell = get_my_cell(cell_id)
    if cell is None:
        abort(404)

    make_qr_image(cell['class_code'], qr_folder())
    return send_from_directory(
        qr_folder(), cell['class_code'] + '.png',
        as_attachment=True,
        download_name=cell['class_code'] + '_QR.png'
    )


@teacher_bp.route('/cell/<int:cell_id>/rename', methods=['GET', 'POST'])
@login_required('teacher')
def rename_cell(cell_id):
    cell = get_my_cell(cell_id)
    if cell is None:
        abort(404)

    if request.method == 'POST':
        new_name = request.form.get('cell_name', '').strip()

        if new_name == '':
            flash('Class cell name cannot be empty.')
            return redirect(url_for('teacher.rename_cell', cell_id=cell_id))
        if len(new_name) > 50:
            flash('Class cell name must be 50 characters or less.')
            return redirect(url_for('teacher.rename_cell', cell_id=cell_id))

        db = get_db()
        db.execute('UPDATE class_cell SET cell_name = ? WHERE cell_id = ?',
                   (new_name, cell_id))
        db.commit()
        return redirect(url_for('teacher.home'))

    return render_template('teacher/rename_cell.html', cell=cell)


@teacher_bp.route('/cell/<int:cell_id>/delete', methods=['GET', 'POST'])
@login_required('teacher')
def delete_cell(cell_id):
    cell = get_my_cell(cell_id)
    if cell is None:
        abort(404)

    if request.method == 'POST':
        # The teacher must tick the box to confirm
        if request.form.get('confirm') != 'yes':
            flash('You must tick the box to confirm the deletion.')
            return redirect(url_for('teacher.delete_cell', cell_id=cell_id))

        db = get_db()
        db.execute('DELETE FROM class_cell WHERE cell_id = ?', (cell_id,))
        db.commit()

        # Also remove the QR image file
        qr_path = os.path.join(qr_folder(), cell['class_code'] + '.png')
        if os.path.exists(qr_path):
            os.remove(qr_path)

        return redirect(url_for('teacher.home'))

    return render_template('teacher/delete_cell.html', cell=cell)