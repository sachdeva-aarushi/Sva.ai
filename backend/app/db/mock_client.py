"""
In-memory Mock Supabase client for testing Supabase repositories and RLS policies
without requiring external network connections.
"""
import copy
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class MockAPIResponse:
    def __init__(self, data: Any):
        self.data = data


class MockTableQuery:
    def __init__(self, table_name: str, db: "MockSupabaseClient"):
        self.table_name = table_name
        self.db = db
        self.conditions: List[tuple] = []
        self._limit: Optional[int] = None
        self._is_single: bool = False
        self._action = "select"
        self._payload: Any = None

    def select(self, columns: str = "*") -> "MockTableQuery":
        self._action = "select"
        return self

    def insert(self, data: Any) -> "MockTableQuery":
        self._action = "insert"
        self._payload = [data] if isinstance(data, dict) else list(data)
        return self

    def upsert(self, data: Any) -> "MockTableQuery":
        self._action = "upsert"
        self._payload = [data] if isinstance(data, dict) else list(data)
        return self

    def update(self, data: Dict[str, Any]) -> "MockTableQuery":
        self._action = "update"
        self._payload = data
        return self

    def delete(self) -> "MockTableQuery":
        self._action = "delete"
        return self

    def eq(self, column: str, value: Any) -> "MockTableQuery":
        self.conditions.append((column, value))
        return self

    def limit(self, count: int) -> "MockTableQuery":
        self._limit = count
        return self

    def single(self) -> "MockTableQuery":
        self._is_single = True
        return self

    def execute(self) -> MockAPIResponse:
        return self.db._execute_query(self)


class MockSupabaseClient:
    """
    Mock Supabase client simulating PostgreSQL storage, indexes, RLS and stored procedures.
    """
    def __init__(self, user_id: Optional[str] = None, is_service_role: bool = True):
        self.user_id = user_id
        self.is_service_role = is_service_role
        self.tables: Dict[str, List[Dict[str, Any]]] = {
            "profiles": [],
            "emergency_contacts": [],
            "conversations": [],
            "messages": [],
            "patient_cases": [],
            "patients": [],
            "triage_assessments": [],
            "incidents": [],
            "outbox": [],
            "call_attempts": [],
            "checkins": [],
            "caregivers": [],
            "caregiver_slots": [],
            "caregiver_documents": [],
            "caregiver_reviews": [],
            "matching_campaigns": [],
            "availability_requests": [],
            "bookings": [],
            "matches": [],
            "audit_log": [],
        }

    def as_user(self, user_id: str) -> "MockSupabaseClient":
        """Returns a client instance authenticated as a specific user with RLS applied."""
        new_client = MockSupabaseClient(user_id=user_id, is_service_role=False)
        new_client.tables = self.tables
        return new_client

    def as_service_role(self) -> "MockSupabaseClient":
        """Returns a service role client instance bypassing RLS."""
        new_client = MockSupabaseClient(user_id=None, is_service_role=True)
        new_client.tables = self.tables
        return new_client

    def table(self, table_name: str) -> MockTableQuery:
        return MockTableQuery(table_name, self)

    def rpc(self, function_name: str, params: Dict[str, Any]) -> MockTableQuery:
        """Simulates stored procedures such as claim_booking."""
        query = MockTableQuery("rpc", self)
        query._action = "rpc"
        query._payload = (function_name, params)
        return query

    def _matches_conditions(self, row: Dict[str, Any], conditions: List[tuple]) -> bool:
        for col, val in conditions:
            # support str comparison for UUIDs or enums
            row_val = row.get(col)
            if str(row_val) != str(val) and row_val != val:
                return False
        return True

    def _apply_rls_filter(self, table_name: str, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Simulate RLS policies on SELECT."""
        if self.is_service_role:
            return rows

        if table_name == "emergency_contacts":
            return [r for r in rows if r.get("user_id") == self.user_id]
        elif table_name in ("profiles", "conversations", "messages", "patient_cases", "incidents", "checkins", "bookings", "matching_campaigns"):
            return [r for r in rows if r.get("user_id") == self.user_id or r.get("id") == self.user_id]
        elif table_name == "caregivers":
            # Direct access to base table only returns user's own caregiver record
            return [r for r in rows if r.get("user_id") == self.user_id]
        elif table_name == "public_caregivers":
            # Public view: verified only, and phone_number column excluded
            result = []
            for r in rows:
                if r.get("verification_status") == "verified" and r.get("is_available", True):
                    copy_row = copy.deepcopy(r)
                    copy_row.pop("phone_number", None)
                    result.append(copy_row)
            return result
        return rows

    def _execute_query(self, query: MockTableQuery) -> MockAPIResponse:
        table_name = query.table_name

        # 1. Stored Procedure RPC execution
        if query._action == "rpc":
            fn_name, params = query._payload
            if fn_name == "claim_booking":
                return MockAPIResponse(self._exec_claim_booking(params["p_campaign_id"], params["p_caregiver_id"]))
            return MockAPIResponse({"error": f"Unknown RPC {fn_name}"})

        # Virtual view support
        if table_name == "public_caregivers":
            rows = self._apply_rls_filter("public_caregivers", self.tables.get("caregivers", []))
            return MockAPIResponse(rows)

        if table_name not in self.tables:
            self.tables[table_name] = []

        raw_rows = self.tables[table_name]

        # 2. SELECT Action
        if query._action == "select":
            filtered = [r for r in raw_rows if self._matches_conditions(r, query.conditions)]
            filtered = self._apply_rls_filter(table_name, filtered)

            if query._limit is not None:
                filtered = filtered[:query._limit]

            if query._is_single:
                return MockAPIResponse(copy.deepcopy(filtered[0]) if filtered else None)
            return MockAPIResponse(copy.deepcopy(filtered))

        # 3. INSERT Action
        elif query._action == "insert":
            inserted = []
            for item in query._payload:
                row = copy.deepcopy(item)
                if "id" not in row or not row["id"]:
                    row["id"] = str(uuid.uuid4())
                if "created_at" not in row:
                    row["created_at"] = datetime.now(timezone.utc).isoformat()

                # RLS check on insert
                if not self.is_service_role and self.user_id:
                    if table_name in ("emergency_contacts", "patient_cases", "incidents"):
                        row["user_id"] = self.user_id

                raw_rows.append(row)
                inserted.append(copy.deepcopy(row))
            return MockAPIResponse(inserted)

        # 4. UPSERT Action
        elif query._action == "upsert":
            upserted = []
            for item in query._payload:
                row = copy.deepcopy(item)
                item_id = row.get("id")
                idx = -1
                if item_id:
                    for i, existing in enumerate(raw_rows):
                        if str(existing.get("id")) == str(item_id):
                            idx = i
                            break
                if idx >= 0:
                    raw_rows[idx].update(row)
                    upserted.append(copy.deepcopy(raw_rows[idx]))
                else:
                    if "id" not in row:
                        row["id"] = str(uuid.uuid4())
                    raw_rows.append(row)
                    upserted.append(copy.deepcopy(row))
            return MockAPIResponse(upserted)

        # 5. UPDATE Action
        elif query._action == "update":
            updated = []
            for r in raw_rows:
                if self._matches_conditions(r, query.conditions):
                    # Check RLS
                    if not self.is_service_role and self.user_id:
                        if r.get("user_id") and r.get("user_id") != self.user_id:
                            continue
                    r.update(copy.deepcopy(query._payload))
                    updated.append(copy.deepcopy(r))
            return MockAPIResponse(updated)

        # 6. DELETE Action
        elif query._action == "delete":
            kept = []
            deleted = []
            for r in raw_rows:
                if self._matches_conditions(r, query.conditions):
                    deleted.append(r)
                else:
                    kept.append(r)
            self.tables[table_name] = kept
            return MockAPIResponse(deleted)

        return MockAPIResponse([])

    def _exec_claim_booking(self, campaign_id: str, caregiver_id: str) -> Dict[str, Any]:
        """In-memory atomic single-winner claim simulation matching stored procedure."""
        campaigns = self.tables["matching_campaigns"]
        matching = None
        for c in campaigns:
            if str(c.get("id")) == str(campaign_id):
                matching = c
                break

        if not matching:
            return {"success": False, "error": "CONFLICT", "message": "Campaign not found"}

        if matching.get("winning_caregiver_id") is not None or matching.get("status") not in ("AWAITING_RESPONSES", "RETRYING"):
            return {"success": False, "error": "CONFLICT", "message": "Campaign already claimed or not in active state"}

        now_iso = datetime.now(timezone.utc).isoformat()
        # Atomic lock
        matching["status"] = "BOOKED"
        matching["winning_caregiver_id"] = str(caregiver_id)
        matching["updated_at"] = now_iso

        # Update requests
        requests = self.tables.get("availability_requests", [])
        caregiver_name = f"Caregiver {caregiver_id[:8]}"
        for req in requests:
            if str(req.get("campaign_id")) == str(campaign_id):
                if str(req.get("caregiver_id")) == str(caregiver_id) and req.get("status") == "PENDING":
                    req["status"] = "ACCEPTED"
                    req["responded_at"] = now_iso
                    caregiver_name = req.get("caregiver_name", caregiver_name)
                elif req.get("status") == "PENDING":
                    req["status"] = "WITHDRAWN"

        booking_id = f"book_{uuid.uuid4().hex[:12]}"
        booking = {
            "id": booking_id,
            "case_id": matching.get("case_id"),
            "campaign_id": str(campaign_id),
            "caregiver_id": str(caregiver_id),
            "caregiver_name": caregiver_name,
            "user_id": matching.get("user_id"),
            "status": "CONFIRMED",
            "scheduled_time": "same_day",
            "service_location": "Patient Address",
            "notes": "Confirmed via sva.ai atomic single-winner claim",
            "created_at": now_iso,
            "updated_at": now_iso,
        }
        self.tables["bookings"].append(booking)
        matching["booking_id"] = booking_id

        return {
            "success": True,
            "booking_id": booking_id,
            "campaign_id": str(campaign_id),
            "caregiver_id": str(caregiver_id),
            "status": "CONFIRMED",
        }
