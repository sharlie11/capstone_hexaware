import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from dao.implementation.CategoryServiceImpl import CategoryServiceImpl
from dao.implementation.InventoryServiceImpl import InventoryServiceImpl
from dao.implementation.MedicineServiceImpl import MedicineServiceImpl
from dao.implementation.MongoSyncService import MongoSyncService
from dao.implementation.OrderServiceImpl import OrderServiceImpl
from dao.implementation.PaymentServiceImpl import PaymentServiceImpl
from dao.implementation.PharmacyServiceImpl import PharmacyServiceImpl
from dao.implementation.ReportServiceImpl import ReportServiceImpl
from dao.implementation.UserServiceImpl import UserServiceImpl
from entity.Medicine import Medicine
from entity.User import User
from exception.AuthenticationException import AuthenticationException
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.ExpiredMedicineException import ExpiredMedicineException
from exception.InsufficientStockException import InsufficientStockException
from exception.MedicineNotFoundException import MedicineNotFoundException
from exception.OrderException import OrderException
from exception.PrescriptionRequiredException import PrescriptionRequiredException
from exception.UserNotFoundException import UserNotFoundException


def _prompt_int(label: str) -> int:
    return int(input(label).strip())


def _prompt_float(label: str) -> float:
    return float(input(label).strip())


def _require_admin(user):
    if user is None or user.Role != "Admin":
        print("\nAccess denied: Pharmacy Administrator login required.")
        return False
    return True


def _require_login(user):
    if user is None:
        print("\nPlease login first (Option 2).")
        return False
    return True


def _print_medicine_line(m: Medicine):
    rx = " [Rx]" if m.RequiresPrescription else " [OTC]"
    exp = " [EXPIRED]" if m.IsExpired else ""
    print(
        f"  ID: {m.MedicineID} | {m.MedicineName} ({m.Brand}) | "
        f"Category: {m.CategoryName} | Price: INR {m.Price:.2f} | "
        f"Stock: {m.StockQuantity} | Exp: {m.ExpiryDate}{rx}{exp}"
    )


def _print_order_summary(o):
    print(
        f"\n  Order #{o.OrderID} | Customer: {o.CustomerName} | Date: {o.OrderDate}\n"
        f"    Status: {o.OrderStatus} | Prescription: {o.PrescriptionStatus} | "
        f"Payment: {o.PaymentMethod} ({o.PaymentStatus})\n"
        f"    Total: INR {o.TotalAmount:.2f} | Address: {o.DeliveryAddress}"
    )
    if o.PrescriptionPath:
        print(f"    Prescription File: {o.PrescriptionPath}")
    for item in o.Items:
        rx = " [Rx]" if item.RequiresPrescription else ""
        print(
            f"      - {item.MedicineName} ({item.Brand}){rx} x {item.Quantity} "
            f"@ INR {item.UnitPrice:.2f} = INR {item.Subtotal:.2f}"
        )


def medicine_management_menu(medicine_service, category_service, pharmacy_service, user):
    if not _require_admin(user):
        return

    while True:
        print("\n========== MEDICINE MANAGEMENT ==========")
        print("1. Add Medicine")
        print("2. Update Medicine")
        print("3. Delete Medicine")
        print("4. View All Medicines")
        print("5. Search Medicines")
        print("6. Back to Main Menu")

        try:
            choice = _prompt_int("Enter your choice: ")
        except ValueError:
            print("Please enter a valid number.")
            continue

        if choice == 1:
            try:
                print("\n--- Available Categories ---")
                for c in category_service.GetAllCategories():
                    print(f"  {c.CategoryID}. {c.CategoryName}")
                print("--- Available Pharmacies ---")
                for p in pharmacy_service.GetAllPharmacies():
                    print(f"  {p.PharmacyID}. {p.PharmacyName}")

                pharmacy_id = _prompt_int("Enter Pharmacy ID: ")
                category_id = _prompt_int("Enter Category ID: ")
                name = input("Enter Medicine Name: ").strip()
                brand = input("Enter Brand: ").strip()
                generic = input("Enter Generic Name: ").strip()
                dosage = input("Enter Dosage Form (Tablet/Syrup/Capsule/Inhaler): ").strip()
                strength = input("Enter Strength (e.g. 500mg): ").strip()
                desc = input("Enter Description: ").strip()
                price = _prompt_float("Enter Price (INR): ")
                rx_flag = _prompt_int("Requires Prescription? (1=Yes, 0=No): ") == 1
                stock = _prompt_int("Enter Initial Stock Quantity: ")
                reorder = _prompt_int("Enter Reorder Level: ")
                batch = input("Enter Batch Number: ").strip()
                expiry = input("Enter Expiry Date (YYYY-MM-DD): ").strip()

                med = Medicine(
                    None, pharmacy_id, category_id, name, brand, generic,
                    dosage, strength, desc, price, rx_flag, None, True, None,
                    StockQuantity=stock, ReorderLevel=reorder,
                    BatchNumber=batch, ExpiryDate=expiry,
                )
                created = medicine_service.AddMedicine(med)
                print(f"\nMedicine added successfully! Medicine ID: {created.MedicineID}")
            except ValueError:
                print("Invalid medicine details.")
            except Exception as exc:
                print("Error adding medicine:", exc)

        elif choice == 2:
            try:
                med_id = _prompt_int("Enter Medicine ID to update: ")
                existing = medicine_service.GetMedicineById(med_id)
                print("\nExisting Medicine:")
                _print_medicine_line(existing)

                existing.MedicineName = input(f"Enter New Name [{existing.MedicineName}]: ").strip() or existing.MedicineName
                existing.Brand = input(f"Enter New Brand [{existing.Brand}]: ").strip() or existing.Brand
                price_raw = input(f"Enter New Price [{existing.Price}]: ").strip()
                if price_raw:
                    existing.Price = float(price_raw)
                cat_raw = input(f"Enter New Category ID [{existing.CategoryID}]: ").strip()
                if cat_raw:
                    existing.CategoryID = int(cat_raw)
                rx_raw = input(f"Requires Prescription? (1=Yes, 0=No) [{int(existing.RequiresPrescription)}]: ").strip()
                if rx_raw in ("0", "1"):
                    existing.RequiresPrescription = rx_raw == "1"
                desc_raw = input("Enter New Description (blank to keep): ").strip()
                if desc_raw:
                    existing.Description = desc_raw

                updated = medicine_service.UpdateMedicine(existing)
                print("\nMedicine updated successfully:")
                _print_medicine_line(updated)
            except MedicineNotFoundException as exc:
                print(exc)
            except ValueError:
                print("Invalid numeric input.")
            except Exception as exc:
                print("Error updating medicine:", exc)

        elif choice == 3:
            try:
                med_id = _prompt_int("Enter Medicine ID to delete: ")
                confirm = input(f"Confirm delete Medicine ID {med_id}? (y/n): ").strip().lower()
                if confirm == "y":
                    medicine_service.DeleteMedicine(med_id)
                    print("Medicine deleted successfully.")
                else:
                    print("Delete cancelled.")
            except MedicineNotFoundException as exc:
                print(exc)
            except ValueError:
                print("Invalid Medicine ID.")
            except Exception as exc:
                print("Error deleting medicine:", exc)

        elif choice == 4:
            meds = medicine_service.SearchMedicines(include_expired=True)
            print("\n========== ALL MEDICINES ==========")
            for m in meds:
                _print_medicine_line(m)

        elif choice == 5:
            q = input("Enter Medicine Name / Brand / Category keyword: ").strip()
            meds = medicine_service.SearchMedicines(query=q, include_expired=True)
            print(f"\nFound {len(meds)} medicine(s):")
            for m in meds:
                _print_medicine_line(m)

        elif choice == 6:
            break
        else:
            print("Invalid choice.")


def inventory_management_menu(inventory_service, user):
    if not _require_admin(user):
        return

    while True:
        print("\n========== INVENTORY MANAGEMENT ==========")
        print("1. View Full Inventory")
        print("2. Update Stock / Reorder Level / Batch / Expiry")
        print("3. View Low-Stock Alerts")
        print("4. View Expired Medicine Alerts")
        print("5. Back to Main Menu")

        try:
            choice = _prompt_int("Enter your choice: ")
        except ValueError:
            print("Please enter a valid number.")
            continue

        if choice == 1:
            items = inventory_service.GetAllInventory()
            print("\n========== INVENTORY LIST ==========")
            for inv in items:
                flags = []
                if inv.StockQuantity <= inv.ReorderLevel:
                    flags.append("LOW STOCK")
                if inv.IsExpired:
                    flags.append("EXPIRED")
                tag = f" [{' | '.join(flags)}]" if flags else ""
                print(
                    f"  Med ID: {inv.MedicineID} | {inv.MedicineName} ({inv.Brand}) | "
                    f"Stock: {inv.StockQuantity} | Reorder: {inv.ReorderLevel} | "
                    f"Batch: {inv.BatchNumber} | Exp: {inv.ExpiryDate}{tag}"
                )

        elif choice == 2:
            try:
                med_id = _prompt_int("Enter Medicine ID: ")
                existing = inventory_service.GetInventoryByMedicineId(med_id)
                print(f"Current: {existing}")
                qty = _prompt_int(f"New Stock Quantity [{existing.StockQuantity}]: ")
                reorder = _prompt_int(f"New Reorder Level [{existing.ReorderLevel}]: ")
                batch = input(f"New Batch Number [{existing.BatchNumber}]: ").strip() or existing.BatchNumber
                expiry = input(f"New Expiry Date (YYYY-MM-DD) [{existing.ExpiryDate}]: ").strip() or str(existing.ExpiryDate)
                updated = inventory_service.UpdateInventory(med_id, qty, reorder, batch, expiry)
                print("Inventory updated:", updated)
            except Exception as exc:
                print("Error updating inventory:", exc)

        elif choice == 3:
            low = inventory_service.GetLowStockItems()
            print(f"\n========== LOW-STOCK ALERTS ({len(low)}) ==========")
            for inv in low:
                print(f"  Med ID: {inv.MedicineID} | {inv.MedicineName} | Stock: {inv.StockQuantity} (Reorder <= {inv.ReorderLevel})")

        elif choice == 4:
            exp = inventory_service.GetExpiredItems()
            print(f"\n========== EXPIRED MEDICINE ALERTS ({len(exp)}) ==========")
            for inv in exp:
                print(f"  Med ID: {inv.MedicineID} | {inv.MedicineName} | Batch: {inv.BatchNumber} | Expired: {inv.ExpiryDate}")

        elif choice == 5:
            break
        else:
            print("Invalid choice.")


def browse_medicines_menu(medicine_service, category_service):
    while True:
        print("\n========== BROWSE & SEARCH MEDICINES ==========")
        print("1. Browse All Available Medicines")
        print("2. Search by Name / Brand / Category")
        print("3. Filter by Price Range & Stock Availability")
        print("4. View Medicine Details")
        print("5. Back to Main Menu")

        try:
            choice = _prompt_int("Enter your choice: ")
        except ValueError:
            print("Please enter a valid number.")
            continue

        if choice == 1:
            meds = medicine_service.SearchMedicines(in_stock_only=True, include_expired=False)
            print(f"\n========== AVAILABLE MEDICINES ({len(meds)}) ==========")
            for m in meds:
                _print_medicine_line(m)

        elif choice == 2:
            kw = input("Enter search keyword: ").strip()
            meds = medicine_service.SearchMedicines(query=kw, include_expired=False)
            print(f"\nFound {len(meds)} medicine(s):")
            for m in meds:
                _print_medicine_line(m)

        elif choice == 3:
            try:
                print("--- Categories (0 for All) ---")
                for c in category_service.GetAllCategories():
                    print(f"  {c.CategoryID}. {c.CategoryName}")
                cat_in = _prompt_int("Category ID (0 for all): ")
                min_in = input("Min Price (blank for none): ").strip()
                max_in = input("Max Price (blank for none): ").strip()
                in_stock = input("In Stock Only? (y/n): ").strip().lower() == "y"

                meds = medicine_service.SearchMedicines(
                    category_id=cat_in if cat_in > 0 else None,
                    min_price=float(min_in) if min_in else None,
                    max_price=float(max_in) if max_in else None,
                    in_stock_only=in_stock,
                    include_expired=False,
                )
                print(f"\nMatching Medicines ({len(meds)}):")
                for m in meds:
                    _print_medicine_line(m)
            except ValueError:
                print("Invalid filter input.")

        elif choice == 4:
            try:
                med_id = _prompt_int("Enter Medicine ID: ")
                m = medicine_service.GetMedicineById(med_id)
                print("\n--- Medicine Details ---")
                print(f"  Name        : {m.MedicineName}")
                print(f"  Brand       : {m.Brand}")
                print(f"  Generic     : {m.GenericName}")
                print(f"  Category    : {m.CategoryName}")
                print(f"  Form/Pack   : {m.DosageForm} ({m.Strength})")
                print(f"  Price       : INR {m.Price:.2f}")
                print(f"  Stock       : {m.StockQuantity} (Batch: {m.BatchNumber}, Exp: {m.ExpiryDate})")
                print(f"  Prescription: {'Required' if m.RequiresPrescription else 'Not Required'}")
                print(f"  Description : {m.Description}")
            except MedicineNotFoundException as exc:
                print(exc)
            except ValueError:
                print("Invalid Medicine ID.")

        elif choice == 5:
            break
        else:
            print("Invalid choice.")


def cart_and_checkout_menu(cart: list, medicine_service, order_service, user):
    while True:
        print("\n========== SHOPPING CART & CHECKOUT ==========")
        print("1. Add Medicine to Cart")
        print("2. Update Cart Quantity")
        print("3. Remove Medicine from Cart")
        print("4. View Cart & Total Amount")
        print("5. Checkout & Place Order")
        print("6. Back to Main Menu")

        try:
            choice = _prompt_int("Enter your choice: ")
        except ValueError:
            print("Please enter a valid number.")
            continue

        if choice == 1:
            try:
                med_id = _prompt_int("Enter Medicine ID to add: ")
                qty = _prompt_int("Enter Quantity: ")
                if qty <= 0:
                    print("Quantity must be at least 1.")
                    continue
                med = medicine_service.GetMedicineById(med_id)
                if med.IsExpired:
                    raise ExpiredMedicineException(f"'{med.MedicineName}' is expired and cannot be purchased.")
                existing = next((c for c in cart if c["MedicineID"] == med_id), None)
                total_req = qty + (existing["Quantity"] if existing else 0)
                if total_req > med.StockQuantity:
                    raise InsufficientStockException(
                        f"Only {med.StockQuantity} unit(s) available for '{med.MedicineName}'."
                    )
                if existing:
                    existing["Quantity"] = total_req
                else:
                    cart.append({
                        "MedicineID": med.MedicineID,
                        "MedicineName": med.MedicineName,
                        "Price": med.Price,
                        "RequiresPrescription": med.RequiresPrescription,
                        "Quantity": qty,
                    })
                print(f"Added {qty} x {med.MedicineName} to cart.")
            except Exception as exc:
                print("Cart Error:", exc)

        elif choice == 2:
            try:
                med_id = _prompt_int("Enter Medicine ID in cart: ")
                item = next((c for c in cart if c["MedicineID"] == med_id), None)
                if not item:
                    print("Medicine not found in cart.")
                    continue
                qty = _prompt_int("Enter New Quantity (0 to remove): ")
                if qty <= 0:
                    cart.remove(item)
                    print("Removed item from cart.")
                else:
                    med = medicine_service.GetMedicineById(med_id)
                    if qty > med.StockQuantity:
                        print(f"Only {med.StockQuantity} unit(s) in stock.")
                        continue
                    item["Quantity"] = qty
                    print("Cart quantity updated.")
            except ValueError:
                print("Invalid input.")

        elif choice == 3:
            try:
                med_id = _prompt_int("Enter Medicine ID to remove: ")
                before = len(cart)
                cart[:] = [c for c in cart if c["MedicineID"] != med_id]
                print("Item removed." if len(cart) < before else "Item not in cart.")
            except ValueError:
                print("Invalid Medicine ID.")

        elif choice == 4:
            print("\n---------- YOUR SHOPPING CART ----------")
            if not cart:
                print("  Cart is empty.")
            else:
                total = 0.0
                for c in cart:
                    sub = c["Price"] * c["Quantity"]
                    total += sub
                    rx = " [Rx Required]" if c["RequiresPrescription"] else ""
                    print(
                        f"  ID {c['MedicineID']} | {c['MedicineName']}{rx} | "
                        f"Qty: {c['Quantity']} x INR {c['Price']:.2f} = INR {sub:.2f}"
                    )
                print(f"  TOTAL AMOUNT: INR {total:.2f}")

        elif choice == 5:
            if not _require_login(user):
                continue
            if not cart:
                print("Your cart is empty.")
                continue
            try:
                default_addr = user.Address or ""
                addr = input(f"Enter Delivery Address [{default_addr}]: ").strip() or default_addr
                print("Payment Methods: 1. UPI  2. Card  3. NetBanking  4. Cash on Delivery")
                pm_map = {1: "UPI", 2: "Card", 3: "NetBanking", 4: "Cash on Delivery"}
                pm_choice = _prompt_int("Choose Payment Method (1-4): ")
                payment_method = pm_map.get(pm_choice, "Cash on Delivery")

                needs_rx = any(c["RequiresPrescription"] for c in cart)
                rx_path = None
                if needs_rx:
                    rx_path = input("Prescription Required! Enter Prescription file path/reference: ").strip()
                notes = input("Order Notes (optional): ").strip() or None

                order = order_service.CreateOrder(
                    customer_id=user.UserID,
                    items=cart,
                    delivery_address=addr,
                    payment_method=payment_method,
                    prescription_path=rx_path,
                    notes=notes,
                )
                cart.clear()
                print(f"\nOrder placed successfully! Order ID: #{order.OrderID}")
                _print_order_summary(order)
            except (
                InsufficientStockException,
                ExpiredMedicineException,
                PrescriptionRequiredException,
                OrderException,
            ) as exc:
                print("Checkout Blocked:", exc)
            except ValueError:
                print("Invalid checkout input.")
            except Exception as exc:
                print("Checkout Error:", exc)

        elif choice == 6:
            break
        else:
            print("Invalid choice.")


def customer_orders_menu(order_service, user):
    if not _require_login(user):
        return

    while True:
        print("\n========== MY ORDERS & TRACKING ==========")
        print("1. View Order History")
        print("2. Track Specific Order Status")
        print("3. Cancel Eligible Order")
        print("4. Back to Main Menu")

        try:
            choice = _prompt_int("Enter your choice: ")
        except ValueError:
            print("Please enter a valid number.")
            continue

        if choice == 1:
            orders = order_service.GetOrdersByCustomerId(user.UserID)
            print(f"\n========== MY ORDER HISTORY ({len(orders)}) ==========")
            if not orders:
                print("  No orders found.")
            for o in orders:
                _print_order_summary(o)

        elif choice == 2:
            try:
                order_id = _prompt_int("Enter Order ID to track: ")
                order = order_service.GetOrderById(order_id)
                if user.Role != "Admin" and order.CustomerID != user.UserID:
                    print("Access denied: You can only track your own orders.")
                    continue
                _print_order_summary(order)
            except OrderException as exc:
                print(exc)
            except ValueError:
                print("Invalid Order ID.")

        elif choice == 3:
            try:
                order_id = _prompt_int("Enter Order ID to cancel: ")
                confirm = input(f"Confirm cancel Order #{order_id}? (y/n): ").strip().lower()
                if confirm != "y":
                    print("Cancellation aborted.")
                    continue
                cancelled = order_service.CancelOrder(order_id, user.UserID, user.Role)
                print(f"Order #{cancelled.OrderID} cancelled. Payment Status: {cancelled.PaymentStatus}")
            except OrderException as exc:
                print("Cannot cancel order:", exc)
            except ValueError:
                print("Invalid Order ID.")

        elif choice == 4:
            break
        else:
            print("Invalid choice.")


def admin_orders_menu(order_service, payment_service, user):
    if not _require_admin(user):
        return

    while True:
        print("\n========== ADMIN ORDER MANAGEMENT ==========")
        print("1. View All Orders")
        print("2. View Pending Orders")
        print("3. Verify / Reject Prescription")
        print("4. Confirm / Update Order Status")
        print("5. Update Payment Status")
        print("6. Back to Main Menu")

        try:
            choice = _prompt_int("Enter your choice: ")
        except ValueError:
            print("Please enter a valid number.")
            continue

        if choice == 1:
            orders = order_service.GetAllOrders()
            print(f"\n========== ALL ORDERS ({len(orders)}) ==========")
            for o in orders:
                _print_order_summary(o)

        elif choice == 2:
            orders = order_service.GetAllOrders(status_filter="Pending")
            print(f"\n========== PENDING ORDERS ({len(orders)}) ==========")
            for o in orders:
                _print_order_summary(o)

        elif choice == 3:
            try:
                order_id = _prompt_int("Enter Order ID: ")
                rx = input("Enter Prescription Decision (Verified / Rejected): ").strip()
                updated = order_service.VerifyPrescription(order_id, rx)
                print(f"Order #{updated.OrderID} PrescriptionStatus -> {updated.PrescriptionStatus}")
            except Exception as exc:
                print("Error updating prescription:", exc)

        elif choice == 4:
            try:
                order_id = _prompt_int("Enter Order ID: ")
                print("Statuses: Confirmed | Preparing | Out for Delivery | Delivered | Rejected | Cancelled")
                new_status = input("Enter New Order Status: ").strip()
                updated = order_service.UpdateOrderStatus(order_id, new_status)
                print(f"Order #{updated.OrderID} OrderStatus -> {updated.OrderStatus}")
            except Exception as exc:
                print("Error updating order status:", exc)

        elif choice == 5:
            try:
                order_id = _prompt_int("Enter Order ID: ")
                print("Payment Statuses: Pending | Paid | Failed | Refunded")
                pay_status = input("Enter New Payment Status: ").strip()
                payment = payment_service.UpdatePaymentStatus(order_id, pay_status)
                print(f"Order #{payment.OrderID} PaymentStatus -> {payment.PaymentStatus}")
            except Exception as exc:
                print("Error updating payment status:", exc)

        elif choice == 6:
            break
        else:
            print("Invalid choice.")


def reports_menu(report_service, user):
    if not _require_admin(user):
        return

    while True:
        print("\n========== PHARMACY REPORTS & DASHBOARD ==========")
        print("1. Dashboard Summary")
        print("2. Daily Sales Report")
        print("3. Monthly Sales Report")
        print("4. Most Frequently Ordered Medicines")
        print("5. Full Inventory, Low-Stock & Expiry Report")
        print("6. Back to Main Menu")

        try:
            choice = _prompt_int("Enter your choice: ")
        except ValueError:
            print("Please enter a valid number.")
            continue

        if choice == 1:
            summary = report_service.GetDashboardSummary()
            print("\n--- Dashboard KPIs ---")
            for k, v in summary.items():
                print(f"  {k}: {v}")

        elif choice == 2:
            rows = report_service.GetDailySalesReport(days=14)
            print("\n--- Daily Sales Report (Last 14 Days) ---")
            for r in rows:
                print(f"  {r['date']} | Orders: {r['orders']} | Revenue: INR {r['revenue']:.2f}")

        elif choice == 3:
            rows = report_service.GetMonthlySalesReport(months=12)
            print("\n--- Monthly Sales Report ---")
            for r in rows:
                print(f"  {r['month']} | Orders: {r['orders']} | Revenue: INR {r['revenue']:.2f}")

        elif choice == 4:
            rows = report_service.GetTopOrderedMedicines(limit=10)
            print("\n--- Most Frequently Ordered Medicines ---")
            for r in rows:
                print(
                    f"  {r['medicine_name']} ({r['brand']}) | "
                    f"Units Sold: {r['units_sold']} | Revenue: INR {r['revenue']:.2f}"
                )

        elif choice == 5:
            rep = report_service.GetInventoryReport()
            print(f"\n--- Inventory Valuation: INR {rep['total_stock_value']:.2f} ---")
            print(f"Low-Stock Items ({len(rep['low_stock'])}):")
            for item in rep["low_stock"]:
                print(f"  * {item['medicine_name']} -> Stock: {item['stock_quantity']} (Reorder <= {item['reorder_level']})")
            print(f"Expired Items ({len(rep['expired'])}):")
            for item in rep["expired"]:
                print(f"  * {item['medicine_name']} (Batch {item['batch_number']}) -> Expired: {item['expiry_date']}")

        elif choice == 6:
            break
        else:
            print("Invalid choice.")


def database_sync_menu(mongo_sync_service):
    while True:
        print("\n========== DATABASE CONNECTIONS (SQL SERVER + MONGODB) ==========")
        print("1. Check SQL Server & MongoDB Connection Status")
        print("2. Sync All MediCart Data from SQL Server to MongoDB")
        print("3. Back to Main Menu")

        try:
            choice = _prompt_int("Enter your choice: ")
        except ValueError:
            print("Please enter a valid number.")
            continue

        if choice == 1:
            status = mongo_sync_service.CheckConnections()
            print("\n--- Database Connection Status ---")
            print(f"  SQL Server : {status['sqlserver']}")
            print(f"  MongoDB    : {status['mongodb']}")

        elif choice == 2:
            try:
                counts = mongo_sync_service.SyncAllToMongo()
                print("\nSynced collections to MongoDB:")
                for col, count in counts.items():
                    print(f"  {col}: {count} document(s)")
            except DatabaseConnectionException as exc:
                print("MongoDB Sync Error:", exc)
            except Exception as exc:
                print("Error syncing to MongoDB:", exc)

        elif choice == 3:
            break
        else:
            print("Invalid choice.")


def main():
    user_service = UserServiceImpl()
    pharmacy_service = PharmacyServiceImpl()
    category_service = CategoryServiceImpl()
    medicine_service = MedicineServiceImpl()
    inventory_service = InventoryServiceImpl()
    order_service = OrderServiceImpl()
    payment_service = PaymentServiceImpl()
    report_service = ReportServiceImpl()
    mongo_sync_service = MongoSyncService()

    authenticated_user = None
    cart = []

    while True:
        who = (
            f"{authenticated_user.FirstName} ({authenticated_user.Role})"
            if authenticated_user
            else "Guest"
        )
        print("\n========== MEDICART PHARMACY SYSTEM ==========")
        print(f"Logged in as: {who} | Cart Items: {sum(c['Quantity'] for c in cart)}")
        print("1. Customer Registration")
        print("2. User Login (Customer / Admin)")
        print("3. Medicine Management (Admin)")
        print("4. Inventory Management (Admin)")
        print("5. Browse & Search Medicines")
        print("6. Shopping Cart & Order Placement (Customer)")
        print("7. My Orders & Tracking (Customer)")
        print("8. Order & Prescription Management (Admin)")
        print("9. Reports & Dashboard (Admin)")
        print("10. Profile Management")
        print("11. Database Connection & MongoDB Sync")
        print("12. Exit")

        try:
            choice = _prompt_int("Enter your choice: ")
        except ValueError:
            print("Please enter a valid number.")
            continue

        if choice == 1:
            try:
                first_name = input("Enter First Name: ").strip()
                last_name = input("Enter Last Name: ").strip()
                email = input("Enter Email: ").strip().lower()
                phone = input("Enter Phone Number: ").strip()
                address = input("Enter Delivery Address: ").strip()
                username = input("Enter Username: ").strip()
                password = input("Enter Password (min 4 chars): ")

                new_user = User(
                    None, first_name, last_name, email, phone, address, username, "", "Customer"
                )
                authenticated_user = user_service.RegisterUser(new_user, password)
                print(f"\nRegistration successful! Welcome, {authenticated_user.FirstName}.")
            except Exception as exc:
                print("Registration Error:", exc)

        elif choice == 2:
            username = input("Enter Username or Email: ").strip()
            password = input("Enter Password: ")
            try:
                authenticated_user = user_service.Authenticate(username, password)
                print(
                    f"\nLogin successful! Welcome {authenticated_user.FirstName} "
                    f"({authenticated_user.Role})."
                )
            except AuthenticationException as exc:
                authenticated_user = None
                print("Login Error:", exc)
            except Exception as exc:
                print("Error during login:", exc)

        elif choice == 3:
            medicine_management_menu(
                medicine_service, category_service, pharmacy_service, authenticated_user
            )

        elif choice == 4:
            inventory_management_menu(inventory_service, authenticated_user)

        elif choice == 5:
            browse_medicines_menu(medicine_service, category_service)

        elif choice == 6:
            cart_and_checkout_menu(cart, medicine_service, order_service, authenticated_user)

        elif choice == 7:
            customer_orders_menu(order_service, authenticated_user)

        elif choice == 8:
            admin_orders_menu(order_service, payment_service, authenticated_user)

        elif choice == 9:
            reports_menu(report_service, authenticated_user)

        elif choice == 10:
            if not _require_login(authenticated_user):
                continue
            try:
                print("\n--- Update Profile (leave blank to keep current) ---")
                authenticated_user.FirstName = input(f"First Name [{authenticated_user.FirstName}]: ").strip() or authenticated_user.FirstName
                authenticated_user.LastName = input(f"Last Name [{authenticated_user.LastName}]: ").strip() or authenticated_user.LastName
                authenticated_user.Email = input(f"Email [{authenticated_user.Email}]: ").strip() or authenticated_user.Email
                authenticated_user.PhoneNumber = input(f"Phone [{authenticated_user.PhoneNumber}]: ").strip() or authenticated_user.PhoneNumber
                authenticated_user.Address = input(f"Address [{authenticated_user.Address or ''}]: ").strip() or authenticated_user.Address
                authenticated_user = user_service.UpdateUserProfile(authenticated_user)
                print("Profile updated successfully!")
            except (UserNotFoundException, Exception) as exc:
                print("Profile Error:", exc)

        elif choice == 11:
            database_sync_menu(mongo_sync_service)

        elif choice == 12:
            print("\nThank you for using MediCart Pharmacy System!")
            break

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
