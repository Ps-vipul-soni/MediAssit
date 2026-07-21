import sqlite3

if __name__ == "__main__":
    conn = sqlite3.connect('data/jobs.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE jobs SET status='FAILED' WHERE status='PROCESSING'")
    conn.commit()
    conn.close()
    print("Stuck jobs reset.")

