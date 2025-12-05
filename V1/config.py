import os
import logging

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "10.118.53.27"),
    "port": os.getenv("DB_PORT", "5432"),
    "database": os.getenv("DB_NAME", "test4_Jerry"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres")
}