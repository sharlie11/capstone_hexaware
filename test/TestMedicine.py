import os
import sys
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from dao.implementation.MedicineServiceImpl import MedicineServiceImpl
from dao.implementation.InventoryServiceImpl import InventoryServiceImpl
from entity.Medicine import Medicine


class TestMedicine(unittest.TestCase):
    """Mirrors Car_Connect/test/TestVehicle.py for MediCart Medicine & Inventory DAO."""

    def setUp(self):
        self.medicine_repo = MedicineServiceImpl()
        self.inventory_repo = InventoryServiceImpl()
        self.created_ids = []

    def tearDown(self):
        for med_id in self.created_ids:
            try:
                self.medicine_repo.DeleteMedicine(med_id)
            except Exception:
                pass

    def test_add_update_and_search_medicine(self):
        med = Medicine(
            MedicineID=None,
            PharmacyID=1,
            CategoryID=1,
            MedicineName="Test-Dolo 650",
            Brand="MicroLabs",
            GenericName="Paracetamol",
            DosageForm="Tablet",
            Strength="650mg",
            Description="Unit test fever relief medicine",
            Price=32.50,
            RequiresPrescription=False,
            StockQuantity=40,
            ReorderLevel=10,
            BatchNumber="TEST-B001",
            ExpiryDate="2028-12-31",
        )
        created = self.medicine_repo.AddMedicine(med)
        self.created_ids.append(created.MedicineID)

        self.assertIsNotNone(created.MedicineID)
        self.assertEqual(created.MedicineName, "Test-Dolo 650")
        self.assertEqual(created.StockQuantity, 40)

        created.Price = 35.00
        updated = self.medicine_repo.UpdateMedicine(created)
        self.assertEqual(updated.Price, 35.00)

        found = self.medicine_repo.SearchMedicines(query="Test-Dolo", in_stock_only=True)
        self.assertTrue(any(m.MedicineID == created.MedicineID for m in found))

    def test_expired_medicines_excluded_from_customer_search(self):
        public_meds = self.medicine_repo.SearchMedicines(include_expired=False)
        self.assertFalse(any(m.IsExpired for m in public_meds))

        all_meds = self.medicine_repo.SearchMedicines(include_expired=True)
        self.assertTrue(any(m.IsExpired for m in all_meds))


if __name__ == "__main__":
    unittest.main()
