# MediCart – Online Medicine Ordering and Pharmacy Management System (Terminal Edition)

A Python + Microsoft SQL Server (with MongoDB sync support) terminal application built using a layered **Entity / DAO (Abstract & Implementation) / Exception / Util / Test** architecture.

## Project Structure

```text
MediCart/
├── MediCartDB.sql                  # SQL Server schema & seed script (8 tables)
├── MainModule.py                   # Interactive terminal menu entry point
├── config.ini                      # SQL Server & MongoDB connection settings
├── requirements.txt                # Python dependencies (pyodbc, pymongo)
├── dao/
│   ├── abstract/                   # Abstract DAO service interfaces (I*Service.py)
│   └── implementation/             # SQL Server & MongoDB implementations (*ServiceImpl.py)
├── entity/                         # Domain entity classes
├── exception/                      # Custom domain exceptions
├── util/                           # DBConnUtil, MongoConnUtil, PropertyUtil, SecurityUtil
└── test/                           # unittest suites (TestMedicine.py, TestOrderWorkflow.py)
```

## Database Setup

1. **Microsoft SQL Server**: Run `MediCartDB.sql` against your SQL Server instance (`.\SQLEXPRESS` by default in `config.ini`):
   ```powershell
   sqlcmd -S ".\SQLEXPRESS" -E -C -i MediCartDB.sql
   ```
2. **MongoDB (Optional Dual-DB Sync)**: Install `pymongo` and set your MongoDB URI in `config.ini` under `[mongodb]`, then use **Option 11** in `MainModule.py` to check connection status and sync records to MongoDB.

## Running the Application & Tests

```powershell
pip install -r requirements.txt
python MainModule.py
```

Run the test suite:
```powershell
python -m unittest discover -s test -p "Test*.py" -v
```

## Demo Accounts
- **Admin**: `admin` / `admin123`
- **Customer**: `john_doe` / `customer123`
