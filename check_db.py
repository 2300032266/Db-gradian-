import mysql.connector

conn = mysql.connector.connect(host='localhost', user='root', password='klu123', database='dbguardianai')
cur = conn.cursor()

cur.execute('SELECT COUNT(*) FROM metrics')
print('Metrics count:', cur.fetchone()[0])

cur.execute('SELECT COUNT(*) FROM alerts')
print('Alerts count:', cur.fetchone()[0])

# Get table structure
print('\nMetrics table columns:')
cur.execute('DESCRIBE metrics')
for row in cur.fetchall():
    print(row)

print('\nAlerts table columns:')
cur.execute('DESCRIBE alerts')
for row in cur.fetchall():
    print(row)

print('\nLatest 3 metrics:')
cur.execute('SELECT * FROM metrics ORDER BY id DESC LIMIT 3')
for row in cur.fetchall():
    print(row)

print('\nLatest 3 alerts:')
cur.execute('SELECT * FROM alerts ORDER BY id DESC LIMIT 3')
for row in cur.fetchall():
    print(row)

conn.close()
