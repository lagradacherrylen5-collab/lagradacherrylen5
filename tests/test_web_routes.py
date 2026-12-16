import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

import database
from app import app


class WebRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path_patch = patch.object(
            database, "DB_PATH", Path(self.temp_dir.name) / "test.db"
        )
        self.db_path_patch.start()
        self.env_patch = patch.dict(os.environ, {
            "BALBAGON_ADMIN_USERNAME": "",
            "BALBAGON_ADMIN_PASSWORD": "",
        })
        self.env_patch.start()
        self.previous_testing = app.config.get("TESTING")
        app.config["TESTING"] = True
        self.client = app.test_client()
        self.client.post("/signup", data={
            "first_name": "Test",
            "last_name": "Administrator",
            "username": "testadmin",
            "password": "SafePass123",
            "confirm_password": "SafePass123",
        })
        self.client.post("/login", data={
            "username": "testadmin",
            "password": "SafePass123",
        })

    def tearDown(self):
        app.config["TESTING"] = self.previous_testing
        self.env_patch.stop()
        self.db_path_patch.stop()
        self.temp_dir.cleanup()

    def add_household(self, number="H-001"):
        return self.client.post("/households", data={
            "action": "add",
            "household_number": number,
            "sitio_purok": "Purok 1",
            "street": "Main Road",
            "barangay": "Balbagon",
        }, follow_redirects=True)

    def resident_form(self, **overrides):
        form = {
            "action": "add",
            "household_id": "1",
            "first_name": "Ada",
            "middle_name": "",
            "last_name": "Resident",
            "sex": "Female",
            "date_of_birth": "1995-01-02",
            "civil_status": "Single",
            "resident_status": "Active",
            "date_registered": "2026-03-16",
        }
        form.update(overrides)
        return form

    def test_dashboard_renders_chart_summaries(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Residents by Sex", response.data)
        self.assertIn(b"Residents by Age Group", response.data)

    def test_resident_update_search_and_pdf_export(self):
        self.add_household()
        self.client.post("/residents", data=self.resident_form(), follow_redirects=True)

        updated = self.client.post("/residents", data=self.resident_form(
            action="update",
            resident_id="1",
            first_name="Ada Updated",
        ), follow_redirects=True)
        self.assertIn(b"Resident record updated.", updated.data)
        self.assertIn(b"Ada Updated", self.client.get("/residents?q=Updated").data)

        report_url = "/reports/export?" + urlencode({
            "type": "Residents",
            "q": "Ada Updated",
        })
        pdf = self.client.get(report_url)
        self.assertEqual(pdf.mimetype, "application/pdf")
        self.assertTrue(pdf.data.startswith(b"%PDF"))

    def test_future_birthdate_and_household_delete_are_rejected(self):
        self.add_household("H-002")
        invalid_resident = self.client.post(
            "/residents",
            data=self.resident_form(
                first_name="Future",
                date_of_birth="2999-01-01",
            ),
            follow_redirects=True,
        )
        self.assertIn(b"not in the future", invalid_resident.data)
        self.assertNotIn(b"Future", self.client.get("/residents").data)

        self.client.post("/residents", data=self.resident_form(), follow_redirects=True)
        deletion = self.client.post(
            "/households/1/delete",
            follow_redirects=True,
        )
        self.assertIn(b"cannot be deleted while it has resident records", deletion.data)
        self.assertIn(b"H-002", self.client.get("/households").data)


if __name__ == "__main__":
    unittest.main()
