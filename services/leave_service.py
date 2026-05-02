from datetime import datetime, date, time, timedelta
from models import Leave, User, SessionLocal
from config import WORK_START_TIME, WORK_END_TIME

class LeaveService:
    def __init__(self):
        self.session = SessionLocal()
    
    def apply_leave(self, user_id, leave_type, start_date, end_date, reason, start_time=None, end_time=None):
        try:
            total_hours = self.calculate_leave_hours(start_date, end_date, start_time, end_time)
            
            leave = Leave(
                user_id=user_id,
                leave_type=leave_type,
                start_date=start_date,
                end_date=end_date,
                start_time=start_time,
                end_time=end_time,
                reason=reason,
                total_hours=total_hours,
                status='pending'
            )
            
            self.session.add(leave)
            self.session.commit()
            self.session.refresh(leave)
            
            return leave, f"请假申请提交成功！请假时长: {total_hours:.2f}小时"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def calculate_leave_hours(self, start_date, end_date, start_time=None, end_time=None):
        work_start = datetime.strptime(WORK_START_TIME, '%H:%M').time()
        work_end = datetime.strptime(WORK_END_TIME, '%H:%M').time()
        work_hours_per_day = 8.0
        
        if start_date == end_date:
            if start_time and end_time:
                start_dt = datetime.combine(start_date, start_time)
                end_dt = datetime.combine(end_date, end_time)
                actual_start = max(start_dt, datetime.combine(start_date, work_start))
                actual_end = min(end_dt, datetime.combine(end_date, work_end))
                
                if actual_end <= actual_start:
                    return 0
                return (actual_end - actual_start).total_seconds() / 3600
            else:
                return work_hours_per_day
        else:
            total_days = (end_date - start_date).days + 1
            
            if start_time:
                start_dt = datetime.combine(start_date, start_time)
                first_day_end = datetime.combine(start_date, work_end)
                first_day_hours = max(0, (first_day_end - start_dt).total_seconds() / 3600)
            else:
                first_day_hours = work_hours_per_day
            
            if end_time:
                end_dt = datetime.combine(end_date, end_time)
                last_day_start = datetime.combine(end_date, work_start)
                last_day_hours = max(0, (end_dt - last_day_start).total_seconds() / 3600)
            else:
                last_day_hours = work_hours_per_day
            
            middle_days = total_days - 2
            middle_hours = middle_days * work_hours_per_day if middle_days > 0 else 0
            
            return first_day_hours + middle_hours + last_day_hours
    
    def get_leave_by_id(self, leave_id):
        try:
            return self.session.query(Leave).filter(Leave.id == leave_id).first()
        finally:
            self.session.close()
    
    def get_user_leaves(self, user_id, status=None):
        try:
            query = self.session.query(Leave).filter(Leave.user_id == user_id)
            if status:
                query = query.filter(Leave.status == status)
            return query.order_by(Leave.created_at.desc()).all()
        finally:
            self.session.close()
    
    def get_pending_leaves_for_mentor(self, mentor_id):
        try:
            return self.session.query(Leave).filter(
                Leave.status == 'pending',
                Leave.mentor_approved == False
            ).join(User).filter(User.mentor_id == mentor_id).all()
        finally:
            self.session.close()
    
    def mentor_approve(self, leave_id, approved, comment=None):
        try:
            leave = self.session.query(Leave).filter(Leave.id == leave_id).first()
            if not leave:
                return None, "请假申请不存在"
            
            if leave.status != 'pending':
                return None, "该申请已处理，无法再次审批"
            
            leave.mentor_approved = approved
            leave.mentor_comment = comment
            
            if approved:
                leave.status = 'mentor_approved'
            else:
                leave.status = 'rejected'
            
            self.session.commit()
            self.session.refresh(leave)
            
            status_msg = "批准" if approved else "拒绝"
            return leave, f"导师已{status_msg}该请假申请"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def admin_approve(self, leave_id, approved, comment=None):
        try:
            leave = self.session.query(Leave).filter(Leave.id == leave_id).first()
            if not leave:
                return None, "请假申请不存在"
            
            if leave.status != 'mentor_approved':
                return None, "该申请还未经过导师审批，或已被拒绝"
            
            leave.admin_approved = approved
            leave.admin_comment = comment
            leave.status = 'approved' if approved else 'rejected'
            
            self.session.commit()
            self.session.refresh(leave)
            
            status_msg = "批准" if approved else "拒绝"
            return leave, f"管理员已{status_msg}该请假申请"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def get_monthly_leaves(self, user_id, year, month):
        try:
            from calendar import monthrange
            _, last_day = monthrange(year, month)
            start_date = date(year, month, 1)
            end_date = date(year, month, last_day)
            
            return self.session.query(Leave).filter(
                Leave.user_id == user_id,
                Leave.start_date <= end_date,
                Leave.end_date >= start_date,
                Leave.status == 'approved'
            ).all()
        finally:
            self.session.close()
    
    def close(self):
        self.session.close()
