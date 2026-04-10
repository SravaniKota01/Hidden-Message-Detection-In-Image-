from flask import Flask, render_template, request, send_file
from PIL import Image
import hashlib
import os
import webbrowser
from threading import Timer

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Owner approval variable
owner_approved = False

# -----------------------
# HIDE FUNCTION
# -----------------------
def hide_text(image_path, message, password, output_path):
    img = Image.open(image_path)
    img = img.convert("RGB")
    pixels = list(img.getdata())

    password_hash = hashlib.sha256(password.encode()).hexdigest()
    full_message = password_hash + "|" + message

    binary_message = ''.join(format(ord(c), '08b') for c in full_message)
    binary_message += '11111110'

    pixel_index = 0
    data_index = 0

    while data_index < len(binary_message):
        r, g, b = pixels[pixel_index]

        r = (r & ~1) | int(binary_message[data_index])
        pixels[pixel_index] = (r, g, b)

        data_index += 1
        pixel_index += 1

    img.putdata(pixels)
    img.save(output_path)


# -----------------------
# EXTRACT FUNCTION
# -----------------------
def extract_text(image_path, password):
    img = Image.open(image_path)
    img = img.convert("RGB")
    pixels = list(img.getdata())

    binary_data = ""

    for pixel in pixels:
        r, g, b = pixel
        binary_data += str(r & 1)

    bytes_data = [binary_data[i:i+8] for i in range(0, len(binary_data), 8)]

    decoded_text = ""
    for byte in bytes_data:
        if byte == "11111110":
            break
        decoded_text += chr(int(byte, 2))

    if "|" not in decoded_text:
        return "❌ No hidden message found"

    stored_hash, message = decoded_text.split("|", 1)

    if stored_hash == hashlib.sha256(password.encode()).hexdigest():
        return "✅ Message: " + message
    else:
        return "❌ Incorrect Password"


# -----------------------
# ROUTES
# -----------------------
@app.route("/", methods=["GET", "POST"])
def index():
    global owner_approved

    if request.method == "POST":

        file = request.files["image"]
        filepath = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(filepath)

        if "hide" in request.form:
            message = request.form["message"]
            password = request.form["password"]

            output_path = os.path.join(UPLOAD_FOLDER, "stego.png")

            hide_text(filepath, message, password, output_path)

            return send_file(output_path, as_attachment=True)

        if "extract" in request.form:

            if not owner_approved:
                return render_template("index.html",
                result="⚠ Waiting for owner approval. Ask owner to open /approve")

            password = request.form["password"]

            result = extract_text(filepath, password)

            owner_approved = False

            return render_template("index.html", result=result)

    return render_template("index.html")


# -----------------------
# OWNER APPROVAL ROUTE
# -----------------------
@app.route("/approve")
def approve():
    global owner_approved
    owner_approved = True
    return "✅ Owner approved extraction. You can now extract the message."


# Auto open browser
def open_browser():
    webbrowser.open("http://127.0.0.1:5000/")

if __name__ == "__main__":
    Timer(1, open_browser).start()
    app.run(debug=False)