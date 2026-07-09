"""SQLAdmin configuration with automatic model discovery."""

import os
import types
from typing import Any, ClassVar

from fastapi import FastAPI
from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
import sqladmin.widgets
from sqlalchemy import String, create_engine, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Session as DBSession
from starlette.requests import Request

from app.core.config import settings
from app.core.security import verify_password
from app.db.base import Base
from app.db.models.conversation import ToolCall
from app.db.models.user import User, UserRole

# Monkeypatch BooleanInputWidget to fix wtforms 3.1 compatibility crash on boolean fields
sqladmin.widgets.BooleanInputWidget.validation_attrs = ["required", "disabled"]

SENSITIVE_COLUMN_PATTERNS: list[str] = [
    "password",
    "hashed_password",
    "secret",
    "token",
    "api_key",
    "refresh_token",
]

SEARCHABLE_COLUMN_TYPES: tuple[type, ...] = (String,)

AUTO_GENERATED_COLUMNS: list[str] = [
    "created_at",
    "updated_at",
]

MODEL_ICONS: dict[str, str] = {
    "User": "fa-solid fa-user",
    "Session": "fa-solid fa-key",
    "Conversation": "fa-solid fa-comments",
    "Message": "fa-solid fa-message",
    "ToolCall": "fa-solid fa-wrench",
    "Webhook": "fa-solid fa-link",
    "WebhookDelivery": "fa-solid fa-paper-plane",
}


def discover_models(base: type[DeclarativeBase]) -> list[type]:
    """Discover all SQLAlchemy models registered with the given Base.

    Args:
        base: The SQLAlchemy DeclarativeBase class.

    Returns:
        List of model classes that inherit from the Base.
    """
    return [mapper.class_ for mapper in base.registry.mappers]


def get_model_columns(model: type) -> list[str]:
    """Get all column names from a SQLAlchemy model.

    Args:
        model: The SQLAlchemy model class.

    Returns:
        List of column names.
    """
    mapper: Any = inspect(model)
    return [column.key for column in mapper.columns]


def get_searchable_columns(model: type) -> list[str]:
    """Get columns suitable for searching (String type columns).

    Args:
        model: The SQLAlchemy model class.

    Returns:
        List of searchable column names.
    """
    mapper: Any = inspect(model)
    searchable = []
    for column in mapper.columns:
        is_searchable_type = isinstance(column.type, SEARCHABLE_COLUMN_TYPES)
        is_sensitive = any(pattern in column.key.lower() for pattern in SENSITIVE_COLUMN_PATTERNS)
        if is_searchable_type and not is_sensitive:
            searchable.append(column.key)
    return searchable


def get_sortable_columns(model: type) -> list[str]:
    """Get columns suitable for sorting.

    Args:
        model: The SQLAlchemy model class.

    Returns:
        List of sortable column names.
    """
    mapper: Any = inspect(model)
    return [column.key for column in mapper.columns]


def get_form_excluded_columns(model: type) -> list[str]:
    """Get columns that should be excluded from create/edit forms.

    Excludes sensitive columns and auto-generated columns.

    Args:
        model: The SQLAlchemy model class.

    Returns:
        List of column names to exclude from forms.
    """
    excluded = []
    for column_name in get_model_columns(model):
        if (
            any(pattern in column_name.lower() for pattern in SENSITIVE_COLUMN_PATTERNS)
            or column_name in AUTO_GENERATED_COLUMNS
        ):
            excluded.append(column_name)
    return excluded


def pluralize(name: str) -> str:
    """Simple pluralization for model names.

    Args:
        name: Singular name.

    Returns:
        Pluralized name.
    """
    if name.endswith("y"):
        return name[:-1] + "ies"
    elif name.endswith("s") or name.endswith("x") or name.endswith("ch") or name.endswith("sh"):
        return name + "es"
    return name + "s"


MODEL_NAMES_ZH: dict[str, tuple[str, str]] = {
    "User": ("用户", "用户"),
    "Conversation": ("对话", "对话"),
    "Message": ("消息", "消息"),
    "ToolCall": ("工具调用", "工具调用"),
    "ChatFile": ("聊天文件", "聊天文件"),
    "MessageRating": ("消息评分", "消息评分"),
    "RAGDocument": ("RAG 文档", "RAG 文档"),
    "SyncLog": ("同步日志", "同步日志"),
    "SyncSource": ("同步源", "同步源"),
    "ConversationShare": ("对话分享", "对话分享"),
    "Organization": ("组织", "组织"),
    "OrganizationMember": ("组织成员", "组织成员"),
    "Invitation": ("邀请", "邀请"),
    "AppAdminAuditLog": ("管理审计日志", "管理审计日志"),
    "KnowledgeBase": ("知识库", "知识库"),
    "UserSlashCommand": ("用户斜杠命令", "用户斜杠命令"),
    "UserProvider": ("用户 AI 提供商", "用户 AI 提供商"),
    "Plan": ("订阅计划", "订阅计划"),
    "Price": ("价格", "价格"),
    "Subscription": ("订阅", "订阅"),
    "StripeEvent": ("Stripe 事件", "Stripe 事件"),
    "CreditTransaction": ("额度交易", "额度交易"),
    "UsageEvent": ("使用事件", "使用事件"),
    "Item": ("商品", "商品"),
}

COLUMN_NAMES_ZH: dict[str, str] = {
    "id": "ID",
    "email": "邮箱",
    "hashed_password": "密码哈希",
    "full_name": "姓名",
    "is_active": "激活状态",
    "role": "角色",
    "is_app_admin": "系统管理员",
    "avatar_url": "头像地址",
    "onboarding_completed": "引导完成",
    "created_at": "创建时间",
    "updated_at": "更新时间",
    "name": "名称",
    "description": "描述",
    "title": "标题",
    "icon": "图标",
    "status": "状态",
    "token": "Token",
    "type": "类型",
    "url": "URL 地址",
    "value": "值",
    "user_id": "用户 ID",
    "conversation_id": "对话 ID",
    "message_id": "消息 ID",
    "organization_id": "组织 ID",
    "plan_id": "计划 ID",
    "price_id": "价格 ID",
    "subscription_id": "订阅 ID",
    "stripe_customer_id": "Stripe 客户 ID",
    "stripe_subscription_id": "Stripe 订阅 ID",
    "stripe_price_id": "Stripe 价格 ID",
    "credits": "额度",
    "amount": "金额",
    "currency": "货币",
    "is_superuser": "超级用户",
    "is_verified": "已验证",
    "invited_by": "邀请人",
    "accepted_at": "接受时间",
    "expires_at": "过期时间",
    "last_login": "最后登录",
    "ip_address": "IP 地址",
    "user_agent": "用户代理",
    "action": "动作",
    "details": "详情",
    "metadata": "元数据",
    "content": "内容",
    "role_name": "角色名称",
    "provider": "AI 提供商",
    "api_key": "API 密钥",
    "model": "模型",
    "temperature": "温度",
    "max_tokens": "最大 Token 数",
    "top_p": "Top P",
    "top_k": "Top K",
    "presence_penalty": "存在惩罚",
    "frequency_penalty": "频率惩罚",
    "stop_sequences": "停止词序列",
    "system_prompt": "系统提示词",
    "prompt": "提示词",
    "response": "回复",
    "tokens_used": "消耗 Token 数",
    "cost": "花费",
    "latency": "延迟",
    "error_message": "错误信息",
    "is_error": "是否错误",

    # SyncLog fields
    "source": "同步源类型",
    "collection_name": "集合名称",
    "sync_source_id": "同步源 ID",
    "mode": "同步模式",
    "total_files": "总文件数",
    "ingested": "入库数",
    "updated": "更新数",
    "skipped": "跳过数",
    "failed": "失败数",
    "started_at": "开始时间",
    "completed_at": "完成时间",
    
    # CreditTransaction fields
    "actor_user_id": "操作人用户 ID",
    "delta": "额度变化 (Delta)",
    "balance_after": "交易后余额",
    "stripe_reference": "Stripe 交易参考",
    "usage_event_id": "使用事件 ID",
    
    # AppAdminAuditLog fields
    "target_type": "目标类型",
    "target_id": "目标 ID",
    
    # OrganizationMember fields
    "invited_by_user_id": "邀请人用户 ID",
    "joined_at": "加入时间",
    
    # Subscription fields
    "stripe_item_id": "Stripe 项目 ID",
    "seats_quantity": "席位数量",
    "current_period_start": "当前周期开始时间",
    "current_period_end": "当前周期结束时间",
    "cancel_at_period_end": "周期结束时取消",
    "canceled_at": "取消时间",
    "trial_start": "试用开始时间",
    "trial_end": "试用结束时间",
    
    # Organization fields
    "is_personal": "是否个人组织",
    "created_by_user_id": "创建者用户 ID",
    "subscription_tier": "订阅层级",
    "seats_limit": "席位限制",
    "credits_balance": "额度余额",
    "trial_ends_at": "试用结束时间",
    
    # User fields
    "onboarding_completed_at": "完成新手引导时间",
    "oauth_provider": "OAuth 提供商",
    "oauth_id": "OAuth ID",
    
    # UserProvider / UserSlashCommand / KnowledgeBase fields
    "base_url": "API 基础 URL",
    "is_enabled": "是否启用",
    "is_preset": "是否预设",
    "is_default": "是否默认",
    "owner_user_id": "拥有者用户 ID",
}

def create_model_admin(
    model: type,
    *,
    name: str | None = None,
    name_plural: str | None = None,
    icon: str | None = None,
    column_list: list[Any] | None = None,
    column_searchable_list: list[Any] | None = None,
    column_sortable_list: list[Any] | None = None,
    form_excluded_columns: list[Any] | None = None,
    can_create: bool = True,
    can_edit: bool = True,
    can_delete: bool = True,
    can_view_details: bool = True,
) -> type[ModelView]:
    """Dynamically create a ModelView class for a SQLAlchemy model.

    Args:
        model: The SQLAlchemy model class.
        name: Display name (defaults to model class name).
        name_plural: Plural display name (defaults to auto-pluralized name).
        icon: Font Awesome icon class.
        column_list: Columns to display in list view.
        column_searchable_list: Columns to enable search on.
        column_sortable_list: Columns to enable sorting on.
        form_excluded_columns: Columns to exclude from forms.
        can_create: Allow creating new records.
        can_edit: Allow editing records.
        can_delete: Allow deleting records.
        can_view_details: Allow viewing record details.

    Returns:
        A dynamically created ModelView subclass.
    """
    model_name = model.__name__

    zh_names = MODEL_NAMES_ZH.get(model_name)
    if zh_names:
        _name = name or zh_names[0]
        _name_plural = name_plural or zh_names[1]
    else:
        _name = name or model_name
        _name_plural = name_plural or pluralize(_name)

    _icon = icon or MODEL_ICONS.get(model_name, "fa-solid fa-database")

    _column_list = column_list
    if _column_list is None:
        columns = get_model_columns(model)
        _column_list = [getattr(model, col) for col in columns if hasattr(model, col)]

    _column_searchable_list = column_searchable_list
    if _column_searchable_list is None:
        searchable = get_searchable_columns(model)
        _column_searchable_list = [getattr(model, col) for col in searchable if hasattr(model, col)]

    _column_sortable_list = column_sortable_list
    if _column_sortable_list is None:
        sortable = get_sortable_columns(model)
        _column_sortable_list = [getattr(model, col) for col in sortable if hasattr(model, col)]

    _form_excluded_columns = form_excluded_columns
    if _form_excluded_columns is None:
        excluded = get_form_excluded_columns(model)
        _form_excluded_columns = [getattr(model, col) for col in excluded if hasattr(model, col)]

    # Generate Chinese column labels
    _column_labels = {}
    columns = get_model_columns(model)
    for col in columns:
        if col in COLUMN_NAMES_ZH:
            _column_labels[col] = COLUMN_NAMES_ZH[col]

    def exec_body(ns: dict[str, Any]) -> None:
        ns["name"] = _name
        ns["name_plural"] = _name_plural
        ns["icon"] = _icon
        ns["column_list"] = _column_list
        ns["column_searchable_list"] = _column_searchable_list
        ns["column_sortable_list"] = _column_sortable_list
        ns["form_excluded_columns"] = _form_excluded_columns
        ns["can_create"] = can_create
        ns["can_edit"] = can_edit
        ns["can_delete"] = can_delete
        ns["can_view_details"] = can_view_details
        ns["column_labels"] = _column_labels
        # Add ClassVar type hints for sqladmin compatibility
        ns["__annotations__"] = {
            "column_list": ClassVar,
            "column_searchable_list": ClassVar,
            "column_sortable_list": ClassVar,
            "form_excluded_columns": ClassVar,
            "can_create": ClassVar,
            "can_edit": ClassVar,
            "can_delete": ClassVar,
            "can_view_details": ClassVar,
            "column_labels": ClassVar,
        }

    # Create the class using types.new_class to properly pass model kwarg to metaclass
    class_name = f"{model_name}Admin"
    admin_class = types.new_class(
        class_name,
        (ModelView,),
        {"model": model},  # Pass model to metaclass
        exec_body,
    )

    return admin_class


def register_models_auto(
    admin: Admin,
    base: type[DeclarativeBase],
    *,
    exclude_models: list[type] | None = None,
    custom_configs: dict[type, dict[str, Any]] | None = None,
) -> list[type[ModelView]]:
    """Auto-discover and register all models with the admin panel.

    Args:
        admin: The SQLAdmin instance.
        base: The SQLAlchemy DeclarativeBase class.
        exclude_models: Models to exclude from auto-registration.
        custom_configs: Custom configuration overrides per model.

    Returns:
        List of registered ModelView classes.
    """
    exclude_models = exclude_models or []
    custom_configs = custom_configs or {}

    registered_views: list[type[ModelView]] = []
    models = discover_models(base)

    for model in models:
        if model in exclude_models:
            continue

        config = custom_configs.get(model, {})
        admin_class = create_model_admin(model, **config)
        admin.add_view(admin_class)
        registered_views.append(admin_class)

    return registered_views


_sync_engine: Engine | None = None


def get_sync_engine() -> Engine:
    """Get or create the synchronous engine for SQLAdmin."""
    global _sync_engine
    if _sync_engine is None:
        _sync_engine = create_engine(settings.DATABASE_URL_SYNC, echo=settings.DEBUG)
    return _sync_engine


class AdminAuth(AuthenticationBackend):
    """Admin panel authentication backend.

    Requires superuser credentials to access the admin panel.
    """

    async def login(self, request: Request) -> bool:
        """Validate admin login credentials."""
        form = await request.form()
        email = form.get("username")
        password = form.get("password")

        if not email or not password:
            return False

        assert isinstance(email, str)
        assert isinstance(password, str)

        with DBSession(get_sync_engine()) as session:
            user = session.query(User).filter(User.email == email).first()

            if (
                user
                and user.hashed_password
                and verify_password(password, user.hashed_password)
                and user.has_role(UserRole.ADMIN)
            ):
                request.session["admin_user_id"] = str(user.id)
                request.session["admin_email"] = user.email
                return True

        return False

    async def logout(self, request: Request) -> bool:
        """Clear admin session."""
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        """Check if user is authenticated."""
        admin_user_id = request.session.get("admin_user_id")
        if not admin_user_id:
            return False

        with DBSession(get_sync_engine()) as session:
            user = session.query(User).filter(User.id == admin_user_id).first()
            if user and user.has_role(UserRole.ADMIN) and user.is_active:
                return True

        request.session.clear()
        return False


import uuid
from datetime import datetime, timezone
from app.db.models.credit_transaction import CreditTransaction, CreditTransactionType
from app.db.models.organization import Organization, OrganizationMember
from app.db.models.sync_log import SyncLog
from app.db.models.audit_log import AppAdminAuditLog

class CreditTransactionAdmin(ModelView, model=CreditTransaction):
    name = "额度交易"
    name_plural = "额度交易"
    icon = "fa-solid fa-credit-card"
    
    form_excluded_columns = ["balance_after", "created_at", "updated_at"]
    
    column_list = [
        CreditTransaction.id,
        CreditTransaction.organization_id,
        CreditTransaction.actor_user_id,
        CreditTransaction.delta,
        CreditTransaction.balance_after,
        CreditTransaction.type,
        CreditTransaction.description,
        CreditTransaction.created_at,
    ]
    
    column_labels = COLUMN_NAMES_ZH
    
    async def on_model_change(
        self, data: dict, model: Any, is_created: bool, request: Request
    ) -> None:
        if is_created:
            admin_id_str = request.session.get("admin_user_id")
            if admin_id_str and not model.actor_user_id:
                model.actor_user_id = uuid.UUID(admin_id_str)
                
            if not model.type:
                model.type = CreditTransactionType.ADMIN_ADJUSTMENT.value
                
            if not model.description:
                model.description = f"管理员手动调整额度 ({'+' if model.delta >= 0 else ''}{model.delta})"
                
            with DBSession(get_sync_engine()) as session:
                org = session.query(Organization).filter(Organization.id == model.organization_id).first()
                if org:
                    new_balance = org.credits_balance + model.delta
                    model.balance_after = new_balance
                    org.credits_balance = new_balance
                    session.add(org)
                    session.commit()
                else:
                    model.balance_after = model.delta


class SyncLogAdmin(ModelView, model=SyncLog):
    name = "同步日志"
    name_plural = "同步日志"
    icon = "fa-solid fa-sync"
    
    form_excluded_columns = [
        "total_files",
        "ingested",
        "updated",
        "skipped",
        "failed",
        "error_message",
        "started_at",
        "completed_at",
        "created_at",
        "updated_at",
    ]
    
    column_labels = COLUMN_NAMES_ZH
    
    async def on_model_change(
        self, data: dict, model: Any, is_created: bool, request: Request
    ) -> None:
        if is_created:
            if not model.started_at:
                model.started_at = datetime.now(timezone.utc)
            if model.status == "completed" and not model.completed_at:
                model.completed_at = datetime.now(timezone.utc)


class OrganizationMemberAdmin(ModelView, model=OrganizationMember):
    name = "组织成员"
    name_plural = "组织成员"
    icon = "fa-solid fa-users"
    
    form_excluded_columns = ["joined_at"]
    
    column_labels = COLUMN_NAMES_ZH
    
    async def on_model_change(
        self, data: dict, model: Any, is_created: bool, request: Request
    ) -> None:
        if is_created:
            admin_id_str = request.session.get("admin_user_id")
            if admin_id_str and not model.invited_by_user_id:
                model.invited_by_user_id = uuid.UUID(admin_id_str)


class AppAdminAuditLogAdmin(ModelView, model=AppAdminAuditLog):
    name = "管理审计日志"
    name_plural = "管理审计日志"
    icon = "fa-solid fa-file-signature"
    
    form_excluded_columns = ["ip_address", "created_at", "updated_at"]
    
    column_labels = COLUMN_NAMES_ZH
    
    async def on_model_change(
        self, data: dict, model: Any, is_created: bool, request: Request
    ) -> None:
        if is_created:
            admin_id_str = request.session.get("admin_user_id")
            if admin_id_str and not model.actor_user_id:
                model.actor_user_id = uuid.UUID(admin_id_str)
            if not model.action:
                model.action = "manual_admin_action"
            if not model.ip_address:
                model.ip_address = request.client.host if request.client else None


CUSTOM_MODEL_CONFIGS: dict[type, dict[str, Any]] = {
    User: {
        "icon": "fa-solid fa-user",
        "form_excluded_columns": [User.hashed_password, User.created_at, User.updated_at],
    },
    ToolCall: {
        "icon": "fa-solid fa-wrench",
        "can_create": False,  # Tool calls are created by the agent
    },
}


def setup_admin(app: FastAPI) -> Admin:
    """Setup SQLAdmin for the FastAPI app with automatic model discovery.

    Automatically discovers all SQLAlchemy models from the Base registry
    and creates admin views for them with sensible defaults.

    Custom configurations can be provided in CUSTOM_MODEL_CONFIGS to override
    default behavior for specific models.
    """
    sync_engine = get_sync_engine()
    authentication_backend = AdminAuth(secret_key=settings.SECRET_KEY)
    templates_dir = os.path.join(os.path.dirname(__file__), "templates")
    admin = Admin(
        app,
        sync_engine,
        title="多智能体管理后台",
        templates_dir=templates_dir,
        authentication_backend=authentication_backend,
    )

    excluded = [CreditTransaction, SyncLog, OrganizationMember, AppAdminAuditLog]

    register_models_auto(
        admin,
        Base,
        exclude_models=excluded,
        custom_configs=CUSTOM_MODEL_CONFIGS,
    )

    admin.add_view(CreditTransactionAdmin)
    admin.add_view(SyncLogAdmin)
    admin.add_view(OrganizationMemberAdmin)
    admin.add_view(AppAdminAuditLogAdmin)

    return admin
