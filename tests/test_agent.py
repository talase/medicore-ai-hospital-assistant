import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.agent import (
    execute_tool,
    process_chat,
    agent_sessions,
    _validate_args,
)


class FakeCursor:
    def __init__(self, rows=None, rowcount=1):
        self.rows = rows or []
        self.rowcount = rowcount
        self.lastrowid = 77

    def execute(self, *args, **kwargs):
        return None

    def fetchone(self):
        return self.rows.pop(0) if self.rows else None

    def fetchall(self):
        return []

    def close(self):
        return None


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def cursor(self, *args, **kwargs):
        return self._cursor

    def commit(self):
        return None

    def rollback(self):
        return None

    def close(self):
        return None


class AgentTests(unittest.TestCase):
    def setUp(self):
        agent_sessions.clear()

    def test_unknown_tool_name_is_rejected(self):
        result = execute_tool("patient-demo-1", "drop_database", {}, {})
        self.assertEqual(result["status"], "invalid_arguments")

    def test_extra_tool_arguments_are_rejected(self):
        error = _validate_args("list_doctors", {"sql": "SELECT 1"})
        self.assertIn("unsupported", error)

    def test_create_requires_missing_information(self):
        session = {}
        result = execute_tool(
            "patient-demo-1",
            "create_appointment",
            {"doctor_id": 1, "appointment_date": "2027-01-15"},
            session,
        )
        self.assertEqual(result["status"], "missing_information")
        self.assertIn("appointment_time", result["missing"])

    def test_create_requires_backend_confirmation(self):
        session = {}
        with patch("backend.agent._get_doctor", return_value={"id": 1, "name": "Dr. Ahmed", "department": "Dermatology"}), \
             patch("backend.agent.check_availability", return_value={"available": True, "doctor": {"id": 1}}):
            result = execute_tool(
                "patient-demo-1",
                "create_appointment",
                {"doctor_id": 1, "appointment_date": "2027-01-15", "appointment_time": "10:00"},
                session,
            )
        self.assertEqual(result["status"], "confirmation_required")
        self.assertIsNotNone(session["pending_action"])

    def test_conflicting_booking_is_rejected(self):
        session = {}
        with patch("backend.agent._get_doctor", return_value={"id": 1, "name": "Dr. Ahmed", "department": "Dermatology"}), \
             patch("backend.agent.check_availability", return_value={"available": False}):
            result = execute_tool(
                "patient-demo-1",
                "create_appointment",
                {"doctor_id": 1, "appointment_date": "2027-01-15", "appointment_time": "10:00"},
                session,
            )
        self.assertEqual(result["status"], "conflict")

    def test_unauthorized_appointment_access_is_rejected(self):
        result = execute_tool("unknown-conversation", "get_authorized_appointments", {}, {})
        self.assertIn("Unauthorized", result["error"])

    def test_cancel_requires_confirmation(self):
        session = {}
        result = execute_tool(
            "patient-demo-1",
            "cancel_appointment",
            {"appointment_id": 123},
            session,
        )
        self.assertEqual(result["status"], "confirmation_required")

    def test_confirmed_cancellation_succeeds_without_real_patient_data(self):
        cursor = FakeCursor(rows=[(123,)])
        cursor.rowcount = 1
        connection = FakeConnection(cursor)
        session = {"confirmation_granted": True}
        with patch("backend.agent.get_db_connection", return_value=connection):
            result = execute_tool(
                "patient-demo-1",
                "cancel_appointment",
                {"appointment_id": 123},
                session,
            )
        self.assertEqual(result["status"], "success")

    def test_confirmed_rescheduling_succeeds(self):
        cursor = FakeCursor(rows=[(123, 1), None])
        cursor.rowcount = 1
        connection = FakeConnection(cursor)
        session = {"confirmation_granted": True}
        with patch("backend.agent.get_db_connection", return_value=connection):
            result = execute_tool(
                "patient-demo-1",
                "reschedule_appointment",
                {"appointment_id": 123, "appointment_date": "2027-01-16", "appointment_time": "11:30"},
                session,
            )
        self.assertEqual(result["status"], "success")

    def test_api_failure_returns_safe_rag_fallback(self):
        with patch("backend.agent.call_gemini", side_effect=RuntimeError("API unavailable")), \
             patch("backend.agent.retrieve_information", return_value=["Dr. Ahmed — Dermatology"]):
            result = process_chat("patient-demo-1", "Which dermatologist is available?")
        self.assertIn("Dr. Ahmed", result["reply"])

    def test_possible_emergency_returns_safe_message_without_tool_call(self):
        with patch("backend.agent.call_gemini") as call:
            result = process_chat("patient-demo-1", "I have severe chest pain")
        call.assert_not_called()
        self.assertIn("emergency services", result["reply"])

    def test_multiturn_yes_confirm_my_appointment_uses_pending_action(self):
        request_confirmation = {
            "candidates": [{"content": {"parts": [{"functionCall": {
                "name": "create_appointment",
                "args": {"doctor_id": 1, "appointment_date": "2027-01-15", "appointment_time": "10:00"},
            }}]}}]
        }
        model_reply = {"candidates": [{"content": {"parts": [{"text": "Please explicitly confirm the appointment."}]}}]}

        with patch("backend.agent.call_gemini", side_effect=[request_confirmation, model_reply]), \
             patch("backend.agent._get_doctor", return_value={"id": 1, "name": "Dr. Ahmed", "department": "Dermatology"}), \
             patch("backend.agent.check_availability", return_value={"available": True, "doctor": {"id": 1}}):
            process_chat("patient-demo-1", "I want to book with doctor 1 on 2027-01-15 at 10:00")

        pending = agent_sessions["patient-demo-1"]["pending_action"]
        self.assertEqual(pending["doctor_id"], 1)
        self.assertEqual(pending["appointment_date"], "2027-01-15")
        self.assertEqual(pending["appointment_time"], "10:00")

        cursor = FakeCursor(rows=[(1,), None, (77,)])
        connection = FakeConnection(cursor)
        with patch("backend.agent.call_gemini") as call, \
             patch("backend.agent._get_doctor", return_value={"id": 1, "name": "Dr. Ahmed", "department": "Dermatology"}), \
             patch("backend.agent.check_availability", return_value={"available": True, "doctor": {"id": 1}}), \
             patch("backend.agent.get_db_connection", return_value=connection):
            confirmed = process_chat("patient-demo-1", "yes confirm my appointment")

        call.assert_not_called()
        self.assertTrue(confirmed["booked"])
        self.assertIn("Dr. Ahmed", confirmed["reply"])
        self.assertIn("2027-01-15", confirmed["reply"])
        self.assertIn("10:00", confirmed["reply"])
        self.assertIsNone(agent_sessions["patient-demo-1"].get("pending_action"))

    def test_confirmation_without_pending_action_is_explained_and_safe(self):
        with patch("backend.agent.call_gemini") as call:
            result = process_chat("patient-demo-1", "yes confirm my appointment")
        call.assert_not_called()
        self.assertFalse(result["booked"])
        self.assertIn("no pending appointment action", result["reply"])

    def test_multiturn_reschedule_confirmation_uses_exact_pending_action(self):
        session = agent_sessions.setdefault("patient-demo-1", {"pending_action": None, "confirmation_granted": False})
        prepared = execute_tool(
            "patient-demo-1",
            "reschedule_appointment",
            {"appointment_id": 123, "appointment_date": "2027-01-16", "appointment_time": "11:30"},
            session,
        )
        self.assertEqual(prepared["status"], "confirmation_required")

        cursor = FakeCursor(rows=[(123, 1), None])
        connection = FakeConnection(cursor)
        with patch("backend.agent.call_gemini") as call, \
             patch("backend.agent.get_db_connection", return_value=connection):
            confirmed = process_chat("patient-demo-1", "confirm rescheduling")

        call.assert_not_called()
        self.assertEqual(confirmed["intent"], "APPOINTMENT_UPDATED")
        self.assertIsNone(session.get("pending_action"))

    def test_multiturn_cancellation_confirmation_uses_exact_pending_action(self):
        session = agent_sessions.setdefault("patient-demo-1", {"pending_action": None, "confirmation_granted": False})
        prepared = execute_tool("patient-demo-1", "cancel_appointment", {"appointment_id": 123}, session)
        self.assertEqual(prepared["status"], "confirmation_required")

        cursor = FakeCursor(rows=[(123,)])
        connection = FakeConnection(cursor)
        with patch("backend.agent.call_gemini") as call, \
             patch("backend.agent.get_db_connection", return_value=connection):
            confirmed = process_chat("patient-demo-1", "yes confirm cancellation")

        call.assert_not_called()
        self.assertEqual(confirmed["intent"], "APPOINTMENT_UPDATED")
        self.assertIsNone(session.get("pending_action"))


class ChatLifecycleIntegrationTests(unittest.TestCase):
    def setUp(self):
        agent_sessions.clear()
        self.client = TestClient(__import__("backend.main", fromlist=["app"]).app)

    def test_show_my_appointments_routes_to_database_not_gemini(self):
        appointments = {"appointments": [{
            "id": 501,
            "doctor_name": "Dr. Fictional",
            "appointment_date": "2027-02-10",
            "appointment_time": "09:30",
        }]}
        with patch("backend.agent.call_gemini") as call, \
             patch("backend.agent.get_authorized_appointments", return_value=appointments):
            response = self.client.post("/chat", json={
                "conversation_id": "patient-demo-1",
                "message": "Show me my appointments",
            })

        call.assert_not_called()
        self.assertEqual(response.status_code, 200)
        self.assertIn("Appointment 501", response.json()["reply"])
        self.assertNotIn("Patients can request appointments", response.json()["reply"])

    def test_post_chat_booking_lifecycle_uses_mysql_verification(self):
        request_confirmation = {
            "candidates": [{"content": {"parts": [{"functionCall": {
                "name": "create_appointment",
                "args": {"doctor_id": 1, "appointment_date": "2027-03-10", "appointment_time": "10:30"},
            }}]}}]
        }
        model_reply = {"candidates": [{"content": {"parts": [{"text": "Please confirm."}]}}]}

        with patch("backend.agent.call_gemini", side_effect=[request_confirmation, model_reply]), \
             patch("backend.agent._get_doctor", return_value={"id": 1, "name": "Dr. Fictional", "department": "Dermatology"}), \
             patch("backend.agent.check_availability", return_value={"available": True, "doctor": {"id": 1}}):
            prepared = self.client.post("/chat", json={
                "conversation_id": "patient-demo-1",
                "message": "Book doctor 1 on 2027-03-10 at 10:30",
            })

        self.assertEqual(prepared.status_code, 200)

        cursor = FakeCursor(rows=[(1,), None, (77,)])
        connection = FakeConnection(cursor)
        with patch("backend.agent.call_gemini") as call, \
             patch("backend.agent._get_doctor", return_value={"id": 1, "name": "Dr. Fictional", "department": "Dermatology"}), \
             patch("backend.agent.check_availability", return_value={"available": True, "doctor": {"id": 1}}), \
             patch("backend.agent.get_db_connection", return_value=connection):
            confirmed = self.client.post("/chat", json={
                "conversation_id": "patient-demo-1",
                "message": "yes confirm my appointment",
            })

        call.assert_not_called()
        self.assertTrue(confirmed.json()["booked"])
        self.assertIn("Dr. Fictional", confirmed.json()["reply"])

    def test_post_chat_reschedule_and_cancel_require_confirmation(self):
        cursor_reschedule = FakeCursor(rows=[(123, 1), None])
        connection_reschedule = FakeConnection(cursor_reschedule)
        with patch("backend.agent.get_db_connection", return_value=connection_reschedule):
            prepared = self.client.post("/chat", json={
                "conversation_id": "patient-demo-1",
                "message": "Reschedule appointment 123 to 2027-04-12 at 14:30",
            })
        self.assertIn("confirm", prepared.json()["reply"].lower())

        cursor_reschedule_confirm = FakeCursor(rows=[(123, 1), None])
        connection_reschedule_confirm = FakeConnection(cursor_reschedule_confirm)
        with patch("backend.agent.call_gemini") as call, \
             patch("backend.agent.get_db_connection", return_value=connection_reschedule_confirm):
            confirmed = self.client.post("/chat", json={
                "conversation_id": "patient-demo-1",
                "message": "confirm rescheduling",
            })
        call.assert_not_called()
        self.assertEqual(confirmed.json()["intent"], "APPOINTMENT_UPDATED")

        prepared_cancel = self.client.post("/chat", json={
            "conversation_id": "patient-demo-1",
            "message": "Cancel appointment 456",
        })
        self.assertIn("confirm", prepared_cancel.json()["reply"].lower())

        cursor_cancel = FakeCursor(rows=[(456,)])
        connection_cancel = FakeConnection(cursor_cancel)
        with patch("backend.agent.call_gemini") as call, \
             patch("backend.agent.get_db_connection", return_value=connection_cancel):
            cancelled = self.client.post("/chat", json={
                "conversation_id": "patient-demo-1",
                "message": "yes confirm cancellation",
            })
        call.assert_not_called()
        self.assertEqual(cancelled.json()["intent"], "APPOINTMENT_UPDATED")


if __name__ == "__main__":
    unittest.main()
