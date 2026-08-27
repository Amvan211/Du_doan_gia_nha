const API_URL = "http://192.168.0.101:5000";


function showTab(tab) {

    document
        .getElementById("searchPanel")
        .classList
        .toggle("hidden", tab !== "search");

    document
        .getElementById("predictPanel")
        .classList
        .toggle("hidden", tab !== "predict");

    document
        .getElementById("searchTab")
        .classList
        .toggle("active", tab === "search");

    document
        .getElementById("predictTab")
        .classList
        .toggle("active", tab === "predict");
}


function queryParams(ids) {

    const p = new URLSearchParams();

    ids.forEach(id => {

        const v =
            document.getElementById(id).value;

        if (v !== "") {
            p.set(id, v);
        }
    });

    p.set("limit", "50");

    return p.toString();
}


function esc(v) {

    return String(v ?? "")
        .replace(
            /[&<>"']/g,
            c => ({
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#039;"
            }[c])
        );
}


/* =========================
   TÌM KIẾM NHÀ
========================= */

async function searchHouses() {

    const status =
        document.getElementById("searchStatus");

    const box =
        document.getElementById("houses");

    status.textContent =
        "Đang tìm các căn nhà thỏa mãn...";

    box.innerHTML = "";

    const ids = [
        "min_price",
        "max_price",
        "min_area",
        "max_area",
        "min_bedrooms",
        "min_bathrooms",
        "min_floors",
        "location",
        "house_direction",
        "legal_status"
    ];

    try {

        const response = await fetch(
            `${API_URL}/houses?${queryParams(ids)}`
        );

        const text =
            await response.text();

        console.log("Houses status:", response.status);
        console.log("Houses response:", text);

        if (!text) {
            throw new Error(
                `Backend trả response rỗng (HTTP ${response.status})`
            );
        }

        const json = JSON.parse(text);

        if (!response.ok || !json.success) {
            throw new Error(
                json.error || "Không thể tìm kiếm"
            );
        }

        status.textContent =
            `Tìm thấy ${json.total_after_filter} căn phù hợp. ` +
            `Hiển thị ${json.count} căn đầu tiên.`;

        if (!json.houses.length) {

            box.innerHTML =
                '<div class="empty">' +
                'Không có căn nhà nào thỏa mãn tiêu chí.' +
                '</div>';

            return;
        }

        box.innerHTML =
            json.houses.map((h, i) => `

                <article class="house">

                    <h3>
                        🏠 Căn nhà #${i + 1}
                    </h3>

                    <div class="price">
                        ${
                            h.price_billion_vnd != null
                            ? Number(
                                h.price_billion_vnd
                              ).toFixed(2)
                              + " tỷ VNĐ"
                            : "Chưa có giá"
                        }
                    </div>

                    <div class="meta">

                        📍 ${
                            esc(h.address) ||
                            "Chưa có địa chỉ"
                        }

                        <br>

                        📐 Diện tích:
                        ${h.area_m2 ?? "—"} m²

                        <br>

                        🛏️ Phòng ngủ:
                        ${h.bedrooms ?? "—"}

                        &nbsp;

                        🚿 Phòng tắm:
                        ${h.bathrooms ?? "—"}

                        <br>

                        🏢 Số tầng:
                        ${h.floors ?? "—"}

                        <br>

                        ↔️ Mặt tiền:
                        ${h.frontage_m ?? "—"} m

                        &nbsp;

                        Đường:
                        ${h.access_road_m ?? "—"} m

                        <br>

                        🧭 Hướng nhà:
                        ${esc(h.house_direction) || "—"}

                        <br>

                        📄 Pháp lý:
                        ${esc(h.legal_status) || "—"}

                        <br>

                        🛋️ Nội thất:
                        ${esc(h.furniture_state) || "—"}

                    </div>

                </article>

            `).join("");

    }
    catch (error) {

        status.textContent =
            "❌ Lỗi: " + error.message;

        console.error(error);
    }
}


/* =========================
   DỰ ĐOÁN GIÁ
========================= */

async function predict() {

    const status =
        document.getElementById("predictStatus");

    const result =
        document.getElementById("result");

    status.textContent =
        "Đang dự đoán...";

    result.textContent = "";


    /* 
       Model final_model.pkl của bạn
       CHỈ nhận 6 feature này
    */

    const data = {

        "Area": Number(
            document.getElementById("Area").value
        ),

        "Frontage": Number(
            document.getElementById("Frontage").value
        ),

        "Access Road": Number(
            document.getElementById("Access Road").value
        ),

        "Floors": Number(
            document.getElementById("Floors").value
        ),

        "Bedrooms": Number(
            document.getElementById("Bedrooms").value
        ),

        "Bathrooms": Number(
            document.getElementById("Bathrooms").value
        )
    };


    /* Kiểm tra dữ liệu */

    for (const key in data) {

        if (
            !Number.isFinite(data[key]) ||
            data[key] < 0
        ) {

            status.textContent =
                `❌ Giá trị ${key} không hợp lệ`;

            return;
        }
    }


    console.log(
        "Sending prediction data:",
        data
    );


    try {

        const response = await fetch(
            `${API_URL}/predict`,
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body: JSON.stringify(data)
            }
        );


        const responseText =
            await response.text();


        console.log(
            "Prediction HTTP Status:",
            response.status
        );

        console.log(
            "Prediction Response:",
            responseText
        );


        if (!responseText) {

            throw new Error(
                `Backend trả response rỗng ` +
                `(HTTP ${response.status})`
            );
        }


        let json;

        try {

            json =
                JSON.parse(responseText);

        }
        catch (e) {

            throw new Error(
                "Backend trả về dữ liệu không phải JSON: "
                + responseText.substring(0, 300)
            );
        }


        if (
            !response.ok ||
            !json.success
        ) {

            throw new Error(
                json.error ||
                `Backend HTTP ${response.status}`
            );
        }


        status.textContent =
            "✅ Dự đoán thành công";


        result.textContent =
            Number(
                json.predicted_price_billion_vnd
            ).toFixed(2)
            + " tỷ VNĐ";


    }
    catch (error) {

        status.textContent =
            "❌ Lỗi: " + error.message;

        console.error(
            "Prediction error:",
            error
        );
    }
}


/* =========================
   LOAD LOCATIONS
========================= */

async function loadLocations() {

    try {

        const response =
            await fetch(
                `${API_URL}/locations`
            );


        const text =
            await response.text();


        if (!text) {
            throw new Error(
                `Response rỗng (HTTP ${response.status})`
            );
        }


        const data =
            JSON.parse(text);


        if (
            data.success &&
            data.locations
        ) {

            const datalist =
                document.getElementById(
                    "locationList"
                );


            datalist.innerHTML =
                data.locations
                    .map(
                        loc =>
                            `<option value="${esc(loc)}">`
                    )
                    .join("");
        }

    }
    catch (error) {

        console.error(
            "Lỗi tải danh sách địa chỉ:",
            error.message
        );
    }
}


/* =========================
   KHỞI ĐỘNG
========================= */

document.addEventListener(
    "DOMContentLoaded",
    loadLocations
);