from datetime import datetime, date, time, timedelta
from models import Attendance, User, SessionLocal
from config import WORK_START_TIME, WORK_END_TIME, LUNCH_START, LUNCH_END

class AttendanceService:
    def __init__(self):
        self.session = SessionLocal()
    
    def parse_time(self, time_str):
        return datetime.strptime(time_str, '%H:%M').time()
    
    def check_in(self, user_id):
        today = date.today()
        now = datetime.now().time()
        
        try:
            attendance = self.session.query(Attendance).filter(
                Attendance.user_id == user_id,
                Attendance.date == today
            ).first()
            
            if attendance and attendance.check_in:
                return None, "今天已经打卡签到了"
            
            work_start = self.parse_time(WORK_START_TIME)
            is_late = now > work_start
            
            if attendance:
                attendance.check_in = now
                attendance.is_late = is_late
                attendance.status = 'in_progress'
            else:
                attendance = Attendance(
                    user_id=user_id,
                    date=today,
                    check_in=now,
                    is_late=is_late,
                    status='in_progress'
                )
                self.session.add(attendance)
            
            self.session.commit()
            self.session.refresh(attendance)
            
            status_msg = "迟到" if is_late else "正常"
            return attendance, f"签到成功！时间: {now.strftime('%H:%M:%S')}, 状态: {status_msg}"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def check_out(self, user_id):
        today = date.today()
        now = datetime.now().time()
        
        try:
            attendance = self.session.query(Attendance).filter(
                Attendance.user_id == user_id,
                Attendance.date == today
            ).first()
            
            if not attendance or not attendance.check_in:
                return None, "今天还没有签到，无法签退"
            
            if attendance.check_out:
                return None, "今天已经签退了"
            
            work_end = self.parse_time(WORK_END_TIME)
            is_early_leave = now < work_end
            
            attendance.check_out = now
            attendance.is_early_leave = is_early_leave
            attendance.status = 'completed'
            
            work_hours = self.calculate_work_hours(
                attendance.check_in,
                attendance.check_out
            )
            attendance.work_hours = work_hours
            
            self.session.commit()
            self.session.refresh(attendance)
            
            status_msg = "早退" if is_early_leave else "正常"
            return attendance, f"签退成功！时间: {now.strftime('%H:%M:%S')}, 工时: {work_hours:.2f}小时, 状态: {status_msg}"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def calculate_work_hours(self, check_in, check_out):
        if not check_in or not check_out:
            return 0
        
        lunch_start = self.parse_time(LUNCH_START)
        lunch_end = self.parse_time(LUNCH_END)
        
        check_in_dt = datetime.combine(date.today(), check_in)
        check_out_dt = datetime.combine(date.today(), check_out)
        
        total_seconds = (check_out_dt - check_in_dt).total_seconds()
        
        lunch_start_dt = datetime.combine(date.today(), lunch_start)
        lunch_end_dt = datetime.combine(date.today(), lunch_end)
        
        overlap_start = max(check_in_dt, lunch_start_dt)
        overlap_end = min(check_out_dt, lunch_end_dt)
        
        if overlap_end > overlap_start:
            lunch_seconds = (overlap_end - overlap_start).total_seconds()
            total_seconds -= lunch_seconds
        
        return total_seconds / 3600
    
    def get_today_attendance(self, user_id):
        today = date.today()
        try:
            return self.session.query(Attendance).filter(
                Attendance.user_id == user_id,
                Attendance.date == today
            ).first()
        finally:
            self.session.close()
    
    def get_attendance_by_date_range(self, user_id, start_date, end_date):
        try:
            return self.session.query(Attendance).filter(
                Attendance.user_id == user_id,
                Attendance.date >= start_date,
                Attendance.date <= end_date
            ).order_by(Attendance.date).all()
        finally:
            self.session.close()
    
    def get_monthly_attendance(self, user_id, year, month):
        try:
            from calendar import monthrange
            _, last_day = monthrange(year, month)
            start_date = date(year, month, 1)
            end_date = date(year, month, last_day)
            
            return self.get_attendance_by_date_range(user_id, start_date, end_date)
        finally:
            self.session.close()
    
    def get_all_attendance_by_date(self, target_date):
        try:
            return self.session.query(Attendance).filter(
                Attendance.date == target_date
            ).all()
        finally:
            self.session.close()
    
    def close(self):
        self.session.close()
