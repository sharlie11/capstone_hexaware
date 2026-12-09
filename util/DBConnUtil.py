import pyodbc

from exception.DatabaseConnectionException import DatabaseConnectionException
from util.PropertyUtil import PropertyUtil


class DBConnUtil:
    """Provides pyodbc SQL Server database connections."""

    @staticmethod
    def get_connection(autocommit: bool = False):
        try:
            connection_string = PropertyUtil.get_property_string()
            return pyodbc.connect(connection_string, autocommit=autocommit)
        except Exception as exc:
            raise DatabaseConnectionException(
                f"Failed to connect to MediCartDB: {exc}"
            ) from exc
