import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from Back_end.app import app
with app.app_context():
    from Back_end.postgreSQL.database import db
    # Alter the contact column to VARCHAR(100)
    sql = 'ALTER TABLE "STUDENTS_info" ALTER COLUMN contact TYPE VARCHAR(100)'
    db.session.execute(sql)
    db.session.commit()
    print('✓ Contact column updated to VARCHAR(100)')