from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.tenants.models import Membership, RoleChoices, Tenant


class BADocumentApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(email="admin@example.com", username="admin", password="Secret12345")
        self.author = User.objects.create_user(email="author@example.com", username="author", password="Secret12345")

        self.tenant_one = Tenant.objects.create(name="Firma A", slug="firma-a")
        self.tenant_two = Tenant.objects.create(name="Firma B", slug="firma-b")

        Membership.objects.create(tenant=self.tenant_one, user=self.admin, role=RoleChoices.ADMIN)
        Membership.objects.create(tenant=self.tenant_one, user=self.author, role=RoleChoices.AUTHOR)
        Membership.objects.create(tenant=self.tenant_two, user=self.admin, role=RoleChoices.ADMIN)

        self.admin_token = Token.objects.create(user=self.admin)
        self.author_token = Token.objects.create(user=self.author)

    def _auth(self, token, tenant_slug):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}", HTTP_X_TENANT_SLUG=tenant_slug)

    def test_tenant_isolation_for_document_list(self):
        self._auth(self.admin_token, "firma-a")
        create_response = self.client.post(
            "/api/ba/documents/",
            {
                "title": "BA Gefahrstoff X",
                "ba_type": "hazardous_substance",
                "content": {
                    "taetigkeit": "Umfuellen",
                    "gefahrstoff_bezeichnung": "Aceton",
                    "gefahren": "Leicht entzuendlich und reizend.",
                    "schutzmassnahmen": "Nur bei wirksamer Absaugung arbeiten.",
                    "notfall": "Zundquellen entfernen und Bereich lueften.",
                    "erste_hilfe": "Bei Einatmen Frischluft zufuehren.",
                    "entsorgung": "Als gefaehrlichen Abfall entsorgen.",
                },
            },
            format="json",
        )
        self.assertEqual(create_response.status_code, 201)

        list_tenant_one = self.client.get("/api/ba/documents/")
        self.assertEqual(list_tenant_one.status_code, 200)
        self.assertEqual(len(list_tenant_one.data), 1)

        self._auth(self.admin_token, "firma-b")
        list_tenant_two = self.client.get("/api/ba/documents/")
        self.assertEqual(list_tenant_two.status_code, 200)
        self.assertEqual(len(list_tenant_two.data), 0)

    def test_submit_and_approve_flow(self):
        self._auth(self.author_token, "firma-a")
        create_response = self.client.post(
            "/api/ba/documents/",
            {
                "title": "BA Maschine M1",
                "ba_type": "work_equipment",
                "content": {
                    "taetigkeit": "Bedienung",
                    "arbeitsmittel": "Leiter",
                    "hazards": "Absturzgefahr bei unsachgemaessem Aufstieg.",
                    "operation": "Leiter vor Nutzung pruefen und sichern.",
                    "fault": "Bei Schaeden sofort ausser Betrieb nehmen.",
                    "erste_hilfe": "Erste Hilfe leisten und Notruf absetzen.",
                },
            },
            format="json",
        )
        self.assertEqual(create_response.status_code, 201)
        document_id = create_response.data["id"]

        submit_response = self.client.post(f"/api/ba/documents/{document_id}/submit/")
        self.assertEqual(submit_response.status_code, 200)

        self._auth(self.admin_token, "firma-a")
        approve_response = self.client.post(f"/api/ba/documents/{document_id}/approve/")
        self.assertEqual(approve_response.status_code, 200)

        detail = self.client.get(f"/api/ba/documents/{document_id}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["status"], "approved")

    def test_submit_rejects_incomplete_document(self):
        self._auth(self.author_token, "firma-a")
        create_response = self.client.post(
            "/api/ba/documents/",
            {
                "title": "BA unvollstaendig",
                "ba_type": "work_equipment",
                "content": {"operation": "Kurztext"},
            },
            format="json",
        )
        self.assertEqual(create_response.status_code, 201)
        document_id = create_response.data["id"]

        submit_response = self.client.post(f"/api/ba/documents/{document_id}/submit/")
        self.assertEqual(submit_response.status_code, 400)
        self.assertIn("missing_sections", submit_response.data)

    def test_export_pdf_returns_file(self):
        self._auth(self.author_token, "firma-a")
        create_response = self.client.post(
            "/api/ba/documents/",
            {
                "title": "BA Export",
                "ba_type": "hazardous_substance",
                "content": {
                    "taetigkeit": "Reinigung",
                    "gefahrstoff_bezeichnung": "Aceton",
                    "gefahren": "Leicht entzuendlich.",
                    "schutzmassnahmen": "Absaugung nutzen.",
                    "notfall": "Zundquellen entfernen.",
                    "erste_hilfe": "Frischluft zufuehren.",
                    "entsorgung": "Als Sonderabfall entsorgen.",
                },
            },
            format="json",
        )
        self.assertEqual(create_response.status_code, 201)
        document_id = create_response.data["id"]

        export_response = self.client.get(f"/api/ba/documents/{document_id}/export_pdf/")
        self.assertEqual(export_response.status_code, 200)
        self.assertEqual(export_response["Content-Type"], "application/pdf")

    def test_wizard_generate_draft(self):
        self._auth(self.author_token, "firma-a")
        start = self.client.post(
            "/api/wizard/sessions/",
            {
                "ba_type": "hazardous_substance",
                "answers": {},
            },
            format="json",
        )
        self.assertEqual(start.status_code, 201)
        wizard_id = start.data["id"]

        answers = ["Reinigung", "Aceton", "Einatmen", "Schutzhandschuhe", "Augendusche nutzen"]
        for answer in answers:
            response = self.client.post(f"/api/wizard/sessions/{wizard_id}/answer/", {"answer": answer}, format="json")
            self.assertEqual(response.status_code, 200)

        generate = self.client.post(
            f"/api/wizard/sessions/{wizard_id}/generate_draft/",
            {"title": "BA Aceton"},
            format="json",
        )
        self.assertEqual(generate.status_code, 201)
        self.assertEqual(generate.data["title"], "BA Aceton")
