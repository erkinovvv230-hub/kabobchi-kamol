let cart = [];
let foods = [];

let selectedCategory = "all";

// =========================
// PUL FORMATLASH
// =========================

function money(value) {
    return Number(value || 0).toLocaleString("uz-UZ") + " so'm";
}


// =========================
// KATEGORIYANI ANIQLASH
// =========================

function normalizeCategory(category) {

    const value = String(category || "")
        .trim()
        .toLowerCase();

    if (["kabob", "kaboblar"].includes(value)) {
        return "kaboblar";
    }

    if (["milliy taom", "milliy taomlar"].includes(value)) {
        return "milliy taomlar";
    }

    if (["ichimlik", "ichimliklar"].includes(value)) {
        return "ichimliklar";
    }

    if (["non", "nonlar"].includes(value)) {
        return "nonlar";
    }

    return value;
}


// =========================
// MIJOZLAR MENYUSI
// =========================

async function loadFoods() {

    const box = document.getElementById("foods");

    if (!box) return;

    try {

        const response = await fetch("/api/foods");

        if (!response.ok) {
            throw new Error("Menyu yuklanmadi");
        }

        foods = await response.json();

        renderFoods();

    } catch (error) {

        box.innerHTML = "Menyuni yuklashda xatolik!";
        console.log(error);

    }
}


// =========================
// TAOMLARNI EKRANGA CHIQARISH
// =========================

function renderFoods() {

    const box = document.getElementById("foods");

    if (!box) return;

    let filteredFoods = foods;

    if (selectedCategory !== "all") {

        filteredFoods = foods.filter(food =>
            normalizeCategory(food.category) === selectedCategory
        );

    }

    if (!filteredFoods.length) {

        box.innerHTML = `
            <p style="
                color:#ccc;
                grid-column:1/-1;
                padding:20px;
                text-align:center;
            ">
                Bu bo‘limda hozircha taom yo‘q.
            </p>
        `;

        return;
    }

    box.innerHTML = filteredFoods.map(food => `

        <div class="food-card">

            ${food.image ? `
                <img
                    src="${food.image}"
                    alt="${food.name}"
                    onerror="this.style.display='none'"
                >
            ` : `
                <div style="
                    height:115px;
                    background:#292929;
                    display:flex;
                    align-items:center;
                    justify-content:center;
                    border-radius:10px;
                    margin-bottom:10px;
                ">
                    🍽️ Rasm mavjud emas
                </div>
            `}

            <h3>${food.name}</h3>

            <p>${food.category || "Umumiy"}</p>

            <h3>${money(food.price)}</h3>

            <button onclick="addToCart(${food.id})">
                🛒 Savatga qo‘shish
            </button>

        </div>

    `).join("");

}


// =========================
// BO'LIMNI TANLASH
// =========================

function filterFoods(category, button) {

    selectedCategory = category;

    document.querySelectorAll(".category-btn").forEach(btn => {
        btn.classList.remove("active");
    });

    if (button) {
        button.classList.add("active");
    }

    renderFoods();

}


// =========================
// SAVATGA QO'SHISH
// =========================

function addToCart(id) {

    const food = foods.find(f => f.id === id);

    if (!food) return;

    const item = cart.find(i => i.id === id);

    if (item) {

        item.quantity++;

    } else {

        cart.push({
            id: food.id,
            name: food.name,
            price: food.price,
            quantity: 1
        });

    }

    showCart();

}


// =========================
// MIQDORNI O'ZGARTIRISH
// =========================

function changeQuantity(id, amount) {

    const item = cart.find(i => i.id === id);

    if (!item) return;

    item.quantity += amount;

    if (item.quantity <= 0) {

        cart = cart.filter(i => i.id !== id);

    }

    showCart();

}


// =========================
// SAVATNI KO'RSATISH
// =========================

function showCart() {

    const box = document.getElementById("cart");

    if (!box) return;

    if (!cart.length) {

        box.innerHTML = "Savat hozircha bo'sh.";

        return;

    }

    let total = 0;

    box.innerHTML = cart.map(item => {

        const sum = item.price * item.quantity;

        total += sum;

        return `

            <div class="cart-item">

                <h3>${item.name}</h3>

                <p>${money(item.price)}</p>

                <button onclick="changeQuantity(${item.id}, -1)">
                    −
                </button>

                <b>${item.quantity} dona</b>

                <button onclick="changeQuantity(${item.id}, 1)">
                    +
                </button>

                <p>Jami: ${money(sum)}</p>

            </div>

        `;

    }).join("") + `

        <h2>JAMI: ${money(total)}</h2>

    `;

}


// =========================
// BUYURTMA BERISH
// =========================

async function sendOrder() {

    if (!cart.length) {

        alert("Savat bo'sh!");

        return;

    }

    try {

        const response = await fetch("/api/orders", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                table_number: 1,

                items: cart.map(item => ({
                    id: item.id,
                    quantity: item.quantity
                }))

            })

        });

        const result = await response.json();

        if (!response.ok) {

            alert(result.error || "Buyurtma yuborilmadi!");

            return;

        }

        alert(
            "Buyurtma qabul qilindi!\n" +
            "Buyurtma raqami: " + result.order_id +
            "\nJami: " + money(result.total)
        );

        cart = [];

        showCart();

    } catch (error) {

        alert("Server bilan bog'lanib bo'lmadi!");

    }

}


// =========================
// ADMIN STATISTIKA
// =========================

async function loadAdminStats() {

    if (!document.getElementById("todayIncome")) return;

    try {

        const response = await fetch("/api/admin/stats");

        const data = await response.json();

        if (!response.ok) return;

        document.getElementById("todayIncome").textContent =
            money(data.today_income);

        document.getElementById("orderCount").textContent =
            data.order_count;

        document.getElementById("foodCount").textContent =
            data.food_count;

    } catch (error) {

        console.log(error);

    }

}


// =========================
// ADMIN: TAOM QO'SHISH
// =========================

async function addFood() {

    const name = document.getElementById("foodName").value.trim();

    const price = Number(
        document.getElementById("foodPrice").value
    );

    const category = document.getElementById("foodCategory").value.trim();

    const imageInput = document.getElementById("foodImage");

    const image = imageInput ? imageInput.files[0] : null;

    if (!name || !Number.isInteger(price) || price <= 0) {

        alert("Taom nomi va narxini to'g'ri kiriting!");

        return;

    }

    if (!category) {

        alert("Taom kategoriyasini tanlang!");

        return;

    }

    if (!image) {

        alert("Taom rasmini tanlang!");

        return;

    }

    const allowedTypes = [
        "image/jpeg",
        "image/png",
        "image/webp"
    ];

    if (!allowedTypes.includes(image.type)) {

        alert("Faqat JPG, PNG yoki WEBP rasm tanlang!");

        return;

    }

    if (image.size > 5 * 1024 * 1024) {

        alert("Rasm hajmi 5 MB dan oshmasligi kerak!");

        return;

    }

    const formData = new FormData();

    formData.append("name", name);
    formData.append("price", price);
    formData.append("category", category);
    formData.append("image", image);

    try {

        const response = await fetch("/api/admin/foods", {

            method: "POST",

            body: formData

        });

        const result = await response.json();

        if (!response.ok) {

            alert(result.error || "Taom qo'shilmadi!");

            return;

        }

        alert("Taom muvaffaqiyatli qo'shildi!");

        document.getElementById("foodName").value = "";

        document.getElementById("foodPrice").value = "";

        document.getElementById("foodCategory").value = "";

        imageInput.value = "";

        const preview = document.getElementById("imagePreview");

        if (preview) {
            preview.innerHTML = "";
        }

        loadAdminFoods();

        loadAdminStats();

        loadFoods();

    } catch (error) {

        alert("Server bilan bog'lanib bo'lmadi!");

        console.log(error);

    }

}


// =========================
// ADMIN: TAOMLAR RO'YXATI
// =========================

async function loadAdminFoods() {

    const box = document.getElementById("adminFoods");

    if (!box) return;

    try {

        const response = await fetch("/api/foods");

        const data = await response.json();

        if (!response.ok) {
            throw new Error("Taomlar olinmadi");
        }

        if (!data.length) {

            box.innerHTML = "Taomlar mavjud emas.";

            return;

        }

        box.innerHTML = data.map(food => `

            <div class="food-card">

                ${food.image ? `

                    <img
                        src="${food.image}"
                        alt="${food.name}"
                        style="
                            width:180px;
                            height:130px;
                            object-fit:cover;
                            border-radius:10px;
                        "
                    >

                ` : ""}

                <h3>${food.name}</h3>

                <p>Kategoriya: ${food.category || "Umumiy"}</p>

                <p>Narxi: ${money(food.price)}</p>

                <button onclick="deleteFood(${food.id})">
                    🗑️ O'chirish
                </button>

            </div>

        `).join("");

    } catch (error) {

        box.innerHTML = "Taomlarni yuklashda xatolik!";

    }

}


// =========================
// ADMIN: TAOMNI O'CHIRISH
// =========================

async function deleteFood(id) {

    if (!confirm("Taomni menyudan o'chirasizmi?")) return;

    try {

        const response = await fetch(
            "/api/admin/foods/" + id,
            {
                method: "DELETE"
            }
        );

        const result = await response.json();

        if (!response.ok) {

            alert(result.error || "O'chirishda xatolik!");

            return;

        }

        loadAdminFoods();

        loadAdminStats();

        loadFoods();

    } catch (error) {

        alert("Server bilan bog'lanib bo'lmadi!");

    }

}


// =========================
// ADMIN: BUYURTMALAR
// =========================

async function loadAdminOrders() {

    const box = document.getElementById("adminOrders");

    if (!box) return;

    try {

        const response = await fetch("/api/orders");

        const orders = await response.json();

        if (!response.ok) {
            throw new Error("Buyurtmalar olinmadi");
        }

        if (!orders.length) {

            box.innerHTML = "Buyurtmalar mavjud emas.";

            return;

        }

        box.innerHTML = orders.map(order => `

            <div class="food-card">

                <h3>Buyurtma #${order.id}</h3>

                <p>Stol: ${order.table_number}</p>

                <p>Vaqt: ${order.created_at}</p>

                <p>Jami: ${money(order.total)}</p>

                <p>Holat: ${order.status}</p>

                <p>To'lov: ${order.payment_status}</p>

                ${order.items.map(item => `

                    <p>
                        ${item.food_name} —
                        ${item.quantity} dona
                    </p>

                `).join("")}

            </div>

        `).join("");

    } catch (error) {

        box.innerHTML = "Buyurtmalarni yuklashda xatolik!";

    }

}


// =========================
// HISOBOTLAR
// =========================

async function loadAdminReport() {

    const period = document.getElementById("reportPeriod");

    const box = document.getElementById("reportResult");

    if (!period || !box) return;

    box.innerHTML = "Hisobot yuklanmoqda...";

    try {

        const response = await fetch(
            "/api/admin/reports?period=" + period.value
        );

        const data = await response.json();

        if (!response.ok) {

            box.innerHTML = data.error || "Hisobot xatosi!";

            return;

        }

        box.innerHTML = `

            <div class="food-card">

                <h3>📊 Hisobot</h3>

                <p>
                    Davr: ${data.start_date} — ${data.end_date}
                </p>

                <h2>💰 Tushum: ${money(data.income)}</h2>

                <p>
                    To'langan buyurtmalar: ${data.paid_orders}
                </p>

                <p>
                    Jami buyurtmalar: ${data.total_orders}
                </p>

                <h3>🏆 Eng ko'p sotilgan taomlar</h3>

                ${

                    data.top_foods.length

                    ? data.top_foods.map((food, index) => `

                        <p>
                            ${index + 1}. ${food.food_name}
                            — ${food.sold_count} dona
                        </p>

                    `).join("")

                    : "<p>Hozircha sotuv mavjud emas.</p>"

                }

            </div>

        `;

    } catch (error) {

        box.innerHTML = "Hisobotni yuklashda xatolik!";

    }

}


// =========================
// OSHXONA
// =========================

async function loadKitchenOrders() {

    const box = document.getElementById("orders");

    if (!box) return;

    try {

        const response = await fetch("/api/orders");

        const orders = await response.json();

        if (!response.ok) {
            throw new Error("Buyurtmalar olinmadi");
        }

        const active = orders.filter(order =>
            order.status !== "ready" &&
            order.status !== "cancelled"
        );

        box.innerHTML = active.length

            ? active.map(order => `

                <div class="food-card">

                    <h2>Buyurtma #${order.id}</h2>

                    <h3>Stol: ${order.table_number}</h3>

                    ${order.items.map(item => `

                        <p>
                            ${item.food_name}
                            — ${item.quantity} dona
                        </p>

                    `).join("")}

                </div>

            `).join("")

            : "Yangi buyurtmalar yo'q.";

    } catch (error) {

        box.innerHTML = "Xatolik!";

    }

}


// =========================
// KASSIR
// =========================

async function loadCashierOrders() {

    const box = document.getElementById("payments");

    if (!box) return;

    try {

        const response = await fetch("/api/orders");

        const orders = await response.json();

        if (!response.ok) {
            throw new Error("Buyurtmalar olinmadi");
        }

        const unpaid = orders.filter(order =>
            order.payment_status === "unpaid"
        );

        box.innerHTML = unpaid.length

            ? unpaid.map(order => `

                <div class="food-card">

                    <h2>Buyurtma #${order.id}</h2>

                    <p>Stol: ${order.table_number}</p>

                    <h3>${money(order.total)}</h3>

                </div>

            `).join("")

            : "To'lov kutilayotgan buyurtmalar yo'q.";

    } catch (error) {

        box.innerHTML = "Xatolik!";

    }

}


// =========================
// BOSHLASH
// =========================

loadFoods();

showCart();

loadAdminStats();

loadAdminFoods();

loadAdminOrders();

loadKitchenOrders();

loadCashierOrders();


// =========================
// AVTOMATIK YANGILANISH
// =========================

setInterval(loadAdminStats, 10000);

setInterval(loadAdminFoods, 15000);

setInterval(loadAdminOrders, 5000);

setInterval(loadKitchenOrders, 3000);

setInterval(loadCashierOrders, 5000);