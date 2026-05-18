import mysql.connector

conn = mysql.connector.connect(host='localhost', user='root', password='klu123', database='dbguardianai')
cursor = conn.cursor()

# Delete existing alerts
cursor.execute('DELETE FROM alerts')
print('Deleted existing alerts')

# Insert new alerts with all fields
sql = """INSERT INTO alerts (anomaly_score, risk_level, cpu_usage, memory_usage, disk_io, query_latency, active_connections, transaction_rate, deadlocks, message) VALUES 
(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
values = [
    (0.75, 'HIGH', 95.2, 88.5, 250.5, 450.2, 350, 800.5, 5, 'High CPU and memory usage detected'),
    (0.55, 'MODERATE', 78.3, 82.1, 180.3, 320.1, 280, 650.3, 2, 'Elevated memory usage'),
    (0.82, 'HIGH', 92.1, 75.8, 320.7, 520.4, 420, 920.8, 8, 'CPU spike detected')
]
cursor.executemany(sql, values)
conn.commit()
print('Inserted new alerts')

# Verify
cursor.execute('SELECT * FROM alerts')
print('All alerts:')
for row in cursor.fetchall():
    print(row)

conn.close()
