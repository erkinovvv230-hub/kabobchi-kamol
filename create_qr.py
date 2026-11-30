import qrcode
import os

# Sayt manzili
BASE_URL = "https://kabobchi-kamol.onrender.com"

# QR rasmlari saqlanadigan papka
QR_FOLDER = os.path.join("static", "qr_codes")
os.makedirs(QR_FOLDER, exist_ok=True)

# 25 ta stol uchun QR yaratish
for table_number in range(1, 26):

    link = f"{BASE_URL}/?table={table_number}"

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=12,
        border=4
    )

    qr.add_data(link)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    filename = f"stol_{table_number}.png"

    image.save(
        os.path.join(QR_FOLDER, filename)
    )

    print(f"{table_number}-stol QR-kodi yaratildi!")

print("\n25 ta QR-kod tayyor!")
print("Manzil: static/qr_codes/")