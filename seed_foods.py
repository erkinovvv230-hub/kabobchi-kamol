from database import connect_db

foods = [
    ("Mol go‘shtli kabob", 45000, "Kaboblar"),
    ("Qo‘y go‘shtli kabob", 50000, "Kaboblar"),
    ("Tovuq kabob", 35000, "Kaboblar"),
    ("Jigar kabob", 30000, "Kaboblar"),
    ("Qiyma kabob", 35000, "Kaboblar"),
    ("Osh", 30000, "Milliy taomlar"),
    ("Sho‘rva", 28000, "Milliy taomlar"),
    ("Mastava", 25000, "Milliy taomlar"),
]

conn = connect_db()

count = conn.execute(
    "SELECT COUNT(*) FROM foods"
).fetchone()[0]

if count == 0:
    conn.executemany("""
        INSERT INTO foods
        (name, price, category, image, available)
        VALUES (?, ?, ?, '', 1)
    """, foods)

    conn.commit()
    print("8 ta namunaviy taom qo‘shildi!")
else:
    print("Bazangizda taomlar bor. Takroran qo‘shilmadi.")

conn.close()