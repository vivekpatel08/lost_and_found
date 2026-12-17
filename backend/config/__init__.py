"""CampusFind backend package initialization."""
import pymysql

# Configure PyMySQL as MySQLdb drop-in replacement (pure Python, avoids Windows C-DLL blocks).
pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()
