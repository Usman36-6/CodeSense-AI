import os, sqlite3
import pandas as pd

db = sqlite3.connect("data/users.db")
names = [row[0] for row in db.execute("SELECT name FROM users")]
db.close()
print("Total registered users:", len(names))
print(names)

if os.path.exists("data/attempts.csv"):
    log = pd.read_csv("data/attempts.csv", dtype={"student": str})
    log = log[log["student"].isin(names)]
    print("Users who did an activity:", log["student"].nunique())
    print(log["student"].value_counts())