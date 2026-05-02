from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from datetime import datetime, date, time
from functools import wraps
from models import init_db
from services import UserService, AttendanceService, LeaveService, OvertimeService, ReportService

app = Flask(__name__)
app.secret_key = 'intern_attendance_system_secret_key_2024'

def initialize_database():
    init_db()
    user_service = UserService()
    admin = user_service.authenticate('admin', 'admin123')
    
    if not admin:
        user_service2 = UserService()
        user_service2.create_user(
            username='admin',
            password='admin123',
            name='系统管理员',
            role='admin',
            department='行政部'
        )
        print("已创建默认管理员账户: admin / admin123")
    else:
        print("数据库已初始化完成")

initialize_database()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'role' not in session or session['role'] not in roles:
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        user_service = UserService()
        user = user_service.authenticate(username, password)
        
        if user:
            session['user_id'] = user.id
            session['username'] = user.username
            session['name'] = user.name
            session['role'] = user.role
            session['department'] = user.department
            return redirect(url_for('dashboard'))
        else:
            error = '用户名或密码错误'
            return render_template('login.html', error=error)
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    user_service = UserService()
    user = user_service.get_user_by_id(session['user_id'])
    
    today = date.today()
    attendance_service = AttendanceService()
    today_attendance = attendance_service.get_today_attendance(session['user_id'])
    
    return render_template('dashboard.html', 
                         user=user,
                         today_attendance=today_attendance,
                         today=today)

@app.route('/checkin', methods=['POST'])
@login_required
def checkin():
    service = AttendanceService()
    result, msg = service.check_in(session['user_id'])
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': result is not None, 'message': msg})
    
    return redirect(url_for('dashboard'))

@app.route('/checkout', methods=['POST'])
@login_required
def checkout():
    service = AttendanceService()
    result, msg = service.check_out(session['user_id'])
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': result is not None, 'message': msg})
    
    return redirect(url_for('dashboard'))

@app.route('/overtime')
@login_required
@role_required('intern')
def overtime_list():
    service = OvertimeService()
    overtimes = service.get_user_overtimes(session['user_id'])
    
    return render_template('overtime_list.html', overtimes=overtimes)

@app.route('/overtime/new', methods=['GET', 'POST'])
@login_required
@role_required('intern')
def overtime_new():
    if request.method == 'POST':
        date_str = request.form.get('overtime_date', '').strip()
        start_time_str = request.form.get('start_time', '').strip()
        end_time_str = request.form.get('end_time', '').strip()
        reason = request.form.get('reason', '').strip()
        
        try:
            overtime_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            start_time = datetime.strptime(start_time_str, '%H:%M').time()
            end_time = datetime.strptime(end_time_str, '%H:%M').time()
        except ValueError as e:
            return render_template('overtime_form.html', 
                                 error='日期或时间格式错误',
                                 form_data=request.form)
        
        service = OvertimeService()
        result, msg = service.register_overtime(
            user_id=session['user_id'],
            overtime_date=overtime_date,
            start_time=start_time,
            end_time=end_time,
            reason=reason
        )
        
        if result:
            return redirect(url_for('overtime_list'))
        else:
            return render_template('overtime_form.html', 
                                 error=msg,
                                 form_data=request.form)
    
    today = date.today()
    default_date = today.strftime('%Y-%m-%d')
    return render_template('overtime_form.html', 
                         form_data={'overtime_date': default_date})

@app.route('/leave')
@login_required
@role_required('intern')
def leave_list():
    service = LeaveService()
    leaves = service.get_user_leaves(session['user_id'])
    
    return render_template('leave_list.html', leaves=leaves)

@app.route('/leave/new', methods=['GET', 'POST'])
@login_required
@role_required('intern')
def leave_new():
    if request.method == 'POST':
        leave_type = request.form.get('leave_type', '').strip()
        start_date_str = request.form.get('start_date', '').strip()
        end_date_str = request.form.get('end_date', '').strip()
        start_time_str = request.form.get('start_time', '').strip()
        end_time_str = request.form.get('end_time', '').strip()
        reason = request.form.get('reason', '').strip()
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            return render_template('leave_form.html', 
                                 error='日期格式错误',
                                 form_data=request.form)
        
        start_time = None
        end_time = None
        
        if start_date == end_date and start_time_str and end_time_str:
            try:
                start_time = datetime.strptime(start_time_str, '%H:%M').time()
                end_time = datetime.strptime(end_time_str, '%H:%M').time()
            except ValueError:
                pass
        
        service = LeaveService()
        result, msg = service.apply_leave(
            user_id=session['user_id'],
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            reason=reason,
            start_time=start_time,
            end_time=end_time
        )
        
        if result:
            return redirect(url_for('leave_list'))
        else:
            return render_template('leave_form.html', 
                                 error=msg,
                                 form_data=request.form)
    
    today = date.today()
    default_date = today.strftime('%Y-%m-%d')
    return render_template('leave_form.html', 
                         form_data={'start_date': default_date, 'end_date': default_date})

@app.route('/attendance')
@login_required
def attendance_history():
    service = AttendanceService()
    
    year = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', date.today().month, type=int)
    
    attendances = service.get_monthly_attendance(session['user_id'], year, month)
    
    return render_template('attendance_history.html', 
                         attendances=attendances,
                         year=year,
                         month=month)

@app.route('/report')
@login_required
@role_required('intern')
def my_report():
    service = ReportService()
    user_service = UserService()
    
    year = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', date.today().month, type=int)
    
    stats = service.calculate_monthly_stats(session['user_id'], year, month)
    report = service.get_report(session['user_id'], year, month)
    
    return render_template('report.html', 
                         stats=stats,
                         report=report,
                         year=year,
                         month=month)

@app.route('/report/generate', methods=['POST'])
@login_required
@role_required('intern')
def generate_report():
    year = request.form.get('year', date.today().year, type=int)
    month = request.form.get('month', date.today().month, type=int)
    
    service = ReportService()
    result, msg = service.generate_monthly_report(session['user_id'], year, month)
    
    return redirect(url_for('my_report', year=year, month=month))

@app.route('/mentor/overtimes')
@login_required
@role_required('mentor')
def mentor_pending_overtimes():
    service = OvertimeService()
    user_service = UserService()
    
    pending = service.get_pending_overtimes_for_mentor(session['user_id'])
    
    overtimes_with_user = []
    for ot in pending:
        user = user_service.get_user_by_id(ot.user_id)
        overtimes_with_user.append({
            'overtime': ot,
            'user_name': user.name if user else '未知'
        })
    
    return render_template('mentor_overtimes.html', 
                         overtimes=overtimes_with_user)

@app.route('/mentor/overtime/<int:ot_id>/approve', methods=['POST'])
@login_required
@role_required('mentor')
def mentor_approve_overtime(ot_id):
    approved = request.form.get('action') == 'approve'
    comment = request.form.get('comment', '').strip()
    
    service = OvertimeService()
    result, msg = service.mentor_approve(ot_id, approved, comment)
    
    return redirect(url_for('mentor_pending_overtimes'))

@app.route('/mentor/leaves')
@login_required
@role_required('mentor')
def mentor_pending_leaves():
    service = LeaveService()
    user_service = UserService()
    
    pending = service.get_pending_leaves_for_mentor(session['user_id'])
    
    leaves_with_user = []
    for leave in pending:
        user = user_service.get_user_by_id(leave.user_id)
        leaves_with_user.append({
            'leave': leave,
            'user_name': user.name if user else '未知'
        })
    
    return render_template('mentor_leaves.html', 
                         leaves=leaves_with_user)

@app.route('/mentor/leave/<int:leave_id>/approve', methods=['POST'])
@login_required
@role_required('mentor')
def mentor_approve_leave(leave_id):
    approved = request.form.get('action') == 'approve'
    comment = request.form.get('comment', '').strip()
    
    service = LeaveService()
    result, msg = service.mentor_approve(leave_id, approved, comment)
    
    return redirect(url_for('mentor_pending_leaves'))

@app.route('/mentor/reports')
@login_required
@role_required('mentor')
def mentor_pending_reports():
    service = ReportService()
    user_service = UserService()
    
    pending = service.get_pending_reports_for_mentor(session['user_id'])
    
    reports_with_user = []
    for report in pending:
        user = user_service.get_user_by_id(report.user_id)
        reports_with_user.append({
            'report': report,
            'user_name': user.name if user else '未知'
        })
    
    return render_template('mentor_reports.html', 
                         reports=reports_with_user)

@app.route('/mentor/report/<int:report_id>/confirm', methods=['POST'])
@login_required
@role_required('mentor')
def mentor_confirm_report(report_id):
    confirmed = request.form.get('action') == 'confirm'
    
    service = ReportService()
    result, msg = service.mentor_confirm_report(report_id, confirmed)
    
    return redirect(url_for('mentor_pending_reports'))

@app.route('/admin/users')
@login_required
@role_required('admin')
def admin_users():
    service = UserService()
    users = service.get_all_users()
    
    user_map = {u.id: u for u in users}
    users_with_mentor = []
    for user in users:
        mentor_name = user_map.get(user.mentor_id).name if user.mentor_id and user.mentor_id in user_map else '-'
        users_with_mentor.append({
            'user': user,
            'mentor_name': mentor_name
        })
    
    return render_template('admin_users.html', users=users_with_mentor)

@app.route('/admin/user/new', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def admin_user_new():
    user_service = UserService()
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        name = request.form.get('name', '').strip()
        role = request.form.get('role', 'intern').strip()
        department = request.form.get('department', '').strip()
        mentor_id = request.form.get('mentor_id', None)
        hourly_wage = request.form.get('hourly_wage', 0, type=float)
        
        mentor_id = int(mentor_id) if mentor_id and mentor_id != '' else None
        
        result, msg = user_service.create_user(
            username=username,
            password=password,
            name=name,
            role=role,
            department=department,
            mentor_id=mentor_id,
            hourly_wage=hourly_wage
        )
        
        if result:
            return redirect(url_for('admin_users'))
        else:
            mentors = user_service.get_users_by_role('mentor')
            return render_template('admin_user_form.html', 
                                 error=msg,
                                 form_data=request.form,
                                 mentors=mentors)
    
    mentors = user_service.get_users_by_role('mentor')
    return render_template('admin_user_form.html', 
                         form_data={},
                         mentors=mentors)

@app.route('/init')
def init_system():
    init_db()
    
    user_service = UserService()
    admin = user_service.authenticate('admin', 'admin123')
    
    if not admin:
        user_service.create_user(
            username='admin',
            password='admin123',
            name='系统管理员',
            role='admin',
            department='行政部'
        )
    
    return "系统初始化完成！默认管理员: admin / admin123"

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5001)
