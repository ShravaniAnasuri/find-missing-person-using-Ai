# Placement Interview Preparation: Missing Person Identification System

This document prepares you to explain this project as a candidate in a campus placement interview. It is written from the viewpoint of a senior software engineer and interviewer.

Scope note: this document covers source, config, scripts, and important runtime artifacts. It intentionally excludes virtual environments, uploaded demo images/videos, caches, `__pycache__`, and binary model/database internals from line-by-line explanation.

## 1. Project Elevator Pitch

This project is a Python and Streamlit based missing person identification system. Officers can register missing person cases with photos. Public users can submit sightings with photos or videos. The system extracts face landmarks using MediaPipe, stores them in SQLite using SQLModel, compares registered and public faces using KNN from scikit-learn, and optionally sends email notifications through SMTP when a match is found.

## 2. Actual Technology Stack

| Area | Technology | Why It Is Used |
|---|---|---|
| Language | Python | Main application, ML, computer vision, database logic |
| UI | Streamlit | Fast Python web interface without separate frontend/backend |
| Authentication | streamlit-authenticator, YAML, bcrypt hashes | Login and role based access for Admin/Officer |
| Face detection | MediaPipe Face Landmarker | Extracts 468 face landmarks |
| Image/video processing | PIL, NumPy, OpenCV | Reads images, converts arrays, samples video frames |
| ML matching | scikit-learn KNeighborsClassifier | Finds nearest registered face vector |
| Data handling | Pandas, NumPy, JSON | Converts stored landmarks into ML feature tables |
| Database | SQLite | Local file database |
| ORM | SQLModel | Python models mapped to SQLite tables |
| Map | Folium, streamlit-folium | Shows case density by city |
| Email | smtplib, MIME | Sends match notifications via SMTP |

Important: YOLO is not used in the current codebase. If asked, explain that YOLO is an object detection model, while this project uses MediaPipe face landmarks for face matching.

## 3. High-Level Architecture

```text
Officer/Admin
  |
  v
Home.py / pages/*
  |
  v
Helper modules
  |
  +--> MediaPipe face landmark extraction
  +--> SQLModel database access
  +--> KNN matching
  +--> Folium maps
  +--> SMTP email
  |
  v
SQLite database + resources folder
```

Public flow:

```text
Public user
  |
  v
mobile_app.py
  |
  v
Upload image/video
  |
  v
MediaPipe/OpenCV
  |
  v
PublicSubmissions table
  |
  v
Optional duplicate/match check
```

## 4. File-by-File Interview Notes

### `Home.py`

Purpose: Entry point for the officer/admin Streamlit portal. Handles login, initializes the database, creates dashboard metrics, and displays a city map.

When it executes: When you run `streamlit run Home.py`.

Inputs: `login_config.yml`, Streamlit login form fields, SQLite records.

Outputs: Login UI, dashboard metrics, map, session state values.

Dependencies: `yaml`, `streamlit`, `streamlit_authenticator`, `pages.helper.db_queries`, `folium`, `streamlit_folium`.

Technologies used: Streamlit, YAML, SQLite/SQLModel, Folium.

Important logic: database initialization with `db_queries.create_db()`, config loading, authenticator setup, login state management, role badge, found/not-found metrics, city map rendering.

Beginner line-by-line explanation:
- Lines 1-6 import libraries and helper modules.
- Lines 9-13 create the database tables and initialize login state.
- Lines 15-20 read `login_config.yml`; app stops if config is missing.
- Lines 22-27 create the Streamlit Authenticator object.
- Lines 30-92 inject custom CSS and login page HTML.
- Line 95 renders the actual login form.
- Lines 98-136 run only after successful login and store user/role in session state.
- Lines 138-145 fetch found and not-found counts.
- Lines 150-260 build a city coordinate dictionary and render a Folium map.
- Final branches show access/login errors.

Technical explanation: `Home.py` is a Streamlit page script, so it reruns top-to-bottom on every interaction. Persistent values are stored in `st.session_state`. It uses a YAML based credential store and role metadata. The dashboard queries SQLite through `db_queries`, then visualizes aggregated city counts using Folium markers.

### `mobile_app.py`

Purpose: Public portal where any user can report a sighting through image or video upload.

When it executes: When you run `streamlit run mobile_app.py`.

Inputs: Uploaded image/video, public user name, mobile number, email, location, birth marks.

Outputs: New `PublicSubmissions` database records and UI success/error messages.

Dependencies: `os`, `uuid`, `json`, `tempfile`, `streamlit`, `db_queries`, `match_algo`, `PublicSubmissions`, image/video helpers from `utils.py`.

Technologies used: Streamlit, MediaPipe, OpenCV, SQLite, JSON.

Important logic: image upload flow, video upload flow, face landmark extraction, public submission creation, duplicate check if the person is already found.

Beginner line-by-line explanation:
- Lines 1-13 import modules and helpers.
- Lines 15-31 set page title, upload mode, columns, and temporary variables.
- Lines 34-107 handle image upload, save file, detect face, validate form, and save one public case.
- Lines 109-219 handle video upload, extract unique faces from sampled frames, validate form, and save multiple public cases.

Technical explanation: The file separates image and video flows using a radio button. Image mode stores one set of landmarks. Video mode uses OpenCV to read frames, MediaPipe to extract landmarks, and cosine distance to avoid duplicate faces from the same video.

### `pages/1_Register New Case.py`

Purpose: Lets logged-in officers/admins register a missing person case.

When it executes: When the user opens the Streamlit page "Register New Case".

Inputs: Uploaded photo and case form fields.

Outputs: A new `RegisteredCases` row and uploaded image in `resources/`.

Dependencies: `os`, `uuid`, `json`, `streamlit`, `RegisteredCases`, `db_queries`, `image_obj_to_numpy`, `detect_all_faces`, `draw_face_boxes`.

Technologies used: Streamlit, MediaPipe, PIL, SQLModel, SQLite.

Important logic: login guard, image upload, face detection, multiple-face selection, validation, record creation.

Beginner line-by-line explanation:
- Lines 1-8 import modules.
- Lines 10-18 configure page and check login.
- Lines 20-94 handle uploaded image, generate UUID, save image, detect faces, and cache results in `st.session_state`.
- Lines 96-116 show detected face boxes and allow selection when multiple faces are found.
- Lines 121-183 render and validate the registration form.
- Lines 154-177 create a `RegisteredCases` object and save it.

Technical explanation: This page uses Streamlit session state to prevent repeated face detection on every rerun. It stores the selected face mesh as JSON, while the original image is saved under the same UUID in `resources/`.

### `pages/2_All Cases.py`

Purpose: Displays registered cases and public submissions, with pagination, details, edit/delete/admin actions, and optional email resend.

When it executes: When a logged-in user opens the "All Cases" page.

Inputs: Login role, selected filters, button actions, SQLite rows.

Outputs: Tables/details in UI, updates/deletes/resend email actions.

Dependencies: `streamlit`, `pandas`, `db_queries`, `emailer`.

Technologies used: Streamlit, Pandas, SQLite, SMTP.

Important functions:
- `_reset_page()`: resets pagination state.
- `case_viewer()`: displays a registered case and actions.
- `public_case_viewer()`: displays a public submission.
- `paginate()`: slices rows for page navigation.

Beginner line-by-line explanation:
- Lines 1-6 import libraries and define constants.
- Lines 9-15 reset pagination.
- Lines 17-104 show registered case details and admin actions.
- Lines 106-132 show public case details.
- Lines 134-154 paginate rows.
- Remaining lines build tabs/filters/tables, call viewers, and protect admin-only actions.

Technical explanation: This page is the main data management surface. It demonstrates Streamlit state, role-based UI decisions, SQLModel query wrappers, and defensive display of image/database content.

### `pages/3_Match Cases.py`

Purpose: Lets admins trigger the matching process between public sightings and registered missing cases.

When it executes: When an admin opens "Match Cases" and clicks Refresh.

Inputs: Registered case vectors, public submission vectors, admin click.

Outputs: Match results, database status updates, optional email notifications.

Dependencies: `streamlit`, `db_queries`, `match_algo`, `train_model`, `emailer`.

Technologies used: Streamlit, scikit-learn KNN, SQLite, SMTP.

Important functions:
- `confidence_from_distance(distance)`: converts distance into confidence percentage.
- `case_viewer(registered_case_id, public_case_id, confidence)`: updates and displays matched case.

Beginner line-by-line explanation:
- Lines 1-7 import modules and define distance threshold.
- Lines 10-12 convert KNN distance to a percentage.
- Lines 15-73 display match details, update status, show image, send email if confidence is high.
- Lines 76-117 check login/role and run training plus matching on button click.

Technical explanation: Admin action triggers model refresh and nearest-neighbor search. Matches below the distance threshold are treated as found. Strong matches may send notification emails.

### `pages/4_Help.py`

Purpose: Provides help text and diagnostics for users/admins.

When it executes: When user opens the Help page.

Inputs: Login/session state and email config status.

Outputs: Help information and SMTP configuration status.

Dependencies: `streamlit`, `db_queries`, `emailer`.

Technologies used: Streamlit, SMTP diagnostics.

Important logic: explains roles, workflow, and email config status.

Beginner line-by-line explanation:
- Lines 1-2 import dependencies.
- Middle block renders headings and help instructions.
- Email diagnostic section calls `emailer.get_email_config_status()`.

Technical explanation: This is mostly presentation logic but helps interviewers see that the system includes operational diagnostics.

### `pages/5_Map.py`

Purpose: Dedicated map view of found/not-found cases by city.

When it executes: When user opens the Map page.

Inputs: Case city/status counts from database.

Outputs: Folium map and city summary.

Dependencies: `streamlit`, `db_queries`, optional `folium`, `streamlit_folium`.

Technologies used: Streamlit, Folium, SQLite.

Important logic: fixed city coordinate dictionary, marker color based on unresolved cases, summary table.

Beginner line-by-line explanation:
- Lines 1-2 import modules.
- Early lines check login and set title.
- Main block defines city coordinates.
- Database count data is mapped to markers.
- Final block displays map and table.

Technical explanation: This page converts aggregate database results into geospatial UI markers. It is not geocoding dynamically; it uses a predefined city-to-coordinate dictionary.

### `pages/helper/data_models.py`

Purpose: Defines database table models.

When it executes: Imported by database and page modules; classes are used when creating/querying records.

Inputs: Python field values when creating objects.

Outputs: SQLModel metadata and table rows.

Dependencies: `uuid4`, `datetime`, `Optional`, `SQLModel`, `Field`.

Technologies used: Python OOP, SQLModel, SQLite schema.

Important classes:
- `PublicSubmissions`: public sighting table.
- `RegisteredCases`: missing person registered case table.

Beginner line-by-line explanation:
- Lines 1-4 import typing, UUID, datetime, and SQLModel tools.
- Lines 7-24 define public submissions: id, submitter, face mesh, location, mobile, email, status, duplicate flags, timestamp.
- Lines 27-51 define registered cases: id, officer, person details, complainant details, face mesh, city, status, matched public submission.
- Final block prevents accidental runtime behavior.

Technical explanation: Each class extends `SQLModel` with `table=True`, so fields map to SQLite columns. UUID strings are used as primary keys. Face landmarks are stored as JSON strings.

### `pages/helper/db_queries.py`

Purpose: Central database access layer.

When it executes: Imported by pages and scripts whenever data is read or written.

Inputs: SQLModel objects, case IDs, filters, update dictionaries.

Outputs: Database rows, counts, commits, updated/deleted records.

Dependencies: `os`, `sqlite3`, `SQLModel`, `create_engine`, `Session`, `select`, data models.

Technologies used: SQLModel, SQLite, Python functions.

Important functions: `create_db`, `_migrate_db`, `register_new_case`, `fetch_registered_cases`, `fetch_public_cases`, `get_training_data`, `new_public_case`, `update_found_status`, `get_case_counts_by_city`, `delete_registered_case`, `update_registered_case`, `mark_public_case_duplicate`.

Beginner line-by-line explanation:
- Lines 1-8 import database tools and models.
- Lines 10-16 configure SQLite engine and create tables.
- Lines 18-39 add missing columns to older SQLite databases.
- Lines 42-70 insert and fetch registered cases.
- Lines 72-131 fetch public submissions in different modes.
- Lines 133-191 fetch training/detail/list data.
- Lines 193-209 mark matched registered and public records as found.
- Lines 211-238 return dashboard counts and city counts.
- Lines 240-276 delete/update/mark duplicate records.

Technical explanation: This is the persistence boundary. It hides SQLModel session handling from UI files and provides safer named operations for database reads/writes.

### `pages/helper/utils.py`

Purpose: Computer vision helper module for image conversion, face detection, drawing boxes, video frame processing, and duplicate face filtering.

When it executes: Imported by registration, public portal, and bulk upload scripts.

Inputs: Uploaded image objects, NumPy image arrays, video file paths.

Outputs: Face landmark vectors, annotated images, unique face lists.

Dependencies: `os`, `urllib.request`, `cv2`, `PIL`, `numpy`, `streamlit`, `mediapipe`.

Technologies used: MediaPipe, OpenCV, PIL, NumPy, Streamlit.

Important functions: `_ensure_model`, `_ensure_model_silent`, `_build_detector`, `_normalize_image`, `image_obj_to_numpy`, `detect_all_faces`, `draw_face_boxes`, `extract_face_mesh_landmarks`, `extract_face_mesh_from_frame`, `_cosine_distance`, `extract_unique_faces_from_video`.

Beginner line-by-line explanation:
- Lines 1-14 import CV/image/model dependencies.
- Lines 16-19 define model file path and remote URL.
- Lines 21-30 download the MediaPipe model if missing.
- Lines 32-41 build a MediaPipe face detector.
- Lines 43-51 normalize image shape/type.
- Lines 53-57 convert uploaded image to NumPy RGB.
- Lines 59-108 detect faces and produce landmarks plus bounding boxes.
- Lines 111-166 draw boxes and labels.
- Lines 169-187 extract one face for simple flows.
- Lines 190-205 extract one face from a video frame silently.
- Lines 207-213 compute cosine distance.
- Lines 215-248 sample video frames and keep only unique faces.

Technical explanation: MediaPipe returns normalized 3D landmarks. The system flattens them into a vector of 1404 numbers. OpenCV reads videos in BGR format, converted to RGB before MediaPipe detection.

### `pages/helper/match_algo.py`

Purpose: Converts stored face meshes into ML feature tables and performs KNN matching.

When it executes: During public duplicate checks and admin match refresh.

Inputs: Face mesh JSON records from database and incoming face mesh vectors.

Outputs: Match dictionaries, duplicate markers, active match results.

Dependencies: `json`, `traceback`, `warnings`, `defaultdict`, `pandas`, `numpy`, `KNeighborsClassifier`, `db_queries`.

Technologies used: Pandas, NumPy, scikit-learn KNN, SQLite.

Important functions: `get_public_cases_data`, `get_registered_cases_data`, `find_best_registered_match`, `match`.

Beginner line-by-line explanation:
- Lines 1-14 import data and ML libraries.
- Lines 17-37 load public submissions and expand landmarks into columns.
- Lines 39-72 load registered cases and expand landmarks into columns.
- Lines 75-109 find closest registered case for one submitted face.
- Lines 112-166 compare all public records against registered records and group matches.

Technical explanation: Face vectors become feature matrices. KNN with `n_neighbors=1` finds the closest registered case. The threshold controls whether "closest" is close enough to count as a match.

### `pages/helper/train_model.py`

Purpose: Builds and caches a KNN classifier for a user's active registered cases.

When it executes: When admin refreshes matching.

Inputs: Registered case face vectors for a user.

Outputs: `classifier.pkl`, `classifier_cache.txt`, status dictionary.

Dependencies: `os`, `json`, `pickle`, `traceback`, `pandas`, `LabelEncoder`, `KNeighborsClassifier`, `db_queries`.

Technologies used: scikit-learn, Pandas, Pickle.

Important functions: `_get_db_row_count`, `get_train_data`, `train`.

Beginner line-by-line explanation:
- Lines 1-10 import dependencies.
- Lines 13-20 count rows for cache validation.
- Lines 22-43 load training data and convert JSON landmarks to feature columns.
- Lines 46-105 train KNN, cache it, or skip training if cache is valid.

Technical explanation: The model cache avoids unnecessary training. Labels are encoded because scikit-learn classifiers expect numeric labels internally.

### `pages/helper/emailer.py`

Purpose: Sends email notifications when a match is found.

When it executes: Called from match and all-cases pages.

Inputs: SMTP environment variables, recipient email, case details.

Outputs: Sent email or failure boolean.

Dependencies: `os`, `smtplib`, `MIMEMultipart`, `MIMEText`.

Technologies used: SMTP, environment variables, MIME email.

Important functions: `_load_dotenv_if_present`, `get_email_config_status`, `send_email`, `send_match_notification`.

Beginner line-by-line explanation:
- Lines 1-13 document and import email libraries.
- Lines 17-30 manually load simple `.env` values.
- Lines 32-59 report missing SMTP settings.
- Lines 62-91 send one email.
- Lines 94-155 build a match notification and send it to complainant/fallback recipients.

Technical explanation: The module avoids requiring `python-dotenv` by reading `.env` manually. It uses TLS SMTP login and sends plain-text notifications.

### `pages/helper/streamlit_helpers.py`

Purpose: Reusable Streamlit helper decorators/messages.

When it executes: When imported; currently not heavily used by main pages.

Inputs: Wrapped functions and messages.

Outputs: Access control behavior and UI messages.

Dependencies: `streamlit`, `functools.wraps`.

Technologies used: Python decorators, Streamlit.

Important functions: `require_login`, `show_success`, `show_error`, `show_warning`.

Beginner line-by-line explanation:
- Lines 1-2 import Streamlit and decorator support.
- Lines 5-18 define a decorator that blocks unauthenticated users.
- Lines 21-30 wrap Streamlit success/error/warning calls.

Technical explanation: This file is a candidate for refactoring repeated login checks across pages.

### `pages/helper/model_cache.py`

Purpose: Empty placeholder file.

When it executes: It does not execute meaningful code.

Inputs/Outputs/Dependencies/Technologies: None currently.

Important functions: None.

Beginner explanation: The file exists but has zero lines. It may have been intended for future classifier cache management.

Technical explanation: Safe to delete or implement later if cache logic is moved out of `train_model.py`.

### `scripts/bulk_upload.py`

Purpose: Seeds demo registered cases and public submissions from image folders.

When it executes: Manually via `python scripts/bulk_upload.py`.

Inputs: Image files under `scripts/bulk_data/reported` and `scripts/bulk_data/publicly_seen`.

Outputs: Rows in SQLite and copied images in `resources/`.

Dependencies: `argparse`, `json`, `os`, `random`, `sys`, `uuid`, `datetime`, `Path`, `PIL`, `numpy`, data models, `db_queries`, MediaPipe helpers.

Technologies used: Python scripting, PIL, NumPy, MediaPipe, SQLModel.

Important functions: `_random_name`, `_random_mobile`, `_random_aadhaar`, `_random_area`, `_random_last_seen`, `_load_image_as_numpy`, `_image_files`, `upload_reported`, `upload_publicly_seen`, `main`.

Beginner line-by-line explanation:
- Early lines import dependencies and patch `sys.path`.
- Constant sections define demo data pools.
- Helper functions generate fake names, mobiles, Aadhaar numbers, locations, and load images.
- `upload_reported` creates registered case rows.
- `upload_publicly_seen` creates public submission rows.
- `main` parses CLI args and runs the selected upload flow.

Technical explanation: This is a data seeding utility, not app runtime code. It shares the same database and face extraction pipeline as the app.

### `scripts/download_celebrity_images.py`

Purpose: Downloads demo celebrity images for bulk upload.

When it executes: Manually via script command.

Inputs: CLI destination and DuckDuckGo search results.

Outputs: Downloaded image files in bulk data folders.

Dependencies: `argparse`, `io`, `time`, `random`, `Path`, `requests`, `PIL.Image`, `duckduckgo_search.DDGS`.

Technologies used: HTTP requests, PIL validation, DuckDuckGo image search.

Important functions: `_safe_filename`, `_download_image`, `_search_images`, `download_for_folder`, `main`.

Beginner explanation: It searches images, downloads them, validates with PIL, and saves a small number per person.

Technical explanation: Useful for demo data only. Not suitable for production due to copyright/privacy concerns.

### Other Scripts

`scripts/check_public_submissions.py`: Debug script that opens SQLite and prints public submission information.

`scripts/manual_match_latest.py`: Manual vector comparison for latest records using NumPy distances.

`scripts/mark_found.py`: Small direct SQLite script to mark records found.

`scripts/retro_mark_duplicates.py`: Backfills duplicate flags for existing data.

`scripts/test_match_latest.py`: Tests matching behavior for latest public submission.

`tmp_debug_match.py`: Root-level temporary debug script for manual matching.

Beginner explanation: These scripts are not part of the main UI. They help test, debug, and repair database state.

Technical explanation: They use direct SQLite/NumPy access and bypass some app-level abstractions, so they should be used carefully.

### `utils/email_sender.py`

Purpose: Older/simple email helper.

When it executes: Only if imported and `send_email()` is called.

Inputs: Environment variables and email body fields.

Outputs: Sends email through SMTP.

Dependencies: `smtplib`, `os`, `MIMEText`, `dotenv.load_dotenv`.

Technologies used: SMTP, dotenv.

Important function: `send_email`.

Beginner explanation: Loads `.env`, creates a message, logs into SMTP, sends mail.

Technical explanation: This overlaps with `pages/helper/emailer.py`; the project should standardize on one email module.

### Config and Data Files

`requirements.txt`: Python package list. Used by `pip install -r requirements.txt`.

`login_config.yml`: Stores users, roles, bcrypt password hashes, cookie config.

`.env`: Stores SMTP secrets. Should not be committed with real credentials.

`.gitignore`: Prevents selected files from being tracked by Git.

`.deepsource.toml`: Static analysis configuration.

`.vscode/settings.json`: Editor settings.

`.github/FUNDING.yml`: GitHub funding metadata.

`README.md`: Project overview, setup, features, and demo instructions.

`ABC How to run the project.txt`: Local run instructions.

`classifier_cache.txt`: Cache metadata for trained model.

`registered_cases.csv` and `registered_cases (1).csv`: CSV data artifacts, not core app runtime.

`sqlite_database.db` and `.bak`: SQLite database and backup.

`face_landmarker.task`: MediaPipe model file.

`classifier.pkl`: Pickled classifier cache.

## 5. Top 20 Campus Placement Questions With Ideal Answers

1. What problem does your project solve?
Ideal answer: It helps officers register missing person cases and match public sighting submissions using face landmarks, reducing manual photo comparison.

2. What is the tech stack?
Ideal answer: Python, Streamlit, MediaPipe, OpenCV, scikit-learn KNN, SQLModel, SQLite, Folium, and optional SMTP email.

3. Why Streamlit instead of React?
Ideal answer: The project is AI-heavy and Python-centric. Streamlit lets us build a usable UI directly in Python without a separate frontend/backend.

4. How does face matching work?
Ideal answer: MediaPipe extracts 468 face landmarks with x/y/z coordinates. These 1404 values are stored as vectors. KNN compares public vectors against registered case vectors.

5. Is this face recognition?
Ideal answer: It is landmark-based face matching, not a deep face recognition embedding system like FaceNet. It compares facial geometry vectors.

6. What database do you use?
Ideal answer: SQLite with SQLModel. SQLite is enough for a local prototype, and SQLModel gives typed Python models and query helpers.

7. What are the main tables?
Ideal answer: `RegisteredCases` stores missing person reports. `PublicSubmissions` stores public sightings.

8. What happens when an officer registers a case?
Ideal answer: The image is uploaded, face landmarks are extracted, form data is validated, the image is saved in `resources`, and the case is inserted into SQLite.

9. What happens when a public user submits a video?
Ideal answer: OpenCV reads frames at intervals, MediaPipe extracts faces, cosine distance filters repeated faces, and each unique face is stored as a public submission.

10. Why KNN?
Ideal answer: KNN is simple and effective for nearest-vector lookup in a small dataset. It does not need complex training and is easy to explain.

11. What is the distance threshold?
Ideal answer: It is the maximum KNN distance accepted as a match. A lower threshold reduces false positives but may miss true matches.

12. How do you avoid duplicate video faces?
Ideal answer: The code computes cosine distance between extracted face vectors and stores only sufficiently different faces.

13. How is authentication handled?
Ideal answer: `streamlit-authenticator` reads credentials from `login_config.yml`, validates bcrypt password hashes, and stores login state in Streamlit session state.

14. What roles exist?
Ideal answer: Admin and Officer. Admin can trigger matching and perform more management actions; officers mainly register and view their own cases.

15. How are emails sent?
Ideal answer: SMTP credentials are loaded from `.env` or environment variables. `emailer.py` sends plain-text notifications on strong matches.

16. What are the limitations?
Ideal answer: Local SQLite does not scale well, landmark matching is not as robust as deep embeddings, privacy/security need hardening, and there is no production API separation.

17. How would you scale it?
Ideal answer: Move to PostgreSQL, store images in cloud object storage, use a proper backend API, use deep face embeddings, add audit logs, and deploy with secure secrets.

18. Does the project use YOLO?
Ideal answer: No. YOLO is object detection. This project uses MediaPipe for face landmarks. YOLO could be added for person detection in CCTV frames before face extraction.

19. How do you handle no face detected?
Ideal answer: The app shows user guidance, deletes orphan uploaded files in some flows, and does not create a database record.

20. What was your biggest engineering decision?
Ideal answer: Keeping UI, CV, ML, and DB logic modular through helper files so each part can be explained, tested, and improved separately.

## 6. 100 Project-Based Interview Questions

1. Explain the project architecture.
2. What are the two Streamlit apps?
3. Why are there separate admin and public portals?
4. What does `Home.py` do?
5. What does `mobile_app.py` do?
6. What is the purpose of the `pages` folder?
7. What is the purpose of the `helper` folder?
8. How does the app initialize the database?
9. Why is `create_db()` called at startup?
10. What is stored in `login_config.yml`?
11. How are roles implemented?
12. How does Streamlit session state help?
13. Why does Streamlit rerun scripts?
14. How do you prevent repeated face detection?
15. Why use UUIDs for case IDs?
16. Where are uploaded images stored?
17. Why store images separately from SQLite?
18. What is stored in the database?
19. Why is face mesh stored as JSON?
20. What are the fields in `RegisteredCases`?
21. What are the fields in `PublicSubmissions`?
22. What is the meaning of status `F`?
23. What is the meaning of status `NF`?
24. How is a missing case marked found?
25. How is public submission status updated?
26. How are duplicates handled?
27. What is `matched_with`?
28. How does the registration flow work?
29. How does the public image flow work?
30. How does the public video flow work?
31. Why is OpenCV needed for video?
32. Why is PIL used?
33. Why is NumPy used?
34. What does MediaPipe return?
35. How many landmarks does MediaPipe return?
36. Why does one face vector have 1404 values?
37. How are multiple faces handled in registration?
38. Why allow face selection?
39. How is a bounding box computed?
40. What happens if no face is detected?
41. What is KNN?
42. Why use `n_neighbors=1` in matching?
43. What is `ball_tree`?
44. What does `weights="distance"` mean?
45. How is confidence calculated?
46. What does distance threshold mean?
47. How can false positives happen?
48. How can false negatives happen?
49. How would you improve matching accuracy?
50. What is the purpose of `train_model.py`?
51. Why is `classifier.pkl` created?
52. What is `classifier_cache.txt`?
53. What is cache invalidation?
54. Why might cached model become stale?
55. What is `LabelEncoder` used for?
56. Why does `match_algo.py` still train KNN directly?
57. How does Pandas expand landmarks into columns?
58. Why convert columns to numeric?
59. How are database errors handled?
60. What does `_migrate_db()` do?
61. Why is migration needed?
62. What is the risk of raw `ALTER TABLE`?
63. What are the security risks in this project?
64. How should secrets be stored?
65. Why should `.env` not be committed?
66. What is SMTP?
67. What email fields are required?
68. Why send email only on high confidence?
69. What is the role of Folium?
70. How does city map work?
71. What happens if city is unknown?
72. Why is predefined city mapping limited?
73. What is Streamlit Authenticator?
74. What is bcrypt?
75. Why not store plain passwords?
76. What are admin-only operations?
77. How does pagination work?
78. Why use Pandas in display pages?
79. What is the role of demo scripts?
80. How does bulk upload work?
81. What are the risks of demo celebrity images?
82. How would you test registration?
83. How would you test public submission?
84. How would you test matching?
85. How would you test email?
86. How would you test no-face images?
87. How would you test multi-face images?
88. How would you deploy this project?
89. Why is SQLite not enough for production?
90. What database would you use in production?
91. How would you design a REST API for this?
92. How would React fit if added later?
93. How would you add audit logs?
94. How would you add search?
95. How would you add report export?
96. How would you handle privacy consent?
97. How would you secure uploaded files?
98. How would you prevent duplicate cases?
99. What was the hardest part of this project?
100. What would you improve first?

## 7. 50 OpenCV Questions From This Project

1. Where is OpenCV used in this project?
2. Why is OpenCV needed for video uploads?
3. What does `cv2.VideoCapture` do?
4. What does `cap.isOpened()` check?
5. Why do we call `cap.read()` in a loop?
6. What are `ret` and `frame_bgr`?
7. Why does OpenCV use BGR?
8. Why convert BGR to RGB before MediaPipe?
9. What does `cv2.cvtColor` do?
10. What is frame sampling?
11. Why use `frame_interval=15`?
12. What are the tradeoffs of sampling fewer frames?
13. What are the tradeoffs of sampling more frames?
14. How do you release video resources?
15. Why call `cap.release()`?
16. What happens if video cannot be opened?
17. How would you handle corrupt videos?
18. How would you resize frames for speed?
19. How does lighting affect face detection?
20. Why are front-facing faces easier?
21. What is a NumPy image array?
22. What is image shape?
23. What is grayscale vs RGB?
24. How are alpha channels handled?
25. Why normalize image dtype to `uint8`?
26. What happens if image has 4 channels?
27. Why is OpenCV not used for still-image loading here?
28. What could OpenCV do for image preprocessing?
29. How could blur detection be added?
30. How could brightness correction be added?
31. How could face crop extraction be added?
32. How could frame timestamps be stored?
33. How would you process CCTV footage?
34. How would you optimize long video processing?
35. How would you avoid duplicate faces across frames?
36. Why does the project use cosine distance for duplicate filtering?
37. What is the difference between image detection and video detection?
38. How can OpenCV help draw bounding boxes?
39. Why does this project use PIL for drawing instead?
40. How would you save detected video frames?
41. How would you handle multiple people in one frame?
42. How would you detect motion?
43. How would you stabilize frames?
44. What is FPS?
45. How does FPS affect processing load?
46. What are common OpenCV installation issues?
47. Why might OpenCV fail on some video codecs?
48. How would you debug a blank frame?
49. How would you test OpenCV frame extraction?
50. How would OpenCV fit with YOLO in future?

## 8. 50 YOLO Questions From This Project

YOLO is not used in the current code. These questions prepare you to explain that clearly and discuss future integration.

1. Does this project use YOLO?
2. What is YOLO?
3. How is YOLO different from MediaPipe?
4. Why was MediaPipe chosen instead of YOLO?
5. Can YOLO do face recognition?
6. Can YOLO detect people?
7. Can YOLO detect faces?
8. What would YOLO add to this project?
9. Where would YOLO fit in the video pipeline?
10. How would YOLO help with CCTV videos?
11. What is object detection?
12. What is bounding box detection?
13. What is confidence score in YOLO?
14. What is class probability?
15. What is non-maximum suppression?
16. What is IoU?
17. How would you use YOLO before MediaPipe?
18. Why might YOLO detect a person but not identify them?
19. What is the difference between detection and recognition?
20. What dataset would you need to train YOLO?
21. Would you train YOLO for missing people?
22. Why is training YOLO on identities not ideal?
23. What is YOLOv5/YOLOv8?
24. What is real-time inference?
25. How does GPU help YOLO?
26. What is model size?
27. What is latency?
28. How would YOLO affect deployment cost?
29. What is a false positive in YOLO?
30. What is a false negative in YOLO?
31. How would YOLO handle crowded scenes?
32. How would YOLO handle partial occlusion?
33. How would YOLO help extract person crops?
34. How would you combine YOLO and face landmarks?
35. Would YOLO replace KNN?
36. Would YOLO replace MediaPipe?
37. How would you store YOLO detections?
38. What extra database fields would YOLO need?
39. How would YOLO process uploaded video?
40. How would YOLO process live camera feed?
41. What is transfer learning?
42. What is annotation?
43. What is labeling?
44. What is a bounding box label?
45. What is mAP?
46. What is precision?
47. What is recall?
48. How would you evaluate YOLO in this project?
49. What ethical issues come with YOLO surveillance?
50. How would you answer if interviewer assumes YOLO is used?

## 9. 30 Python/OOP Questions From This Project

1. What Python features are used heavily?
2. What is a module?
3. What is a package?
4. What is a function?
5. What is a class?
6. What are `PublicSubmissions` and `RegisteredCases`?
7. What is inheritance in `SQLModel`?
8. What is type hinting?
9. What is `Optional[str]`?
10. What is a default factory?
11. Why use `lambda: str(uuid4())`?
12. What is exception handling?
13. Why use `try/except`?
14. What is a context manager?
15. Why use `with Session(engine)`?
16. What is JSON serialization?
17. What is `json.dumps`?
18. What is `json.loads`?
19. What is a decorator?
20. How does `require_login` work?
21. What is `pathlib.Path`?
22. What is `argparse`?
23. What is a list comprehension?
24. What is a dictionary?
25. What is `defaultdict`?
26. What is a NumPy array?
27. What is pickling?
28. What are risks of pickle?
29. What is environment variable access with `os.environ`?
30. How does Python import resolution matter in scripts?

## 10. 20 Debugging Questions From This Project

1. Streamlit says `No module named streamlit`; what do you check?
2. Login page fails; what file do you inspect?
3. No face detected; which function do you debug?
4. Video upload returns no faces; where do you look?
5. Matching returns no matches; which data tables do you inspect?
6. Email is not sent; what variables do you check?
7. Map shows no cities; what database field do you check?
8. App reruns and loses state; what Streamlit concept is involved?
9. Uploaded image is saved but no case created; what validation could fail?
10. KNN crashes on feature shape; what data format do you inspect?
11. JSON decode fails; which column is likely corrupt?
12. SQLite column missing; what function handles migration?
13. Duplicate cases appear; which logic should be improved?
14. Public video creates too many submissions; what threshold controls duplicates?
15. Confidence is low for correct match; what threshold/model issue exists?
16. Email sends to wrong person; which function builds recipients?
17. Admin-only page accessible incorrectly; where is role checked?
18. Image does not display; what folder/path do you inspect?
19. Model cache stale; what files are involved?
20. Direct scripts update DB incorrectly; why are helper functions safer?

## 11. 30-Minute Revision Sheet

### First 5 Minutes: Project Summary

Say: "This is a Python Streamlit based missing person identification system. It registers missing person cases, accepts public sightings, extracts face landmarks using MediaPipe, matches them using KNN, stores data in SQLite using SQLModel, shows maps using Folium, and sends optional SMTP alerts."

### Next 5 Minutes: Architecture

Remember:
- `Home.py`: admin/officer portal.
- `mobile_app.py`: public portal.
- `pages/`: Streamlit pages.
- `pages/helper/`: reusable DB, ML, CV, email logic.
- `sqlite_database.db`: local data.
- `resources/`: stored uploaded images.

### Next 5 Minutes: Face Pipeline

```text
Image/Video
-> NumPy RGB array
-> MediaPipe FaceLandmarker
-> 468 landmarks
-> 1404-value vector
-> JSON in SQLite
-> KNN matching
```

### Next 5 Minutes: Matching

KNN compares public submission vectors to registered case vectors. Distance threshold decides whether it is a match. Confidence is derived from distance. Strong matches can trigger email.

### Next 5 Minutes: Database

Tables:
- `RegisteredCases`: missing person reports.
- `PublicSubmissions`: public sightings.

Important fields:
- `face_mesh`: JSON vector.
- `status`: `F` or `NF`.
- `matched_with`: link between registered and public case.
- `is_duplicate`: marks duplicate public sightings.

### Final 5 Minutes: Best Interview Points

Strengths:
- End-to-end working prototype.
- Modular helper files.
- Real CV + ML + DB integration.
- Role-based access.
- Public and officer workflows.

Limitations:
- SQLite is not production scale.
- Landmark matching is less robust than deep embeddings.
- Needs stronger privacy/security.
- Needs tests and deployment hardening.

Best improvement answer:
"I would first improve accuracy by using deep face embeddings, then move storage to PostgreSQL and object storage, add a FastAPI backend, proper audit logs, and stronger authentication."

