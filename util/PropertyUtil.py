import configparser
import os


class PropertyUtil:
    """Reads SQL Server and MongoDB connection properties from config.ini or environment."""

    @staticmethod
    def _load_config() -> configparser.ConfigParser:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        config_path = os.path.join(base_dir, "config.ini")
        parser = configparser.ConfigParser()
        if os.path.exists(config_path):
            parser.read(config_path)
        return parser

    @staticmethod
    def get_property_string() -> str:
        env_conn = os.environ.get("MEDICART_DB_CONN")
        if env_conn:
            return env_conn

        parser = PropertyUtil._load_config()
        driver = parser.get("database", "driver", fallback="ODBC Driver 18 for SQL Server")
        server = parser.get("database", "server", fallback=r".\SQLEXPRESS")
        database = parser.get("database", "database", fallback="MediCartDB")
        trusted = parser.get("database", "trusted_connection", fallback="yes")
        encrypt = parser.get("database", "encrypt", fallback="yes")
        trust_cert = parser.get("database", "trust_server_certificate", fallback="yes")

        return (
            f"DRIVER={{{driver}}};"
            f"SERVER={server};"
            f"DATABASE={database};"
            f"Trusted_Connection={trusted};"
            f"Encrypt={encrypt};"
            f"TrustServerCertificate={trust_cert};"
        )

    @staticmethod
    def get_mongo_properties() -> dict:
        parser = PropertyUtil._load_config()
        return {
            "enabled": parser.getboolean("mongodb", "enabled", fallback=True),
            "uri": os.environ.get(
                "MEDICART_MONGO_URI",
                parser.get("mongodb", "uri", fallback="mongodb://localhost:27017/"),
            ),
            "database": os.environ.get(
                "MEDICART_MONGO_DB",
                parser.get("mongodb", "database", fallback="MediCartDB"),
            ),
            "timeout_ms": parser.getint("mongodb", "server_selection_timeout_ms", fallback=2000),
        }
