# CampusFind – Smart Lost & Found Management System

CampusFind is a full-stack web application built for college and university campuses to help students report lost belongings, log found items, and search active campus reports through a clean, decoupled **Streamlit + Django REST Framework + MySQL** architecture.

---

## Project Overview

Students on campus frequently misplace ID cards, calculators, keys, electronics, and books. CampusFind centralizes lost and found reporting in one portal:
- Students register and sign in using their college email and password.
- Authenticated students can report lost or found items with photos, locations, categories, and dates.
- All communication between the Streamlit UI and MySQL flows strictly through secured Django REST APIs.

---

## Features (Version 1.0)

- **Student Registration & Login:** Email-based authentication (`StudentUser`), password validation, DRF Token authentication, protected pages, and logout token revocation.
- **Dashboard:** Live metrics for Total Lost Items, Total Found Items, My Lost Reports, My Found Reports, category/status breakdown via Pandas, and recent reports feed.
- **Lost Item Reporting:** Form with category selection, date validation, campus location, and multipart image upload with live preview.
- **Found Item Reporting:** Dedicated reporting workflow with photo upload and instant listing.
- **All Items & Search:** Unified Lost & Found feed with search by item name, category filter, location filter, Lost/Found status filter, Card View, and Table View.
- **My Reports Management:** View personal reports, edit details or replace uploaded images, and delete own reports (with automatic media file cleanup).

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | Streamlit, Pandas, Requests |
| **Backend & REST API** | Python, Django, Django REST Framework (DRF) |
| **Database** | MySQL 8.0 (`PyMySQL` + `cryptography`) |
| **Media Handling** | Django `ImageField` + Pillow (stored on disk, paths in MySQL) |
| **Version Control** | Git & GitHub |

---

## System Architecture

```text
[ Student Browser ]
        │
        ▼
[ Streamlit Frontend (frontend/) ]
   - Pure Streamlit UI & Session State
   - Communicates via HTTP Requests (JSON / Multipart)
        │
        ▼
[ Django + DRF Backend (backend/) ]
   - Token Authentication & Ownership Permissions
   - Validation, Serializers & Business Logic
   - Saves Uploaded Images to backend/media/
        │
        ▼
[ MySQL Database (campusfind_db) ]
   - Stores Students, Categories, LostItems, FoundItems & Image Paths
```

---

## Folder Structure

```text
CampusFind/
├── backend/
│   ├── manage.py
│   ├── .env.example
│   ├── config/          # Django settings, URLs, WSGI/ASGI, PyMySQL init
│   ├── accounts/        # Custom StudentUser model & admin
│   ├── items/           # Category, LostItem, FoundItem models & seed_categories command
│   └── api/             # DRF serializers, permissions, views, URLs & API tests
├── frontend/
│   ├── .streamlit/      # Streamlit theme configuration
│   ├── app.py           # Entry point & home page
│   ├── pages/
│   │   ├── 1_Login.py
│   │   ├── 2_Register.py
│   │   ├── 3_Dashboard.py
│   │   ├── 4_Report_Lost.py
│   │   ├── 5_Report_Found.py
│   │   ├── 6_All_Items.py
│   │   └── 7_My_Reports.py
│   └── utils/
│       ├── api.py       # REST API HTTP client
│       ├── auth.py      # Streamlit session & auth guards
│       └── ui.py        # Shared item forms & cards
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/<your-username>/CampusFind.git
cd CampusFind
```

### 2. Create Virtual Environment & Install Dependencies
On Windows PowerShell:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. MySQL Configuration
Open MySQL Command Line Client (or MySQL Workbench) and create the database:
```sql
CREATE DATABASE IF NOT EXISTS campusfind_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Copy the environment template and add your local credentials:
```powershell
Copy-Item backend\.env.example backend\.env
```
Edit `backend/.env` and set your `DJANGO_SECRET_KEY` and `DB_PASSWORD`.

### 4. Run Database Migrations & Seed Categories
```powershell
cd backend
python manage.py migrate
python manage.py seed_categories
python manage.py createsuperuser
```

---

## Running the Application

### Start Django Backend (Terminal 1)
```powershell
cd backend
python manage.py runserver
```
Backend API runs at: `http://127.0.0.1:8000/api/`

### Start Streamlit Frontend (Terminal 2)
```powershell
cd frontend
python -m streamlit run app.py
```
Frontend UI runs at: `http://localhost:8501`

---

## Key REST API Endpoints

| Endpoint | Method(s) | Auth | Description |
| :--- | :--- | :--- | :--- |
| `/api/health/` | `GET` | Public | Backend & MySQL health check |
| `/api/auth/register/` | `POST` | Public | Student registration + token |
| `/api/auth/login/` | `POST` | Public | Student login + token |
| `/api/auth/logout/` | `POST` | Token | Revoke active auth token |
| `/api/auth/me/` | `GET` | Token | Current student profile |
| `/api/categories/` | `GET` | Token | List campus item categories |
| `/api/dashboard/` | `GET` | Token | Dashboard metrics & recent items |
| `/api/items/` | `GET` | Token | Unified Lost/Found search & filters |
| `/api/lost-items/` | `GET`, `POST` | Token | List/create lost item reports |
| `/api/lost-items/<id>/` | `GET`, `PATCH`, `DELETE` | Owner for write | View/update/delete lost report |
| `/api/found-items/` | `GET`, `POST` | Token | List/create found item reports |
| `/api/found-items/<id>/` | `GET`, `PATCH`, `DELETE` | Owner for write | View/update/delete found report |

---

## Running Automated Tests

```powershell
cd backend
python manage.py test
```

---

## Screenshots

> Add your captured UI screenshots inside a `docs/screenshots/` folder and link them here:
> - **Login & Registration:** `![Login](docs/screenshots/login.png)`
> - **Dashboard:** `![Dashboard](docs/screenshots/dashboard.png)`
> - **Report Lost / Found Item:** `![Report Item](docs/screenshots/report_item.png)`
> - **All Items & Search:** `![All Items](docs/screenshots/all_items.png)`

---

## Future Enhancements

- Smart Lost & Found Matching using item similarity
- Claim Request & Verification Workflow
- Admin Moderation Dashboard
- Email Notifications on potential matches
- College Email Domain Verification
- Advanced Campus Analytics
