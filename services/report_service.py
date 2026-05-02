from datetime import datetime, date
from calendar import monthrange
from models import MonthlyReport, Attendance, Leave, Overtime, User, SessionLocal
from config import ALLOWANCE_PER_HOUR

class ReportService:
    def __init__(self):
        self.session = SessionLocal()
    
    def calculate_monthly_stats(self, user_id, year, month):
        try:
            _, last_day = monthrange(year, month)
            start_date = date(year, month, 1)
            end_date = date(year, month, last_day)
            
            attendances = self.session.query(Attendance).filter(
                Attendance.user_id == user_id,
                Attendance.date >= start_date,
                Attendance.date <= end_date,
                Attendance.status == 'completed'
            ).all()
            
            leaves = self.session.query(Leave).filter(
                Leave.user_id == user_id,
                Leave.start_date <= end_date,
                Leave.end_date >= start_date,
                Leave.status == 'approved'
            ).all()
            
            overtimes = self.session.query(Overtime).filter(
                Overtime.user_id == user_id,
                Overtime.date >= start_date,
                Overtime.date <= end_date,
                Overtime.status == 'approved'
            ).all()
            
            total_work_days = len(attendances)
            total_work_hours = sum(a.work_hours for a in attendances)
            total_overtime_hours = sum(ot.total_hours for ot in overtimes)
            total_leave_hours = sum(l.total_hours for l in leaves)
            
            late_days = sum(1 for a in attendances if a.is_late)
            early_leave_days = sum(1 for a in attendances if a.is_early_leave)
            
            total_allowance = sum(ot.allowance for ot in overtimes)
            
            user = self.session.query(User).filter(User.id == user_id).first()
            hourly_wage = user.hourly_wage if user else 0
            
            base_salary = total_work_hours * hourly_wage
            total_salary = base_salary + total_allowance
            
            return {
                'total_work_days': total_work_days,
                'total_work_hours': total_work_hours,
                'total_overtime_hours': total_overtime_hours,
                'total_leave_hours': total_leave_hours,
                'late_days': late_days,
                'early_leave_days': early_leave_days,
                'total_allowance': total_allowance,
                'base_salary': base_salary,
                'total_salary': total_salary
            }
        finally:
            self.session.close()
    
    def generate_monthly_report(self, user_id, year, month):
        try:
            existing = self.session.query(MonthlyReport).filter(
                MonthlyReport.user_id == user_id,
                MonthlyReport.year == year,
                MonthlyReport.month == month
            ).first()
            
            stats = self.calculate_monthly_stats(user_id, year, month)
            
            if existing:
                existing.total_work_days = stats['total_work_days']
                existing.total_work_hours = stats['total_work_hours']
                existing.total_overtime_hours = stats['total_overtime_hours']
                existing.total_leave_hours = stats['total_leave_hours']
                existing.late_days = stats['late_days']
                existing.early_leave_days = stats['early_leave_days']
                existing.total_allowance = stats['total_allowance']
                existing.base_salary = stats['base_salary']
                existing.total_salary = stats['total_salary']
                existing.status = 'draft'
                existing.mentor_confirmed = False
                existing.admin_confirmed = False
            else:
                report = MonthlyReport(
                    user_id=user_id,
                    year=year,
                    month=month,
                    total_work_days=stats['total_work_days'],
                    total_work_hours=stats['total_work_hours'],
                    total_overtime_hours=stats['total_overtime_hours'],
                    total_leave_hours=stats['total_leave_hours'],
                    late_days=stats['late_days'],
                    early_leave_days=stats['early_leave_days'],
                    total_allowance=stats['total_allowance'],
                    base_salary=stats['base_salary'],
                    total_salary=stats['total_salary'],
                    status='draft',
                    mentor_confirmed=False,
                    admin_confirmed=False
                )
                self.session.add(report)
            
            self.session.commit()
            
            return self.get_report(user_id, year, month), "月度报表生成成功"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def get_report(self, user_id, year, month):
        try:
            return self.session.query(MonthlyReport).filter(
                MonthlyReport.user_id == user_id,
                MonthlyReport.year == year,
                MonthlyReport.month == month
            ).first()
        finally:
            self.session.close()
    
    def get_all_reports_by_month(self, year, month):
        try:
            return self.session.query(MonthlyReport).filter(
                MonthlyReport.year == year,
                MonthlyReport.month == month
            ).all()
        finally:
            self.session.close()
    
    def mentor_confirm_report(self, report_id, confirmed, comment=None):
        try:
            report = self.session.query(MonthlyReport).filter(MonthlyReport.id == report_id).first()
            if not report:
                return None, "报表不存在"
            
            report.mentor_confirmed = confirmed
            
            if confirmed:
                if report.admin_confirmed:
                    report.status = 'confirmed'
                else:
                    report.status = 'mentor_confirmed'
            else:
                report.status = 'rejected'
            
            self.session.commit()
            self.session.refresh(report)
            
            status_msg = "确认" if confirmed else "拒绝"
            return report, f"导师已{status_msg}该月度报表"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def admin_confirm_report(self, report_id, confirmed, comment=None):
        try:
            report = self.session.query(MonthlyReport).filter(MonthlyReport.id == report_id).first()
            if not report:
                return None, "报表不存在"
            
            if not report.mentor_confirmed:
                return None, "需要先经过导师确认"
            
            report.admin_confirmed = confirmed
            
            if confirmed:
                report.status = 'confirmed'
            else:
                report.status = 'rejected'
            
            self.session.commit()
            self.session.refresh(report)
            
            status_msg = "确认" if confirmed else "拒绝"
            return report, f"管理员已{status_msg}该月度报表"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def get_pending_reports_for_mentor(self, mentor_id):
        try:
            from services.user_service import UserService
            
            interns = self.session.query(User).filter(
                User.role == 'intern',
                User.mentor_id == mentor_id
            ).all()
            
            intern_ids = [i.id for i in interns]
            
            return self.session.query(MonthlyReport).filter(
                MonthlyReport.user_id.in_(intern_ids),
                MonthlyReport.mentor_confirmed == False
            ).all()
        finally:
            self.session.close()
    
    def close(self):
        self.session.close()
