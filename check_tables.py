import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings_test')
django.setup()

from django.db import connection

cursor = connection.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [row[0] for row in cursor.fetchall()]
print("Tabelas no banco:")
for table in sorted(tables):
    print(f"  - {table}")
print(f"\nTotal: {len(tables)} tabelas")