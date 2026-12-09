-- ============================================================
-- MediCart - Online Medicine Ordering and Pharmacy Management
-- Microsoft SQL Server Database Schema & Seed Script
-- ============================================================

USE [master];
GO

IF DB_ID('MediCartDB') IS NOT NULL
BEGIN
    ALTER DATABASE [MediCartDB] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE [MediCartDB];
END
GO

CREATE DATABASE [MediCartDB];
GO

USE [MediCartDB];
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

-- 1. Pharmacies
IF OBJECT_ID('dbo.Pharmacies', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Pharmacies (
        PharmacyID     INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        PharmacyName   VARCHAR(120) NOT NULL,
        LicenseNumber  VARCHAR(60)  NOT NULL UNIQUE,
        Email          VARCHAR(100) NOT NULL,
        PhoneNumber    VARCHAR(20)  NOT NULL,
        Address        VARCHAR(255) NOT NULL,
        City           VARCHAR(60)  NOT NULL,
        IsActive       BIT          NOT NULL DEFAULT 1,
        CreatedAt      DATETIME     NOT NULL DEFAULT GETDATE()
    );
END
GO

-- 2. Users (Customers & Pharmacy Administrators)
IF OBJECT_ID('dbo.Users', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Users (
        UserID           INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        FirstName        VARCHAR(50)  NOT NULL,
        LastName         VARCHAR(50)  NOT NULL,
        Email            VARCHAR(100) NOT NULL UNIQUE,
        PhoneNumber      VARCHAR(20)  NOT NULL,
        Address          VARCHAR(255) NULL,
        Username         VARCHAR(50)  NOT NULL UNIQUE,
        PasswordHash     VARCHAR(255) NOT NULL,
        Role             VARCHAR(20)  NOT NULL CHECK (Role IN ('Customer', 'Admin')),
        PharmacyID       INT          NULL FOREIGN KEY REFERENCES dbo.Pharmacies(PharmacyID),
        RegistrationDate DATETIME     NOT NULL DEFAULT GETDATE()
    );
END
GO

-- 3. Categories
IF OBJECT_ID('dbo.Categories', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Categories (
        CategoryID   INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        CategoryName VARCHAR(80)  NOT NULL UNIQUE,
        Description  VARCHAR(255) NULL
    );
END
GO

-- 4. Medicines
IF OBJECT_ID('dbo.Medicines', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Medicines (
        MedicineID           INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        PharmacyID           INT           NOT NULL FOREIGN KEY REFERENCES dbo.Pharmacies(PharmacyID),
        CategoryID           INT           NOT NULL FOREIGN KEY REFERENCES dbo.Categories(CategoryID),
        MedicineName         VARCHAR(120)  NOT NULL,
        Brand                VARCHAR(80)   NOT NULL,
        GenericName          VARCHAR(120)  NULL,
        DosageForm           VARCHAR(50)   NULL,
        Strength             VARCHAR(40)   NULL,
        Description          VARCHAR(1000) NULL,
        Price                DECIMAL(10,2) NOT NULL CHECK (Price >= 0),
        RequiresPrescription BIT           NOT NULL DEFAULT 0,
        ImagePath            VARCHAR(255)  NULL,
        IsActive             BIT           NOT NULL DEFAULT 1,
        CreatedAt            DATETIME      NOT NULL DEFAULT GETDATE()
    );
END
GO

-- 5. Inventory
IF OBJECT_ID('dbo.Inventory', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Inventory (
        InventoryID   INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        MedicineID    INT         NOT NULL UNIQUE FOREIGN KEY REFERENCES dbo.Medicines(MedicineID) ON DELETE CASCADE,
        StockQuantity INT         NOT NULL DEFAULT 0 CHECK (StockQuantity >= 0),
        ReorderLevel  INT         NOT NULL DEFAULT 15 CHECK (ReorderLevel >= 0),
        BatchNumber   VARCHAR(50) NOT NULL,
        ExpiryDate    DATE        NOT NULL,
        LastUpdated   DATETIME    NOT NULL DEFAULT GETDATE()
    );
END
GO

-- 6. Orders
IF OBJECT_ID('dbo.Orders', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Orders (
        OrderID            INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        CustomerID         INT           NOT NULL FOREIGN KEY REFERENCES dbo.Users(UserID),
        PharmacyID         INT           NOT NULL FOREIGN KEY REFERENCES dbo.Pharmacies(PharmacyID),
        OrderDate          DATETIME      NOT NULL DEFAULT GETDATE(),
        TotalAmount        DECIMAL(10,2) NOT NULL CHECK (TotalAmount >= 0),
        OrderStatus        VARCHAR(30)   NOT NULL DEFAULT 'Pending'
                           CHECK (OrderStatus IN ('Pending', 'Confirmed', 'Preparing', 'Out for Delivery', 'Delivered', 'Rejected', 'Cancelled')),
        DeliveryAddress    VARCHAR(255)  NOT NULL,
        PrescriptionPath   VARCHAR(255)  NULL,
        PrescriptionStatus VARCHAR(30)   NOT NULL DEFAULT 'Not Required'
                           CHECK (PrescriptionStatus IN ('Not Required', 'Pending Verification', 'Verified', 'Rejected')),
        Notes              VARCHAR(500)  NULL
    );
END
GO

-- 7. OrderItems
IF OBJECT_ID('dbo.OrderItems', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.OrderItems (
        OrderItemID INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        OrderID     INT           NOT NULL FOREIGN KEY REFERENCES dbo.Orders(OrderID) ON DELETE CASCADE,
        MedicineID  INT           NOT NULL FOREIGN KEY REFERENCES dbo.Medicines(MedicineID),
        Quantity    INT           NOT NULL CHECK (Quantity > 0),
        UnitPrice   DECIMAL(10,2) NOT NULL CHECK (UnitPrice >= 0),
        Subtotal    DECIMAL(10,2) NOT NULL CHECK (Subtotal >= 0)
    );
END
GO

-- 8. Payments
IF OBJECT_ID('dbo.Payments', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Payments (
        PaymentID            INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        OrderID              INT           NOT NULL UNIQUE FOREIGN KEY REFERENCES dbo.Orders(OrderID) ON DELETE CASCADE,
        PaymentMethod        VARCHAR(30)   NOT NULL CHECK (PaymentMethod IN ('Card', 'UPI', 'NetBanking', 'Cash on Delivery')),
        PaymentStatus        VARCHAR(30)   NOT NULL DEFAULT 'Pending' CHECK (PaymentStatus IN ('Pending', 'Paid', 'Failed', 'Refunded')),
        Amount               DECIMAL(10,2) NOT NULL CHECK (Amount >= 0),
        TransactionReference VARCHAR(80)   NULL,
        PaymentDate          DATETIME      NOT NULL DEFAULT GETDATE()
    );
END
GO

-- Helpful indexes for catalog filtering and reporting
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_Medicines_Category' AND object_id = OBJECT_ID('dbo.Medicines'))
    CREATE INDEX IX_Medicines_Category ON dbo.Medicines(CategoryID, IsActive);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_Inventory_Expiry' AND object_id = OBJECT_ID('dbo.Inventory'))
    CREATE INDEX IX_Inventory_Expiry ON dbo.Inventory(ExpiryDate, StockQuantity);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_Orders_Customer' AND object_id = OBJECT_ID('dbo.Orders'))
    CREATE INDEX IX_Orders_Customer ON dbo.Orders(CustomerID, OrderDate DESC);
GO

-- ============================================================
-- Seed Initial Data (Idempotent)
-- ============================================================

-- Seed Pharmacies
IF NOT EXISTS (SELECT 1 FROM dbo.Pharmacies)
BEGIN
    INSERT INTO dbo.Pharmacies (PharmacyName, LicenseNumber, Email, PhoneNumber, Address, City, IsActive)
    VALUES
    ('MediCart Central Pharmacy', 'PH-LIC-2026-001', 'central@medicart.health', '9800112233', '42 Health Avenue, Medical District', 'Bengaluru', 1),
    ('CarePlus Wellness Pharmacy', 'PH-LIC-2026-002', 'careplus@medicart.health', '9800445566', '18 Wellness Boulevard, Indiranagar', 'Bengaluru', 1);
END
GO

-- Seed Users (Admin: admin / admin123, Customer: john_doe / customer123)
IF NOT EXISTS (SELECT 1 FROM dbo.Users WHERE Username = 'admin')
BEGIN
    INSERT INTO dbo.Users (FirstName, LastName, Email, PhoneNumber, Address, Username, PasswordHash, Role, PharmacyID)
    VALUES
    ('Aarav', 'Sharma', 'admin@medicart.health', '9876500001', '42 Health Avenue, Bengaluru', 'admin',
     'pbkdf2_sha256$120000$0affcab4b3ae6d0f2f5ab8720da935de$8b15ef8446149405640be6072672a860884a107e93d9c4617a8c12f5dc1afed2',
     'Admin', 1);
END

IF NOT EXISTS (SELECT 1 FROM dbo.Users WHERE Username = 'john_doe')
BEGIN
    INSERT INTO dbo.Users (FirstName, LastName, Email, PhoneNumber, Address, Username, PasswordHash, Role, PharmacyID)
    VALUES
    ('John', 'Doe', 'john.doe@example.com', '9876500002', '221B Green Park Road, Koramangala, Bengaluru 560034', 'john_doe',
     'pbkdf2_sha256$120000$51bc874cddc6f71dda8f3e8504412455$da1484b0b3e3a93cabe160d2ece44de4d4fee379ae4ce75cd1ce164fed45aeec',
     'Customer', NULL);
END

IF NOT EXISTS (SELECT 1 FROM dbo.Users WHERE Username = 'priya_nair')
BEGIN
    INSERT INTO dbo.Users (FirstName, LastName, Email, PhoneNumber, Address, Username, PasswordHash, Role, PharmacyID)
    VALUES
    ('Priya', 'Nair', 'priya.nair@example.com', '9876500003', '14 Lakeview Residency, HSR Layout, Bengaluru 560102', 'priya_nair',
     'pbkdf2_sha256$120000$51bc874cddc6f71dda8f3e8504412455$da1484b0b3e3a93cabe160d2ece44de4d4fee379ae4ce75cd1ce164fed45aeec',
     'Customer', NULL);
END
GO

-- Seed Categories
IF NOT EXISTS (SELECT 1 FROM dbo.Categories)
BEGIN
    INSERT INTO dbo.Categories (CategoryName, Description)
    VALUES
    ('Pain Relief', 'Analgesics, antipyretics, and anti-inflammatory medications'),
    ('Antibiotics', 'Prescription antibacterial treatments and broad-spectrum courses'),
    ('Cardiovascular', 'Blood pressure, cholesterol, and heart care medicines'),
    ('Diabetes Care', 'Blood glucose management tablets and insulin supplies'),
    ('Respiratory', 'Inhalers, cough syrups, antihistamines, and allergy relief'),
    ('Vitamins & Supplements', 'Daily multivitamins, Vitamin D3, Omega-3, and minerals'),
    ('Digestive Health', 'Antacids, probiotics, and gastrointestinal relief'),
    ('First Aid & Topical', 'Antiseptics, creams, and wound care essentials');
END
GO

-- Seed Medicines & Inventory
IF NOT EXISTS (SELECT 1 FROM dbo.Medicines)
BEGIN
    DECLARE @P1 INT = (SELECT TOP 1 PharmacyID FROM dbo.Pharmacies ORDER BY PharmacyID);
    DECLARE @C_Pain INT = (SELECT CategoryID FROM dbo.Categories WHERE CategoryName = 'Pain Relief');
    DECLARE @C_Abx  INT = (SELECT CategoryID FROM dbo.Categories WHERE CategoryName = 'Antibiotics');
    DECLARE @C_Card INT = (SELECT CategoryID FROM dbo.Categories WHERE CategoryName = 'Cardiovascular');
    DECLARE @C_Diab INT = (SELECT CategoryID FROM dbo.Categories WHERE CategoryName = 'Diabetes Care');
    DECLARE @C_Resp INT = (SELECT CategoryID FROM dbo.Categories WHERE CategoryName = 'Respiratory');
    DECLARE @C_Vit  INT = (SELECT CategoryID FROM dbo.Categories WHERE CategoryName = 'Vitamins & Supplements');
    DECLARE @C_Dig  INT = (SELECT CategoryID FROM dbo.Categories WHERE CategoryName = 'Digestive Health');
    DECLARE @C_Aid  INT = (SELECT CategoryID FROM dbo.Categories WHERE CategoryName = 'First Aid & Topical');

    INSERT INTO dbo.Medicines (PharmacyID, CategoryID, MedicineName, Brand, GenericName, DosageForm, Strength, Description, Price, RequiresPrescription, ImagePath, IsActive)
    VALUES
    (@P1, @C_Pain, 'Paracetamol Extra 500mg', 'Calpol', 'Acetaminophen', 'Tablet', '500mg (15 Tabs)', 'Fast-acting fever reducer and mild-to-moderate pain reliever suitable for adults.', 45.00, 0, '/assets/medicines/tablet.svg', 1),
    (@P1, @C_Pain, 'Ibuprofen Relief 400mg', 'Brufen', 'Ibuprofen', 'Tablet', '400mg (10 Tabs)', 'Non-steroidal anti-inflammatory tablet for headache, muscle pain, and dental pain.', 68.00, 0, '/assets/medicines/tablet.svg', 1),
    (@P1, @C_Abx,  'Amoxicillin Clavulanate 625mg', 'Augmentin', 'Amoxicillin + Clavulanic Acid', 'Tablet', '625mg (10 Tabs)', 'Broad-spectrum prescription antibiotic for bacterial respiratory and ENT infections.', 220.00, 1, '/assets/medicines/capsule.svg', 1),
    (@P1, @C_Abx,  'Azithromycin 500mg Course', 'Azithral', 'Azithromycin', 'Tablet', '500mg (5 Tabs)', 'Prescription macrolide antibiotic course for throat and chest infections.', 135.00, 1, '/assets/medicines/tablet.svg', 1),
    (@P1, @C_Card, 'Atorvastatin 20mg', 'Lipitor', 'Atorvastatin', 'Tablet', '20mg (15 Tabs)', 'Prescription statin medication for managing high cholesterol and cardiovascular risk.', 195.00, 1, '/assets/medicines/tablet.svg', 1),
    (@P1, @C_Diab, 'Metformin SR 500mg', 'Glycomet', 'Metformin Hydrochloride', 'Tablet', '500mg (20 Tabs)', 'Sustained-release oral therapy for Type 2 diabetes blood sugar regulation.', 110.00, 1, '/assets/medicines/tablet.svg', 1),
    (@P1, @C_Resp, 'Salbutamol Evohaler 100mcg', 'Asthalin', 'Salbutamol', 'Inhaler', '100mcg (200 Doses)', 'Prescription metered-dose bronchodilator inhaler for rapid asthma relief.', 175.00, 1, '/assets/medicines/inhaler.svg', 1),
    (@P1, @C_Resp, 'Cetirizine Allergy 10mg', 'Zyrtec', 'Cetirizine', 'Tablet', '10mg (10 Tabs)', 'Non-drowsy 24-hour antihistamine for sneezing, runny nose, and skin allergies.', 52.00, 0, '/assets/medicines/tablet.svg', 1),
    (@P1, @C_Resp, 'Herbal Honey Cough Syrup', 'Benadryl', 'Dextromethorphan + Honey', 'Syrup', '100ml Bottle', 'Soothing dual-action syrup for dry cough and throat irritation.', 128.00, 0, '/assets/medicines/syrup.svg', 1),
    (@P1, @C_Vit,  'Vitamin D3 60,000 IU Softgels', 'Uprise-D3', 'Cholecalciferol', 'Capsule', '60,000 IU (4 Caps)', 'Weekly high-potency Vitamin D3 supplement for bone density and immunity.', 140.00, 0, '/assets/medicines/vitamin.svg', 1),
    (@P1, @C_Dig,  'Omeprazole 20mg Gastro Caps', 'Omez', 'Omeprazole', 'Capsule', '20mg (15 Caps)', 'Proton pump inhibitor for acid reflux, heartburn, and gastric protection.', 85.00, 0, '/assets/medicines/capsule.svg', 1),
    (@P1, @C_Aid,  'Povidone-Iodine Antiseptic Solution', 'Betadine', 'Povidone-Iodine 5%', 'Liquid', '100ml Bottle', 'Topical microbicidal antiseptic solution for minor cuts, scrapes, and burns.', 95.00, 0, '/assets/medicines/drops.svg', 1),
    (@P1, @C_Vit,  'Expired Sample Multivitamin (Archive Test)', 'VitaTest', 'Multivitamin Complex', 'Tablet', '30 Tabs', 'Sample expired batch kept in catalog records to demonstrate expiry blocking.', 150.00, 0, '/assets/medicines/vitamin.svg', 1);

    -- Inventory records (includes healthy stock, low stock, and 1 expired batch)
    INSERT INTO dbo.Inventory (MedicineID, StockQuantity, ReorderLevel, BatchNumber, ExpiryDate)
    SELECT MedicineID,
        CASE MedicineName
            WHEN 'Paracetamol Extra 500mg' THEN 120
            WHEN 'Ibuprofen Relief 400mg' THEN 85
            WHEN 'Amoxicillin Clavulanate 625mg' THEN 45
            WHEN 'Azithromycin 500mg Course' THEN 10   -- Low stock alert!
            WHEN 'Atorvastatin 20mg' THEN 60
            WHEN 'Metformin SR 500mg' THEN 8           -- Low stock alert!
            WHEN 'Salbutamol Evohaler 100mcg' THEN 25
            WHEN 'Cetirizine Allergy 10mg' THEN 95
            WHEN 'Herbal Honey Cough Syrup' THEN 40
            WHEN 'Vitamin D3 60,000 IU Softgels' THEN 70
            WHEN 'Omeprazole 20mg Gastro Caps' THEN 12 -- Low stock alert!
            WHEN 'Povidone-Iodine Antiseptic Solution' THEN 55
            ELSE 30
        END,
        15,
        'MC-B2026-' + RIGHT('00' + CAST(MedicineID AS VARCHAR(4)), 2),
        CASE MedicineName
            WHEN 'Expired Sample Multivitamin (Archive Test)' THEN DATEADD(DAY, -30, CAST(GETDATE() AS DATE))
            WHEN 'Azithromycin 500mg Course' THEN DATEADD(DAY, 25, CAST(GETDATE() AS DATE))
            ELSE DATEADD(MONTH, 14 + (MedicineID % 10), CAST(GETDATE() AS DATE))
        END
    FROM dbo.Medicines;
END
GO

-- Seed historical Orders, OrderItems & Payments for Reports/Dashboard
IF NOT EXISTS (SELECT 1 FROM dbo.Orders)
BEGIN
    DECLARE @Cust1 INT = (SELECT UserID FROM dbo.Users WHERE Username = 'john_doe');
    DECLARE @Cust2 INT = (SELECT UserID FROM dbo.Users WHERE Username = 'priya_nair');
    DECLARE @Pharm INT = (SELECT TOP 1 PharmacyID FROM dbo.Pharmacies ORDER BY PharmacyID);
    DECLARE @M1 INT = (SELECT MedicineID FROM dbo.Medicines WHERE MedicineName = 'Paracetamol Extra 500mg');
    DECLARE @M2 INT = (SELECT MedicineID FROM dbo.Medicines WHERE MedicineName = 'Vitamin D3 60,000 IU Softgels');
    DECLARE @M3 INT = (SELECT MedicineID FROM dbo.Medicines WHERE MedicineName = 'Amoxicillin Clavulanate 625mg');
    DECLARE @M4 INT = (SELECT MedicineID FROM dbo.Medicines WHERE MedicineName = 'Cetirizine Allergy 10mg');

    -- Order 1: Delivered & Paid
    INSERT INTO dbo.Orders (CustomerID, PharmacyID, OrderDate, TotalAmount, OrderStatus, DeliveryAddress, PrescriptionPath, PrescriptionStatus, Notes)
    VALUES (@Cust1, @Pharm, DATEADD(DAY, -5, GETDATE()), 230.00, 'Delivered', '221B Green Park Road, Koramangala, Bengaluru 560034', NULL, 'Not Required', 'Leave at reception');
    DECLARE @O1 INT = SCOPE_IDENTITY();
    INSERT INTO dbo.OrderItems (OrderID, MedicineID, Quantity, UnitPrice, Subtotal)
    VALUES (@O1, @M1, 2, 45.00, 90.00), (@O1, @M2, 1, 140.00, 140.00);
    INSERT INTO dbo.Payments (OrderID, PaymentMethod, PaymentStatus, Amount, TransactionReference, PaymentDate)
    VALUES (@O1, 'UPI', 'Paid', 230.00, 'UPI-MC-908172', DATEADD(DAY, -5, GETDATE()));

    -- Order 2: Confirmed & Paid (Prescription Verified)
    INSERT INTO dbo.Orders (CustomerID, PharmacyID, OrderDate, TotalAmount, OrderStatus, DeliveryAddress, PrescriptionPath, PrescriptionStatus, Notes)
    VALUES (@Cust2, @Pharm, DATEADD(DAY, -1, GETDATE()), 272.00, 'Confirmed', '14 Lakeview Residency, HSR Layout, Bengaluru 560102', '/assets/sample-rx.svg', 'Verified', 'Evening delivery preferred');
    DECLARE @O2 INT = SCOPE_IDENTITY();
    INSERT INTO dbo.OrderItems (OrderID, MedicineID, Quantity, UnitPrice, Subtotal)
    VALUES (@O2, @M3, 1, 220.00, 220.00), (@O2, @M4, 1, 52.00, 52.00);
    INSERT INTO dbo.Payments (OrderID, PaymentMethod, PaymentStatus, Amount, TransactionReference, PaymentDate)
    VALUES (@O2, 'Card', 'Paid', 272.00, 'CARD-MC-445190', DATEADD(DAY, -1, GETDATE()));

    -- Order 3: Pending (COD)
    INSERT INTO dbo.Orders (CustomerID, PharmacyID, OrderDate, TotalAmount, OrderStatus, DeliveryAddress, PrescriptionPath, PrescriptionStatus, Notes)
    VALUES (@Cust1, @Pharm, GETDATE(), 135.00, 'Pending', '221B Green Park Road, Koramangala, Bengaluru 560034', NULL, 'Not Required', 'Call on arrival');
    DECLARE @O3 INT = SCOPE_IDENTITY();
    INSERT INTO dbo.OrderItems (OrderID, MedicineID, Quantity, UnitPrice, Subtotal)
    VALUES (@O3, @M1, 3, 45.00, 135.00);
    INSERT INTO dbo.Payments (OrderID, PaymentMethod, PaymentStatus, Amount, TransactionReference, PaymentDate)
    VALUES (@O3, 'Cash on Delivery', 'Pending', 135.00, 'COD-PENDING-3', GETDATE());
END
GO
