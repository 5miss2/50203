from datetime import datetime, date
from sqlalchemy import create_engine, Column, Integer, String, Date, Time, DateTime, ForeignKey, Float, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from config import SQLALCHEMY_DATABASE_URI

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(100), nullable=False)
    name = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False)
    department = Column(String(100))
    mentor_id = Column(Integer, ForeignKey('users.id'))
    hourly_wage = Column(Float, default=0)
    
    mentor = relationship('User', remote_side=[id], backref='interns')
    attendances = relationship('Attendance', back_populates='user')
    leaves = relationship('Leave', back_populates='user')
    overtimes = relationship('Overtime', back_populates='user')
    
    def __repr__(self):
        return f'<User {self.username} ({self.role})>'

class Attendance(Base):
    __tablename__ = 'attendances'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    date = Column(Date, nullable=False)
    check_in = Column(Time)
    check_out = Column(Time)
    status = Column(String(20), default='pending')
    is_late = Column(Boolean, default=False)
    is_early_leave = Column(Boolean, default=False)
    work_hours = Column(Float, default=0)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    user = relationship('User', back_populates='attendances')
    
    def __repr__(self):
        return f'<Attendance {self.user_id} {self.date}>'

class Leave(Base):
    __tablename__ = 'leaves'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    leave_type = Column(String(50), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    start_time = Column(Time)
    end_time = Column(Time)
    reason = Column(Text, nullable=False)
    status = Column(String(20), default='pending')
    mentor_approved = Column(Boolean, default=False)
    mentor_comment = Column(Text)
    admin_approved = Column(Boolean)
    admin_comment = Column(Text)
    total_hours = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    user = relationship('User', back_populates='leaves')
    
    def __repr__(self):
        return f'<Leave {self.user_id} {self.leave_type}>'

class Overtime(Base):
    __tablename__ = 'overtimes'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(20), default='pending')
    mentor_approved = Column(Boolean, default=False)
    mentor_comment = Column(Text)
    total_hours = Column(Float, default=0)
    allowance = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    user = relationship('User', back_populates='overtimes')
    
    def __repr__(self):
        return f'<Overtime {self.user_id} {self.date}>'

class MonthlyReport(Base):
    __tablename__ = 'monthly_reports'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    total_work_days = Column(Integer, default=0)
    total_work_hours = Column(Float, default=0)
    total_overtime_hours = Column(Float, default=0)
    total_leave_hours = Column(Float, default=0)
    late_days = Column(Integer, default=0)
    early_leave_days = Column(Integer, default=0)
    total_allowance = Column(Float, default=0)
    base_salary = Column(Float, default=0)
    total_salary = Column(Float, default=0)
    status = Column(String(20), default='draft')
    mentor_confirmed = Column(Boolean, default=False)
    admin_confirmed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    user = relationship('User')
    
    def __repr__(self):
        return f'<MonthlyReport {self.user_id} {self.year}-{self.month}>'

engine = create_engine(SQLALCHEMY_DATABASE_URI, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)
    print("数据库初始化完成！")

if __name__ == '__main__':
    init_db()
