from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models.user import User, Role, Permission
from app.core.security import hash_password
from app.config import settings
import logging

logger = logging.getLogger(__name__)

SYSTEM_ROLES = [
    {
        "name": "admin",
        "description": "Full system access",
        "permissions": [
            ("assets", "read"), ("assets", "write"), ("assets", "delete"),
            ("patches", "read"), ("patches", "write"), ("patches", "delete"),
            ("vulnerabilities", "read"), ("vulnerabilities", "write"),
            ("deployments", "read"), ("deployments", "write"), ("deployments", "delete"), ("deployments", "approve"),
            ("users", "read"), ("users", "write"), ("users", "delete"),
            ("reports", "read"), ("reports", "write"),
            ("audit_logs", "read"),
            ("settings", "read"), ("settings", "write"),
        ],
    },
    {
        "name": "operator",
        "description": "Can manage patches and deployments, cannot manage users",
        "permissions": [
            ("assets", "read"), ("assets", "write"),
            ("patches", "read"), ("patches", "write"),
            ("vulnerabilities", "read"),
            ("deployments", "read"), ("deployments", "write"),
            ("reports", "read"),
        ],
    },
    {
        "name": "auditor",
        "description": "Read-only access to all resources and reports",
        "permissions": [
            ("assets", "read"),
            ("patches", "read"),
            ("vulnerabilities", "read"),
            ("deployments", "read"),
            ("reports", "read"),
            ("audit_logs", "read"),
        ],
    },
]


async def create_first_admin():
    async with AsyncSessionLocal() as db:
        try:
            # Create permissions and roles if they don't exist
            perm_map = {}
            for role_data in SYSTEM_ROLES:
                for resource, action in role_data["permissions"]:
                    perm_name = f"{resource}:{action}"
                    if perm_name not in perm_map:
                        result = await db.execute(select(Permission).where(Permission.name == perm_name))
                        perm = result.scalar_one_or_none()
                        if not perm:
                            perm = Permission(name=perm_name, resource=resource, action=action)
                            db.add(perm)
                            await db.flush()
                        perm_map[perm_name] = perm

            for role_data in SYSTEM_ROLES:
                result = await db.execute(select(Role).where(Role.name == role_data["name"]))
                role = result.scalar_one_or_none()
                if not role:
                    role = Role(name=role_data["name"], description=role_data["description"], is_system=True)
                    db.add(role)
                    await db.flush()
                    for resource, action in role_data["permissions"]:
                        perm = perm_map.get(f"{resource}:{action}")
                        if perm and perm not in role.permissions:
                            role.permissions.append(perm)

            # Create first admin user
            result = await db.execute(select(User).where(User.email == settings.FIRST_ADMIN_EMAIL))
            admin = result.scalar_one_or_none()
            if not admin:
                role_result = await db.execute(select(Role).where(Role.name == "admin"))
                admin_role = role_result.scalar_one_or_none()
                admin = User(
                    email=settings.FIRST_ADMIN_EMAIL,
                    username="admin",
                    full_name="System Administrator",
                    hashed_password=hash_password(settings.FIRST_ADMIN_PASSWORD),
                    is_active=True,
                    is_verified=True,
                    role=admin_role,
                )
                db.add(admin)
                logger.info(f"Created first admin user: {settings.FIRST_ADMIN_EMAIL}")

            await db.commit()
        except Exception as e:
            await db.rollback()
            logger.error(f"Error initializing data: {e}")
