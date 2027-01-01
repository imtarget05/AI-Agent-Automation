import json
import os
import tempfile
import threading
from datetime import datetime
from typing import Dict, List, Optional

from .models import ApprovalRequest, ApprovalStatus, ExecutionStatus


class ApprovalStore:
    def __init__(self, persist_path: str = "data/approvals.json"):
        self.persist_path = persist_path
        self.approvals: Dict[str, ApprovalRequest] = {}
        self._lock = threading.RLock()
        self._load()

    def _load(self):
        if os.path.exists(self.persist_path):
            with open(self.persist_path, "r") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("Approval store must contain a JSON object")
            self.approvals = {
                key: ApprovalRequest.model_validate(value)
                for key, value in data.items()
            }

    def _save(self):
        with self._lock:
            directory = os.path.dirname(os.path.abspath(self.persist_path))
            os.makedirs(directory, exist_ok=True)
            fd, temporary_path = tempfile.mkstemp(
                prefix=".approvals-",
                suffix=".tmp",
                dir=directory,
            )
            try:
                with os.fdopen(fd, "w") as f:
                    data = {
                        key: approval.model_dump(mode="json")
                        for key, approval in self.approvals.items()
                    }
                    json.dump(data, f, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(temporary_path, self.persist_path)
                directory_fd = os.open(directory, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            finally:
                if os.path.exists(temporary_path):
                    os.unlink(temporary_path)

    def add(self, approval: ApprovalRequest):
        with self._lock:
            self.approvals[approval.id] = approval.model_copy(deep=True)
            self._save()

    def get(self, approval_id: str) -> Optional[ApprovalRequest]:
        with self._lock:
            approval = self.approvals.get(approval_id)
            return approval.model_copy(deep=True) if approval else None

    def list_all(self) -> List[ApprovalRequest]:
        with self._lock:
            return [approval.model_copy(deep=True) for approval in self.approvals.values()]

    def update(self, approval: ApprovalRequest):
        with self._lock:
            self.approvals[approval.id] = approval.model_copy(deep=True)
            self._save()

    def decide(
        self,
        approval_id: str,
        status: ApprovalStatus,
        decided_by: str,
        decided_at: datetime,
    ) -> Optional[ApprovalRequest]:
        with self._lock:
            approval = self.approvals.get(approval_id)
            if approval is None or approval.status.value != "pending":
                return None
            approval.status = status
            approval.decided_by = decided_by
            approval.decided_at = decided_at
            self._save()
            return approval.model_copy(deep=True)

    def claim_execution(self, approval_id: str) -> Optional[ApprovalRequest]:
        with self._lock:
            approval = self.approvals.get(approval_id)
            if (
                approval is None
                or approval.status.value != "approved"
                or approval.execution_status.value != "pending"
            ):
                return None
            approval.execution_status = ExecutionStatus.RUNNING
            self._save()
            return approval.model_copy(deep=True)

    def record_execution(
        self,
        approval_id: str,
        status: ExecutionStatus,
        result: Optional[dict],
        error: Optional[str],
        executed_at: datetime,
    ) -> Optional[ApprovalRequest]:
        with self._lock:
            approval = self.approvals.get(approval_id)
            if (
                approval is None
                or approval.status.value != "approved"
                or approval.execution_status.value not in {"pending", "running"}
            ):
                return None
            approval.execution_status = status
            approval.execution_result = result
            approval.execution_error = error
            approval.executed_at = executed_at
            self._save()
            return approval.model_copy(deep=True)


_store = ApprovalStore()


def get_store() -> ApprovalStore:
    return _store
