from enum import Enum


class UserRole(str, Enum):
    USER = "user"
    MANAGER = "manager"
    ADMIN = "admin"


class AuthProvider(str, Enum):
    LOCAL = "local"
    VKID = "vkid"
