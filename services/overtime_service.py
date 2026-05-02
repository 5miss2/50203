from datetime import datetime, date, time, timedelta
from models import Overtime, User, SessionLocal
from config import OVERTIME_RATE, ALLOWANCE_PER_HOUR

class OvertimeService:
    def __init__(self):
        self.session = SessionLocal()
    
    def register_overtime(self, user_id, overtime_date, start_time, end_time, reason):
        try:
            start_dt = datetime.combine(overtime_date, start_time)
            end_dt = datetime.combine(overtime_date, end_time)
            
            if end_dt <= start_dt:
                return None, "结束时间必须晚于开始时间"
            
            total_hours = (end_dt - start_dt).total_seconds() / 3600
            allowance = total_hours * ALLOWANCE_PER_HOUR
            
            overtime = Overtime(
                user_id=user_id,
                date=overtime_date,
                start_time=start_time,
                end_time=end_time,
                reason=reason,
                total_hours=total_hours,
                allowance=allowance,
                status='pending'
            )
            
            self.session.add(overtime)
            self.session.commit()
            self.session.refresh(overtime)
            
            return overtime, f"加班登记提交成功！加班时长: {total_hours:.2f}小时, 预计补贴: ¥{allowance:.2f}"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def get_overtime_by_id(self, overtime_id):
        try:
            return self.session.query(Overtime).filter(Overtime.id == overtime_id).first()
        finally:
            self.session.close()
    
    def get_user_overtimes(self, user_id, status=None):
        try:
            query = self.session.query(Overtime).filter(Overtime.user_id == user_id)
            if status:
                query = query.filter(Overtime.status == status)
            return query.order_by(Overtime.created_at.desc()).all()
        finally:
            self.session.close()
    
    def get_pending_overtimes_for_mentor(self, mentor_id):
        try:
            return self.session.query(Overtime).filter(
                Overtime.status == 'pending',
                Overtime.mentor_approved == False
            ).join(User).filter(User.mentor_id == mentor_id).all()
        finally:
            self.session.close()
    
    def mentor_approve(self, overtime_id, approved, comment=None):
        try:
            overtime = self.session.query(Overtime).filter(Overtime.id == overtime_id).first()
            if not overtime:
                return None, "加班登记不存在"
            
            if overtime.status != 'pending':
                return None, "该登记已处理，无法再次审批"
            
            overtime.mentor_approved = approved
            overtime.mentor_comment = comment
            overtime.status = 'approved' if approved else 'rejected'
            
            self.session.commit()
            self.session.refresh(overtime)
            
            status_msg = "批准" if approved else "拒绝"
            return overtime, f"导师已{status_msg}该加班登记"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def get_monthly_overtimes(self, user_id, year, month):
        try:
            from calendar import monthrange
            _, last_day = monthrange(year, month)
            start_date = date(year, month, 1)
            end_date = date(year, month, last_day)
            
            return self.session.query(Overtime).filter(
                Overtime.user_id == user_id,
                Overtime.date >= start_date,
                Overtime.date <= end_date,
                Overtime.status == 'approved'
            ).all()
        finally:
            self.session.close()
    
    def calculate_monthly_overtime_stats(self, user_id, year, month):
        try:
            overtimes = self.get_monthly_overtimes(user_id, year, month)
            
            total_hours = sum(ot.total_hours for ot in overtimes)
            total_allowance = sum(ot.allowance for ot in overtimes)
            
            return {
                'total_hours': total_hours,
                'total_allowance': total_allowance,
                'count': len(overtimes)
            }
        finally:
            self.session.close()
    
    def close(self):
        self.session.close()
