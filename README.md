# MedSupply — Cloud-Based Medicine Inventory & Alert System

A beginner-friendly starter project for your cloud computing external examination.

## Features included
- Add medicine batches with batch number, quantity, expiry date and minimum stock
- View inventory in a dashboard
- Automatic expiry-soon and low-stock indicators
- Search medicine inventory
- SQLite database for local development
- Flask REST API with a simple HTML/CSS/JavaScript frontend

## Requirements
- Python 3.10+
- VS Code (recommended)

## Run on Windows (PowerShell)
1. Extract the ZIP.
2. Open the extracted `MedSupply` folder in VS Code.
3. Open Terminal and run:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

4. Open http://127.0.0.1:5000 in your browser.

If PowerShell blocks activation, run this once in the same terminal:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Notes
- The starter uses SQLite locally so it runs without AWS or MySQL setup.
- Later, we can migrate the database to Amazon RDS and deploy the app on EC2.
- Demo medicine records are not added automatically; add your own through the dashboard.
- Expiry warnings are inventory-management reminders, not medical advice.
