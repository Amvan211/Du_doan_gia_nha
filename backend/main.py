from pathlib import Path
import os
import re
import unicodedata
import joblib
import pandas as pd

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS


# ============================================================
# CONFIG
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "models" / "final_model.pkl"
DATASET_PATH = BASE_DIR / "dataset" / "dataset.csv"
FRONTEND_DIR = BASE_DIR / "web"


# ============================================================
# FLASK
# ============================================================

app = Flask(__name__)
CORS(app)

model = None


# ============================================================
# MODEL FEATURES
# ============================================================
#
# final_model.pkl của bạn được train với đúng 6 feature này.
#
# KHÔNG thêm:
# - House Direction
# - Balcony Direction
# - Legal Status
# - Furniture State
#
# ============================================================

FEATURES = [
    "Area",
    "Frontage",
    "Access Road",
    "Floors",
    "Bedrooms",
    "Bathrooms"
]


# ============================================================
# DATASET COLUMN ALIASES
# ============================================================

ALIASES = {

    "price": [
        "price",
        "gia",
        "gia nha",
        "house price",
        "price vnd",
        "price billion"
    ],

    "area": [
        "area",
        "dien tich",
        "dien tich m2",
        "dien tich m²"
    ],

    "address": [
        "address",
        "dia chi",
        "location",
        "diachi"
    ],

    "frontage": [
        "frontage",
        "mat tien"
    ],

    "access_road": [
        "access road",
        "duong vao",
        "road width"
    ],

    "floors": [
        "floors",
        "so tang",
        "number of floors"
    ],

    "bedrooms": [
        "bedrooms",
        "so phong ngu"
    ],

    "bathrooms": [
        "bathrooms",
        "so phong tam"
    ],

    "house_direction": [
        "house direction",
        "huong nha"
    ],

    "balcony_direction": [
        "balcony direction",
        "huong ban cong"
    ],

    "legal_status": [
        "legal status",
        "phap ly"
    ],

    "furniture_state": [
        "furniture state",
        "noi that"
    ]
}


# ============================================================
# NORMALIZE COLUMN NAME
# ============================================================

def normalize_name(value):

    value = str(value).strip().lower()

    value = unicodedata.normalize(
        "NFKD",
        value
    )

    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )

    value = value.replace("đ", "d")

    value = re.sub(
        r"[^a-z0-9]+",
        " ",
        value
    ).strip()

    return value


# ============================================================
# FIND DATASET COLUMN
# ============================================================

def find_column(df, key):

    normalized = {
        normalize_name(c): c
        for c in df.columns
    }

    # Exact match
    for alias in ALIASES[key]:

        normalized_alias = normalize_name(alias)

        if normalized_alias in normalized:
            return normalized[normalized_alias]

    # Substring match
    for col in df.columns:

        normalized_col = normalize_name(col)

        for alias in ALIASES[key]:

            normalized_alias = normalize_name(alias)

            if (
                normalized_alias in normalized_col
                or normalized_col in normalized_alias
            ):
                return col

    return None


# ============================================================
# PARSE NUMBER
# ============================================================

def parse_number(value):

    if value is None:
        return None

    if isinstance(value, float) and pd.isna(value):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    s = str(value).strip().lower()

    s = s.replace(",", "")
    s = s.replace(" ", "")

    match = re.search(
        r"[-+]?\d+(?:\.\d+)?",
        s
    )

    if not match:
        return None

    number = float(match.group())

    # Tỷ VNĐ
    if "tỷ" in s or "billion" in s:
        return number

    # Triệu VNĐ
    if "triệu" in s or "million" in s:
        return number / 1000

    # VND
    if number >= 1_000_000:
        return number / 1_000_000_000

    return number


# ============================================================
# LOAD DATASET
# ============================================================

def load_dataset():

    if not DATASET_PATH.exists():

        raise FileNotFoundError(
            f"Không tìm thấy dataset: "
            f"{DATASET_PATH}"
        )

    return pd.read_csv(DATASET_PATH)


# ============================================================
# LOAD MODEL
# ============================================================

def load_model():

    global model

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            f"Không tìm thấy model: "
            f"{MODEL_PATH}"
        )

    model = joblib.load(MODEL_PATH)

    print()
    print("=" * 60)
    print("MODEL LOADED")
    print("=" * 60)

    print("Model type:")
    print(type(model))

    print()

    print("Expected features:")
    print(FEATURES)

    print("=" * 60)
    print()


# ============================================================
# FRONTEND
# ============================================================

@app.route("/")
def home():

    return send_from_directory(
        FRONTEND_DIR,
        "index.html"
    )


@app.route("/<path:filename>")
def frontend_files(filename):

    return send_from_directory(
        FRONTEND_DIR,
        filename
    )


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():

    return jsonify({

        "success": True,

        "status": "ok",

        "model_loaded": model is not None,

        "dataset_exists": DATASET_PATH.exists(),

        "features": FEATURES

    })


# ============================================================
# PREDICT
# ============================================================

@app.post("/predict")
def predict():

    print()
    print("=" * 60)
    print("PREDICT REQUEST")
    print("=" * 60)

    # --------------------------------------------------------
    # Check model
    # --------------------------------------------------------

    if model is None:

        return jsonify({

            "success": False,

            "error": "Model chưa được load"

        }), 500


    # --------------------------------------------------------
    # Get JSON
    # --------------------------------------------------------

    data = request.get_json(
        silent=True
    )

    print("DATA RECEIVED:")
    print(data)


    if not isinstance(data, dict):

        return jsonify({

            "success": False,

            "error":
                "Body phải là JSON object"

        }), 400


    # --------------------------------------------------------
    # Check required features
    # --------------------------------------------------------

    missing_features = [

        feature

        for feature in FEATURES

        if feature not in data

    ]


    if missing_features:

        return jsonify({

            "success": False,

            "error":
                "Thiếu feature",

            "missing":
                missing_features

        }), 400


    # --------------------------------------------------------
    # Create input dataframe
    # --------------------------------------------------------

    try:

        row = {

            "Area":
                float(data["Area"]),

            "Frontage":
                float(data["Frontage"]),

            "Access Road":
                float(data["Access Road"]),

            "Floors":
                float(data["Floors"]),

            "Bedrooms":
                float(data["Bedrooms"]),

            "Bathrooms":
                float(data["Bathrooms"])

        }


        X = pd.DataFrame(
            [row],
            columns=FEATURES
        )


        print()
        print("INPUT DATAFRAME:")
        print(X)

        print()
        print("INPUT FEATURES:")
        print(
            X.columns.tolist()
        )


        # ----------------------------------------------------
        # Prediction
        # ----------------------------------------------------

        prediction = model.predict(X)[0]

        prediction = float(
            prediction
        )


        print()
        print("PREDICTION:")
        print(prediction)

        print("=" * 60)


        return jsonify({

            "success": True,

            "predicted_price_billion_vnd":
                round(prediction, 4),

            "unit":
                "billion VND"

        })


    except Exception as exc:

        print()
        print("PREDICT ERROR:")
        print(type(exc).__name__)
        print(str(exc))

        print("=" * 60)


        return jsonify({

            "success": False,

            "error": str(exc)

        }), 400


# ============================================================
# HOUSE SEARCH
# ============================================================

@app.get("/houses")
def houses():

    try:

        df = load_dataset()

    except Exception as exc:

        return jsonify({

            "success": False,

            "error": str(exc)

        }), 500


    # --------------------------------------------------------
    # Find columns
    # --------------------------------------------------------

    col = {

        key:
            find_column(df, key)

        for key in ALIASES

    }


    # --------------------------------------------------------
    # Create working dataframe
    # --------------------------------------------------------

    work = df.copy()


    numeric_keys = [

        "price",
        "area",
        "frontage",
        "access_road",
        "floors",
        "bedrooms",
        "bathrooms"

    ]


    for key in numeric_keys:

        if col[key]:

            work[f"__{key}"] = (
                work[col[key]]
                .apply(parse_number)
            )


    # --------------------------------------------------------
    # Query helpers
    # --------------------------------------------------------

    def qfloat(name):

        value = request.args.get(name)

        if value in (None, ""):
            return None

        try:

            return float(value)

        except ValueError:

            return None


    def qint(name):

        value = request.args.get(name)

        if value in (None, ""):
            return None

        try:

            return int(
                float(value)
            )

        except ValueError:

            return None


    # --------------------------------------------------------
    # Numeric filters
    # --------------------------------------------------------

    filters = {

        "min_price":
            qfloat("min_price"),

        "max_price":
            qfloat("max_price"),

        "min_area":
            qfloat("min_area"),

        "max_area":
            qfloat("max_area"),

        "min_frontage":
            qfloat("min_frontage"),

        "min_access_road":
            qfloat("min_access_road"),

        "min_floors":
            qint("min_floors"),

        "min_bedrooms":
            qint("min_bedrooms"),

        "min_bathrooms":
            qint("min_bathrooms")

    }


    for key, value in filters.items():

        if value is None:
            continue


        field = (
            "__"
            + key.replace(
                "min_",
                ""
            )
            .replace(
                "max_",
                ""
            )
        )


        if field not in work.columns:
            continue


        if key.startswith("min_"):

            work = work[
                work[field]
                .fillna(float("-inf"))
                >= value
            ]

        else:

            work = work[
                work[field]
                .fillna(float("inf"))
                <= value
            ]


    # --------------------------------------------------------
    # Text filters
    # --------------------------------------------------------

    text_filters = {

        "location":
            "address",

        "house_direction":
            "house_direction",

        "balcony_direction":
            "balcony_direction",

        "legal_status":
            "legal_status",

        "furniture_state":
            "furniture_state"

    }


    for query_key, data_key in text_filters.items():

        value = request.args.get(
            query_key,
            ""
        ).strip()


        if (
            value
            and col[data_key]
        ):

            mask = (

                work[col[data_key]]
                .astype(str)
                .str.contains(
                    re.escape(value),
                    case=False,
                    na=False
                )

            )

            work = work[mask]


    # --------------------------------------------------------
    # Limit
    # --------------------------------------------------------

    limit = qint("limit") or 20

    limit = max(
        1,
        min(limit, 100)
    )


    # --------------------------------------------------------
    # Convert records
    # --------------------------------------------------------

    records = []


    for _, row in work.head(limit).iterrows():

        item = {

            "price_billion_vnd":
                row.get("__price"),

            "area_m2":
                row.get("__area"),

            "address":
                (
                    str(row[col["address"]])
                    if col["address"]
                    else ""
                ),

            "frontage_m":
                row.get("__frontage"),

            "access_road_m":
                row.get("__access_road"),

            "floors":
                row.get("__floors"),

            "bedrooms":
                row.get("__bedrooms"),

            "bathrooms":
                row.get("__bathrooms"),

            "house_direction":
                (
                    str(
                        row[
                            col["house_direction"]
                        ]
                    )
                    if col["house_direction"]
                    else ""
                ),

            "balcony_direction":
                (
                    str(
                        row[
                            col["balcony_direction"]
                        ]
                    )
                    if col["balcony_direction"]
                    else ""
                ),

            "legal_status":
                (
                    str(
                        row[
                            col["legal_status"]
                        ]
                    )
                    if col["legal_status"]
                    else ""
                ),

            "furniture_state":
                (
                    str(
                        row[
                            col["furniture_state"]
                        ]
                    )
                    if col["furniture_state"]
                    else ""
                )

        }


        # NaN -> None

        item = {

            key:
                (
                    None
                    if pd.isna(value)
                    else value
                )

            for key, value
            in item.items()

        }


        records.append(item)


    # --------------------------------------------------------
    # Response
    # --------------------------------------------------------

    return jsonify({

        "success": True,

        "count":
            len(records),

        "total_after_filter":
            int(len(work)),

        "filters":
            filters,

        "houses":
            records

    })


# ============================================================
# LOCATIONS
# ============================================================

@app.get("/locations")
def locations():

    try:

        df = load_dataset()

        col = find_column(
            df,
            "address"
        )


        if not col:

            return jsonify({

                "success": False,

                "locations": []

            })


        provinces = (

            df[col]
            .dropna()
            .apply(
                lambda x:
                str(x)
                .split(",")[-1]
                .strip()
            )

        )


        top_provinces = (

            provinces
            .value_counts()
            .head(100)
            .index
            .astype(str)
            .tolist()

        )


        return jsonify({

            "success": True,

            "locations":
                top_provinces

        })


    except Exception as exc:

        return jsonify({

            "success": False,

            "error": str(exc)

        }), 500


# ============================================================
# START SERVER
# ============================================================

if __name__ == "__main__":

    print()
    print("=" * 60)
    print("VIETNAM HOUSE PRICE PREDICTION SYSTEM")
    print("=" * 60)

    print()
    print("BASE DIR:")
    print(BASE_DIR)

    print()
    print("MODEL:")
    print(MODEL_PATH)

    print()
    print("DATASET:")
    print(DATASET_PATH)

    print()
    print("FRONTEND:")
    print(FRONTEND_DIR)

    print()
    print("FEATURES:")
    print(FEATURES)

    print()

    # Load model
    load_model()

    # Start Flask
    app.run(

        host=os.getenv(
            "FLASK_HOST",
            "0.0.0.0"
        ),

        port=int(
            os.getenv(
                "FLASK_PORT",
                "5000"
            )
        ),

        debug=True

    )