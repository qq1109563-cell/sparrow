"""Transport-neutral identity and authentication primitives for management."""

from .policy import CapabilityDenied, authorize, has_capability
from .principal import (
    ADMINISTRATOR_CAPABILITIES,
    AuthMethod,
    Capability,
    ManagementPrincipal,
    Role,
)
from .sessions import (
    AuthenticationRateLimited,
    IssuedSession,
    SessionAuthenticationError,
    SessionDevice,
    SessionPolicy,
    SessionService,
    VerifiedSession,
)
from .store import ManagementStateStore

__all__ = [
    "ADMINISTRATOR_CAPABILITIES",
    "AuthMethod",
    "AuthenticationRateLimited",
    "Capability",
    "CapabilityDenied",
    "IssuedSession",
    "ManagementPrincipal",
    "ManagementStateStore",
    "Role",
    "SessionAuthenticationError",
    "SessionDevice",
    "SessionPolicy",
    "SessionService",
    "VerifiedSession",
    "authorize",
    "has_capability",
]
