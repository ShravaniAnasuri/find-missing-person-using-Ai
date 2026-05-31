import os
import pickle
import json
import traceback
import warnings
from collections import defaultdict

import pandas as pd
import numpy as np

warnings.filterwarnings(action="ignore")


from pages.helper import db_queries


def get_public_cases_data(status="NF"):
    try:
        result = db_queries.fetch_public_cases(
            train_data=True, status=status, exclude_duplicates=True
        )
        d1 = pd.DataFrame(result, columns=["label", "face_mesh"])
        d1["face_mesh"] = d1["face_mesh"].apply(lambda x: json.loads(x))
        d2 = pd.DataFrame(d1.pop("face_mesh").values.tolist(), index=d1.index).rename(
            columns=lambda x: "fm_{}".format(x + 1)
        )
        df = d1.join(d2)
        # Ensure all columns except label are float
        for col in df.columns:
            if col != "label":
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df

    except Exception as e:
        traceback.print_exc()
        return None


def get_registered_cases_data(status="All"):
    try:
        from pages.helper.db_queries import engine, RegisteredCases
        import pandas as pd
        import json
        from sqlmodel import Session, select

        with Session(engine) as session:
            result = session.exec(
                select(
                    RegisteredCases.id,
                    RegisteredCases.face_mesh,
                    RegisteredCases.status,
                )
            ).all()
            d1 = pd.DataFrame(result, columns=["label", "face_mesh", "status"])
            if status and status != "All":
                d1 = d1[d1["status"] == status]
            d1["face_mesh"] = d1["face_mesh"].apply(lambda x: json.loads(x))
            d2 = pd.DataFrame(
                d1.pop("face_mesh").values.tolist(), index=d1.index
            ).rename(columns=lambda x: "fm_{}".format(x + 1))
            df = d1.join(d2)
            # Ensure all columns except label and status are float
            for col in df.columns:
                if col not in ["label", "status"]:
                    df[col] = pd.to_numeric(df[col], errors="coerce")
            return df
    except Exception as e:
        traceback.print_exc()
        return None


from sklearn.neighbors import KNeighborsClassifier


def find_best_registered_match(face_mesh, distance_threshold=3):
    registered_cases_df = get_registered_cases_data(status="All")
    if registered_cases_df is None or len(registered_cases_df) == 0:
        return None

    original_reg_labels = registered_cases_df["label"].tolist()
    original_reg_statuses = registered_cases_df["status"].tolist()
    reg_features = registered_cases_df.drop(columns=["label", "status"]).values.astype(float)

    if len(reg_features) == 0:
        return None

    numeric_labels = list(range(len(reg_features)))
    knn = KNeighborsClassifier(n_neighbors=1, algorithm="ball_tree", weights="distance")
    knn.fit(reg_features, numeric_labels)

    face_encoding = np.array(face_mesh).astype(float)
    if face_encoding.ndim != 1:
        face_encoding = face_encoding.flatten()

    try:
        closest_distances = knn.kneighbors([face_encoding])[0][0]
        closest_distance = float(np.min(closest_distances))
    except Exception:
        return None

    if closest_distance > distance_threshold:
        return None

    predicted_idx = knn.predict([face_encoding])[0]
    return {
        "registered_case_id": original_reg_labels[predicted_idx],
        "registered_case_status": original_reg_statuses[predicted_idx],
        "distance": closest_distance,
    }


def match(distance_threshold=3):
    active_matches = defaultdict(list)
    duplicate_matches = defaultdict(list)
    public_cases_df = get_public_cases_data()
    registered_cases_df = get_registered_cases_data()

    if public_cases_df is None or registered_cases_df is None:
        return {"status": False, "message": "Couldn't connect to database"}
    if len(public_cases_df) == 0 or len(registered_cases_df) == 0:
        return {"status": False, "message": "No public or registered cases found"}

    original_reg_labels = registered_cases_df["label"].tolist()
    original_reg_statuses = registered_cases_df["status"].tolist()
    original_pub_labels = public_cases_df["label"].tolist()

    reg_features = registered_cases_df.drop(columns=["label", "status"]).values.astype(float)

    numeric_labels = list(range(len(reg_features)))
    knn = KNeighborsClassifier(n_neighbors=1, algorithm="ball_tree", weights="distance")
    knn.fit(reg_features, numeric_labels)

    for enum_idx, (_, row) in enumerate(public_cases_df.iterrows()):
        pub_label = original_pub_labels[enum_idx]
        face_encoding = np.array(row[1:]).astype(float)

        try:
            closest_distances = knn.kneighbors([face_encoding])[0][0]
            closest_distance = np.min(closest_distances)

            if closest_distance <= distance_threshold:
                predicted_idx = knn.predict([face_encoding])[0]
                reg_label = original_reg_labels[predicted_idx]
                reg_status = original_reg_statuses[predicted_idx]

                if reg_status == "F":
                    db_queries.mark_public_case_duplicate(
                        pub_label,
                        "Person already marked as found earlier.",
                        reg_status,
                    )
                    duplicate_matches[reg_label].append((pub_label, float(closest_distance)))
                else:
                    active_matches[reg_label].append((pub_label, float(closest_distance)))
        except Exception:
            continue

    return {
        "status": True,
        "result": active_matches,
        "matches": active_matches,
        "duplicates": duplicate_matches,
    }


if __name__ == "__main__":
    result = match()
    print(result)
