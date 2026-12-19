import os
import qrcode


def make_qr_image(class_code, folder):
    # Creates a QR code PNG that contains the class code
    # and returns the file name
    os.makedirs(folder, exist_ok=True)

    file_name = class_code + '.png'
    file_path = os.path.join(folder, file_name)

    image = qrcode.make(class_code)
    image.save(file_path)

    return file_name