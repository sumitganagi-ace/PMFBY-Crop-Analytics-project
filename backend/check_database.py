
from backend.database import get_connection

connection = get_connection()

print("\n========== FARMERS ==========")

farmers = connection.execute(
    "SELECT * FROM farmers"
).fetchall()

for farmer in farmers:
    print(dict(farmer))

print("\n========== FARMS ==========")

farms = connection.execute(
    "SELECT * FROM farms"
).fetchall()

for farm in farms:
    print(dict(farm))

connection.close()
