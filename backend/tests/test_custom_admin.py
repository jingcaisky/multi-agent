import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import uuid
from datetime import datetime

from sqladmin import ModelView
from starlette.requests import Request

from app.admin import (
    CreditTransactionAdmin,
    SyncLogAdmin,
    OrganizationMemberAdmin,
    AppAdminAuditLogAdmin,
)
from app.db.models.credit_transaction import CreditTransaction, CreditTransactionType
from app.db.models.organization import Organization, OrganizationMember
from app.db.models.sync_log import SyncLog
from app.db.models.audit_log import AppAdminAuditLog

@pytest.mark.anyio
async def test_credit_transaction_admin_custom_behavior():
    # 1. Check form exclusions
    assert "balance_after" in CreditTransactionAdmin.form_excluded_columns
    assert "created_at" in CreditTransactionAdmin.form_excluded_columns
    assert "updated_at" in CreditTransactionAdmin.form_excluded_columns
    
    # 2. Check on_model_change behavior
    view = MagicMock()
    model = CreditTransaction(
        organization_id=uuid.uuid4(),
        delta=1000,
    )
    
    request = MagicMock(spec=Request)
    request.session = {"admin_user_id": str(uuid.uuid4())}
    
    # Mock database session
    mock_org = Organization(id=model.organization_id, credits_balance=500)
    mock_session = MagicMock()
    mock_session.query().filter().first.return_value = mock_org
    
    with patch("app.admin.DBSession") as mock_db_session:
        mock_db_session.return_value.__enter__.return_value = mock_session
        
        await CreditTransactionAdmin.on_model_change(
            view, data={}, model=model, is_created=True, request=request
        )
        
        # Should auto-fill actor_user_id
        assert model.actor_user_id == uuid.UUID(request.session["admin_user_id"])
        # Should auto-fill type
        assert model.type == CreditTransactionType.ADMIN_ADJUSTMENT.value
        # Should auto-fill description
        assert "管理员手动调整额度" in model.description
        # Should auto-calculate balance_after: 500 (orig) + 1000 (delta) = 1500
        assert model.balance_after == 1500
        # Should update organization balance in database
        assert mock_org.credits_balance == 1500
        mock_session.add.assert_called_with(mock_org)
        mock_session.commit.assert_called_once()

@pytest.mark.anyio
async def test_sync_log_admin_custom_behavior():
    assert "total_files" in SyncLogAdmin.form_excluded_columns
    assert "ingested" in SyncLogAdmin.form_excluded_columns
    
    view = MagicMock()
    model = SyncLog(status="completed")
    request = MagicMock(spec=Request)
    
    await SyncLogAdmin.on_model_change(
        view, data={}, model=model, is_created=True, request=request
    )
    
    assert model.started_at is not None
    assert model.completed_at is not None

@pytest.mark.anyio
async def test_org_member_admin_custom_behavior():
    assert "joined_at" in OrganizationMemberAdmin.form_excluded_columns
    
    view = MagicMock()
    model = OrganizationMember()
    request = MagicMock(spec=Request)
    request.session = {"admin_user_id": str(uuid.uuid4())}
    
    await OrganizationMemberAdmin.on_model_change(
        view, data={}, model=model, is_created=True, request=request
    )
    
    assert model.invited_by_user_id == uuid.UUID(request.session["admin_user_id"])

@pytest.mark.anyio
async def test_audit_log_admin_custom_behavior():
    assert "ip_address" in AppAdminAuditLogAdmin.form_excluded_columns
    
    view = MagicMock()
    model = AppAdminAuditLog()
    request = MagicMock(spec=Request)
    request.session = {"admin_user_id": str(uuid.uuid4())}
    request.client = MagicMock()
    request.client.host = "192.168.1.1"
    
    await AppAdminAuditLogAdmin.on_model_change(
        view, data={}, model=model, is_created=True, request=request
    )
    
    assert model.actor_user_id == uuid.UUID(request.session["admin_user_id"])
    assert model.action == "manual_admin_action"
    assert model.ip_address == "192.168.1.1"
