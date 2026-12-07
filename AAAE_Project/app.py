import os
from flask import Flask

import config
from models.db import init_db, close_db
from auth.routes import auth_bp, setup_oauth
from teacher.routes import teacher_bp
from student.routes import student_bp

app = Flask(__name__)
app.config.from_object(config)

# Make sure the database folder exists
os.makedirs(os.path.dirname(app.config['DATABASE']), exist_ok=True)

app.teardown_appcontext(close_db)
setup_oauth(app)

app.register_blueprint(auth_bp)
app.register_blueprint(teacher_bp)
app.register_blueprint(student_bp)

# Create the tables when the app starts
with app.app_context():
    init_db()

if __name__ == '__main__':
    app.run(debug=True)