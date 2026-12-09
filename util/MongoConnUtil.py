from exception.DatabaseConnectionException import DatabaseConnectionException
from util.PropertyUtil import PropertyUtil

try:
    from pymongo import MongoClient
except ImportError:
    MongoClient = None


class MongoConnUtil:
    """Provides MongoDB client and database connections alongside SQL Server."""

    @staticmethod
    def get_client():
        if MongoClient is None:
            raise DatabaseConnectionException(
                "pymongo package is not installed. Run: pip install pymongo"
            )
        props = PropertyUtil.get_mongo_properties()
        if not props["enabled"]:
            raise DatabaseConnectionException("MongoDB connection is disabled in config.ini.")
        try:
            client = MongoClient(
                props["uri"],
                serverSelectionTimeoutMS=props["timeout_ms"],
            )
            client.admin.command("ping")
            return client
        except Exception as exc:
            raise DatabaseConnectionException(
                f"Failed to connect to MongoDB ({props['uri']}): {exc}"
            ) from exc

    @staticmethod
    def get_database():
        client = MongoConnUtil.get_client()
        props = PropertyUtil.get_mongo_properties()
        return client[props["database"]]
