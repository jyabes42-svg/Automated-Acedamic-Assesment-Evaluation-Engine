import random
import string


def generate_class_code(db):
    # 6 characters: uppercase letters A-Z and numbers 0-9
    characters = string.ascii_uppercase + string.digits

    while True:
        code = ''.join(random.choices(characters, k=6))

        # Make sure no other class cell already has this code
        row = db.execute(
            'SELECT 1 FROM class_cell WHERE class_code = ?', (code,)
        ).fetchone()

        if row is None:
            return code