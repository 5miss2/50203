import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, 'attendance.db')
SQLALCHEMY_DATABASE_URI = f'sqlite:///{DATABASE_PATH}'

WORK_START_TIME = '09:00'
WORK_END_TIME = '18:00'
LUNCH_START = '12:00'
LUNCH_END = '13:30'

OVERTIME_RATE = 1.5
ALLOWANCE_PER_HOUR = 20
