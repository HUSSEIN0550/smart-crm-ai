"""Exercise an isolated copy of the app using synthetic tickets and no API key."""

import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient


class TicketWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        root = Path(__file__).resolve().parents[1]
        app_dir = Path(tmp.name) / "backend"
        app_dir.mkdir()
        for source in (root / "backend").glob("*.py"):
            shutil.copyfile(source, app_dir / source.name)
        shutil.copytree(root / "frontend", app_dir.parent / "frontend")
        sys.path.insert(0, str(app_dir))
        cls.addClassCleanup(sys.path.remove, str(app_dir))
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            import main

        cls.addClassCleanup(main.engine.dispose)
        cls.client = TestClient(main.app)
        cls.addClassCleanup(cls.client.close)

    def test_dashboard(self):
        self.assertEqual(self.client.get("/").json()["status"], "online")
        self.assertIn('id="ticketForm"', self.client.get("/dashboard/").text)
        self.assertEqual(self.client.get("/dashboard/app.js").status_code, 200)

    def test_provider_input_and_fallback(self):
        import ai_service

        with patch.object(ai_service, "client") as mock:
            complete = mock.chat.completions.create
            complete.return_value.choices[0].message.content = (
                '{"sentiment": "محايد", "category": "مبيعات", "suggested_reply": "أهلاً بك"}'
            )
            result = ai_service.analyze_ticket_with_ai("عرض", "طلب عرض سعر")
            self.assertEqual(result["category"], "مبيعات")
            complete.return_value.choices[0].message.content = "{}"
            fallback = ai_service.analyze_ticket_with_ai("عطل", "لا يعمل")
            self.assertEqual(fallback["category"], "دعم فني")

    def test_ticket_lifecycle(self):
        client = self.client
        self.assertEqual(client.get("/tickets/").json(), [])
        ticket = {
            "title": "مشكلة في الفاتورة",
            "description": "تم خصم المبلغ مرتين",
            "customer_email": "demo@example.com",
        }
        created = client.post("/tickets/", json=ticket)
        self.assertEqual(created.status_code, 200)
        item = created.json()
        self.assertEqual(item["status"], "Open")
        self.assertEqual(item["ai_analysis"]["category"], "فواتير ودفع")
        self.assertTrue(item["ai_analysis"]["suggested_reply"])
        self.assertEqual(client.get("/tickets/").json(), [item])
        self.assertEqual(client.get("/tickets/stats").json(),
                         {"total": 1, "open": 1, "closed": 0, "urgent": 1})
        closed = client.patch(f"/tickets/{item['id']}/status", params={"status": "Closed"})
        self.assertEqual(closed.json()["status"], "Closed")
        self.assertEqual(client.get("/tickets/stats").json()["closed"], 1)
        self.assertEqual(client.patch("/tickets/999/status?status=Closed").status_code, 404)


if __name__ == "__main__":
    unittest.main()
