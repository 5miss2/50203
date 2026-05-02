from datetime import datetime, date, time
from tabulate import tabulate
from models import init_db
from services import UserService, AttendanceService, LeaveService, OvertimeService, ReportService

current_user = None

def clear_screen():
    import os
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header(title):
    print("=" * 60)
    print(f"  {title}")
    print("=" * 60)

def get_input(prompt, required=True):
    while True:
        value = input(prompt).strip()
        if not required or value:
            return value
        print("此项为必填项，请重新输入！")

def parse_date(date_str):
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return None

def parse_time(time_str):
    try:
        return datetime.strptime(time_str, '%H:%M').time()
    except ValueError:
        return None

def initialize_system():
    print_header("实习生考勤系统 - 初始化")
    init_db()
    
    user_service = UserService()
    admin = user_service.authenticate('admin', 'admin123')
    
    if not admin:
        user, msg = user_service.create_user(
            username='admin',
            password='admin123',
            name='系统管理员',
            role='admin',
            department='行政部'
        )
        print(f"已创建默认管理员账户: admin / admin123")
    else:
        print("系统已初始化完成")

def login():
    global current_user
    
    print_header("用户登录")
    username = get_input("用户名: ")
    password = get_input("密码: ")
    
    user_service = UserService()
    user = user_service.authenticate(username, password)
    
    if user:
        current_user = user
        print(f"\n登录成功！欢迎 {user.name} ({user.role})")
        input("\n按回车键继续...")
        return True
    else:
        print("\n用户名或密码错误！")
        input("\n按回车键继续...")
        return False

def show_intern_menu():
    while True:
        clear_screen()
        print_header(f"实习生菜单 - {current_user.name}")
        print("\n1. 打卡签到")
        print("2. 打卡签退")
        print("3. 查看今日考勤状态")
        print("4. 申请请假")
        print("5. 查看我的请假记录")
        print("6. 登记加班")
        print("7. 查看我的加班记录")
        print("8. 查看月度统计")
        print("9. 生成月度报表")
        print("0. 退出登录")
        
        choice = get_input("\n请选择功能: ")
        
        if choice == '1':
            do_check_in()
        elif choice == '2':
            do_check_out()
        elif choice == '3':
            view_today_attendance()
        elif choice == '4':
            apply_leave()
        elif choice == '5':
            view_my_leaves()
        elif choice == '6':
            register_overtime()
        elif choice == '7':
            view_my_overtimes()
        elif choice == '8':
            view_monthly_stats()
        elif choice == '9':
            generate_my_report()
        elif choice == '0':
            global current_user
            current_user = None
            break
        else:
            print("无效的选择！")
            input("\n按回车键继续...")

def show_mentor_menu():
    while True:
        clear_screen()
        print_header(f"导师菜单 - {current_user.name}")
        print("\n1. 查看我的实习生")
        print("2. 审批请假申请")
        print("3. 审批加班登记")
        print("4. 确认月度报表")
        print("5. 查看全部考勤记录（按日期）")
        print("0. 退出登录")
        
        choice = get_input("\n请选择功能: ")
        
        if choice == '1':
            view_my_interns()
        elif choice == '2':
            approve_leaves()
        elif choice == '3':
            approve_overtimes()
        elif choice == '4':
            confirm_reports()
        elif choice == '5':
            view_attendance_by_date()
        elif choice == '0':
            global current_user
            current_user = None
            break
        else:
            print("无效的选择！")
            input("\n按回车键继续...")

def show_admin_menu():
    while True:
        clear_screen()
        print_header(f"管理员菜单 - {current_user.name}")
        print("\n1. 用户管理")
        print("2. 查看全部考勤记录")
        print("3. 查看全部请假申请")
        print("4. 查看全部加班登记")
        print("5. 审批请假申请（最终审批）")
        print("6. 确认月度报表（最终确认）")
        print("7. 查看全部月度报表")
        print("0. 退出登录")
        
        choice = get_input("\n请选择功能: ")
        
        if choice == '1':
            user_management()
        elif choice == '2':
            view_all_attendances()
        elif choice == '3':
            view_all_leaves()
        elif choice == '4':
            view_all_overtimes()
        elif choice == '5':
            admin_approve_leaves()
        elif choice == '6':
            admin_confirm_reports()
        elif choice == '7':
            view_all_reports()
        elif choice == '0':
            global current_user
            current_user = None
            break
        else:
            print("无效的选择！")
            input("\n按回车键继续...")

def do_check_in():
    clear_screen()
    print_header("打卡签到")
    
    service = AttendanceService()
    result, msg = service.check_in(current_user.id)
    
    print(f"\n{msg}")
    input("\n按回车键继续...")

def do_check_out():
    clear_screen()
    print_header("打卡签退")
    
    service = AttendanceService()
    result, msg = service.check_out(current_user.id)
    
    print(f"\n{msg}")
    input("\n按回车键继续...")

def view_today_attendance():
    clear_screen()
    print_header("今日考勤状态")
    
    service = AttendanceService()
    attendance = service.get_today_attendance(current_user.id)
    
    if attendance:
        data = [
            ["日期", attendance.date],
            ["签到时间", attendance.check_in.strftime('%H:%M:%S') if attendance.check_in else "未签到"],
            ["签退时间", attendance.check_out.strftime('%H:%M:%S') if attendance.check_out else "未签退"],
            ["工时", f"{attendance.work_hours:.2f} 小时" if attendance.work_hours else "0 小时"],
            ["是否迟到", "是" if attendance.is_late else "否"],
            ["是否早退", "是" if attendance.is_early_leave else "否"],
            ["状态", attendance.status]
        ]
        print(tabulate(data, tablefmt="grid"))
    else:
        print("\n今日暂无考勤记录")
    
    input("\n按回车键继续...")

def apply_leave():
    clear_screen()
    print_header("申请请假")
    
    print("\n请假类型:")
    print("1. 事假")
    print("2. 病假")
    print("3. 年假")
    print("4. 其他")
    
    type_choice = get_input("\n请选择请假类型: ")
    type_map = {'1': '事假', '2': '病假', '3': '年假', '4': '其他'}
    leave_type = type_map.get(type_choice, '其他')
    
    start_date_str = get_input("开始日期 (YYYY-MM-DD): ")
    start_date = parse_date(start_date_str)
    while not start_date:
        start_date_str = get_input("日期格式错误，请重新输入 (YYYY-MM-DD): ")
        start_date = parse_date(start_date_str)
    
    end_date_str = get_input("结束日期 (YYYY-MM-DD): ")
    end_date = parse_date(end_date_str)
    while not end_date or end_date < start_date:
        end_date_str = get_input("结束日期必须大于等于开始日期，请重新输入 (YYYY-MM-DD): ")
        end_date = parse_date(end_date_str)
    
    start_time = None
    end_time = None
    
    if start_date == end_date:
        use_time = get_input("是否指定具体时间？(y/n): ").lower()
        if use_time == 'y':
            start_time_str = get_input("开始时间 (HH:MM): ")
            start_time = parse_time(start_time_str)
            while not start_time:
                start_time_str = get_input("时间格式错误，请重新输入 (HH:MM): ")
                start_time = parse_time(start_time_str)
            
            end_time_str = get_input("结束时间 (HH:MM): ")
            end_time = parse_time(end_time_str)
            while not end_time:
                end_time_str = get_input("时间格式错误，请重新输入 (HH:MM): ")
                end_time = parse_time(end_time_str)
    
    reason = get_input("请假原因: ")
    
    service = LeaveService()
    result, msg = service.apply_leave(
        user_id=current_user.id,
        leave_type=leave_type,
        start_date=start_date,
        end_date=end_date,
        reason=reason,
        start_time=start_time,
        end_time=end_time
    )
    
    print(f"\n{msg}")
    input("\n按回车键继续...")

def view_my_leaves():
    clear_screen()
    print_header("我的请假记录")
    
    service = LeaveService()
    leaves = service.get_user_leaves(current_user.id)
    
    if leaves:
        data = []
        for leave in leaves:
            data.append([
                leave.id,
                leave.leave_type,
                f"{leave.start_date} 至 {leave.end_date}",
                f"{leave.total_hours:.1f} 小时",
                leave.status,
                "已通过" if leave.mentor_approved else "待审批"
            ])
        
        headers = ["ID", "类型", "日期", "时长", "状态", "导师审批"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
    else:
        print("\n暂无请假记录")
    
    input("\n按回车键继续...")

def register_overtime():
    clear_screen()
    print_header("登记加班")
    
    date_str = get_input("加班日期 (YYYY-MM-DD): ")
    overtime_date = parse_date(date_str)
    while not overtime_date:
        date_str = get_input("日期格式错误，请重新输入 (YYYY-MM-DD): ")
        overtime_date = parse_date(date_str)
    
    start_time_str = get_input("开始时间 (HH:MM): ")
    start_time = parse_time(start_time_str)
    while not start_time:
        start_time_str = get_input("时间格式错误，请重新输入 (HH:MM): ")
        start_time = parse_time(start_time_str)
    
    end_time_str = get_input("结束时间 (HH:MM): ")
    end_time = parse_time(end_time_str)
    while not end_time:
        end_time_str = get_input("时间格式错误，请重新输入 (HH:MM): ")
        end_time = parse_time(end_time_str)
    
    reason = get_input("加班原因: ")
    
    service = OvertimeService()
    result, msg = service.register_overtime(
        user_id=current_user.id,
        overtime_date=overtime_date,
        start_time=start_time,
        end_time=end_time,
        reason=reason
    )
    
    print(f"\n{msg}")
    input("\n按回车键继续...")

def view_my_overtimes():
    clear_screen()
    print_header("我的加班记录")
    
    service = OvertimeService()
    overtimes = service.get_user_overtimes(current_user.id)
    
    if overtimes:
        data = []
        for ot in overtimes:
            data.append([
                ot.id,
                ot.date,
                f"{ot.start_time} - {ot.end_time}",
                f"{ot.total_hours:.1f} 小时",
                f"¥{ot.allowance:.2f}",
                ot.status,
                "已通过" if ot.mentor_approved else "待审批"
            ])
        
        headers = ["ID", "日期", "时间", "时长", "补贴", "状态", "导师审批"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
    else:
        print("\n暂无加班记录")
    
    input("\n按回车键继续...")

def view_monthly_stats():
    clear_screen()
    print_header("月度统计")
    
    year = int(get_input("年份: "))
    month = int(get_input("月份: "))
    
    service = ReportService()
    stats = service.calculate_monthly_stats(current_user.id, year, month)
    
    if stats:
        data = [
            ["工作天数", f"{stats['total_work_days']} 天"],
            ["总工时", f"{stats['total_work_hours']:.2f} 小时"],
            ["加班时长", f"{stats['total_overtime_hours']:.2f} 小时"],
            ["请假时长", f"{stats['total_leave_hours']:.2f} 小时"],
            ["迟到天数", f"{stats['late_days']} 天"],
            ["早退天数", f"{stats['early_leave_days']} 天"],
            ["加班补贴", f"¥{stats['total_allowance']:.2f}"],
            ["基础工资", f"¥{stats['base_salary']:.2f}"],
            ["总工资", f"¥{stats['total_salary']:.2f}"]
        ]
        print(tabulate(data, tablefmt="grid"))
    else:
        print("\n暂无统计数据")
    
    input("\n按回车键继续...")

def generate_my_report():
    clear_screen()
    print_header("生成月度报表")
    
    year = int(get_input("年份: "))
    month = int(get_input("月份: "))
    
    service = ReportService()
    result, msg = service.generate_monthly_report(current_user.id, year, month)
    
    print(f"\n{msg}")
    
    if result:
        data = [
            ["工作天数", f"{result.total_work_days} 天"],
            ["总工时", f"{result.total_work_hours:.2f} 小时"],
            ["加班时长", f"{result.total_overtime_hours:.2f} 小时"],
            ["请假时长", f"{result.total_leave_hours:.2f} 小时"],
            ["迟到天数", f"{result.late_days} 天"],
            ["早退天数", f"{result.early_leave_days} 天"],
            ["加班补贴", f"¥{result.total_allowance:.2f}"],
            ["基础工资", f"¥{result.base_salary:.2f}"],
            ["总工资", f"¥{result.total_salary:.2f}"],
            ["状态", result.status]
        ]
        print(tabulate(data, tablefmt="grid"))
    
    input("\n按回车键继续...")

def view_my_interns():
    clear_screen()
    print_header("我的实习生")
    
    service = UserService()
    interns = service.get_interns_by_mentor(current_user.id)
    
    if interns:
        data = []
        for intern in interns:
            data.append([
                intern.id,
                intern.username,
                intern.name,
                intern.department or "-",
                f"¥{intern.hourly_wage:.2f}/小时"
            ])
        
        headers = ["ID", "用户名", "姓名", "部门", "时薪"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
    else:
        print("\n暂无实习生")
    
    input("\n按回车键继续...")

def approve_leaves():
    clear_screen()
    print_header("审批请假申请")
    
    service = LeaveService()
    pending = service.get_pending_leaves_for_mentor(current_user.id)
    
    if pending:
        data = []
        for leave in pending:
            user_service = UserService()
            user = user_service.get_user_by_id(leave.user_id)
            user_name = user.name if user else "未知"
            
            data.append([
                leave.id,
                user_name,
                leave.leave_type,
                f"{leave.start_date} 至 {leave.end_date}",
                f"{leave.total_hours:.1f} 小时",
                leave.reason
            ])
        
        headers = ["ID", "申请人", "类型", "日期", "时长", "原因"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
        
        leave_id = get_input("\n请输入要审批的请假ID (按回车跳过): ", required=False)
        if leave_id:
            leave_id = int(leave_id)
            action = get_input("请选择 (1.批准 2.拒绝): ")
            approved = action == '1'
            comment = get_input("审批意见 (可选): ", required=False)
            
            result, msg = service.mentor_approve(leave_id, approved, comment)
            print(f"\n{msg}")
    else:
        print("\n暂无待审批的请假申请")
    
    input("\n按回车键继续...")

def approve_overtimes():
    clear_screen()
    print_header("审批加班登记")
    
    service = OvertimeService()
    pending = service.get_pending_overtimes_for_mentor(current_user.id)
    
    if pending:
        data = []
        for ot in pending:
            user_service = UserService()
            user = user_service.get_user_by_id(ot.user_id)
            user_name = user.name if user else "未知"
            
            data.append([
                ot.id,
                user_name,
                ot.date,
                f"{ot.start_time} - {ot.end_time}",
                f"{ot.total_hours:.1f} 小时",
                f"¥{ot.allowance:.2f}",
                ot.reason
            ])
        
        headers = ["ID", "申请人", "日期", "时间", "时长", "补贴", "原因"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
        
        ot_id = get_input("\n请输入要审批的加班ID (按回车跳过): ", required=False)
        if ot_id:
            ot_id = int(ot_id)
            action = get_input("请选择 (1.批准 2.拒绝): ")
            approved = action == '1'
            comment = get_input("审批意见 (可选): ", required=False)
            
            result, msg = service.mentor_approve(ot_id, approved, comment)
            print(f"\n{msg}")
    else:
        print("\n暂无待审批的加班登记")
    
    input("\n按回车键继续...")

def confirm_reports():
    clear_screen()
    print_header("确认月度报表")
    
    service = ReportService()
    pending = service.get_pending_reports_for_mentor(current_user.id)
    
    if pending:
        data = []
        for report in pending:
            user_service = UserService()
            user = user_service.get_user_by_id(report.user_id)
            user_name = user.name if user else "未知"
            
            data.append([
                report.id,
                user_name,
                f"{report.year}年{report.month}月",
                f"{report.total_work_hours:.1f} 小时",
                f"{report.total_overtime_hours:.1f} 小时",
                f"¥{report.total_salary:.2f}",
                report.status
            ])
        
        headers = ["ID", "实习生", "月份", "工时", "加班", "总工资", "状态"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
        
        report_id = get_input("\n请输入要确认的报表ID (按回车跳过): ", required=False)
        if report_id:
            report_id = int(report_id)
            action = get_input("请选择 (1.确认 2.拒绝): ")
            confirmed = action == '1'
            
            result, msg = service.mentor_confirm_report(report_id, confirmed)
            print(f"\n{msg}")
    else:
        print("\n暂无待确认的月度报表")
    
    input("\n按回车键继续...")

def view_attendance_by_date():
    clear_screen()
    print_header("查看考勤记录")
    
    date_str = get_input("查询日期 (YYYY-MM-DD): ")
    target_date = parse_date(date_str)
    while not target_date:
        date_str = get_input("日期格式错误，请重新输入 (YYYY-MM-DD): ")
        target_date = parse_date(date_str)
    
    service = AttendanceService()
    attendances = service.get_all_attendance_by_date(target_date)
    
    if attendances:
        data = []
        for a in attendances:
            user_service = UserService()
            user = user_service.get_user_by_id(a.user_id)
            user_name = user.name if user else "未知"
            
            data.append([
                user_name,
                a.check_in.strftime('%H:%M') if a.check_in else "-",
                a.check_out.strftime('%H:%M') if a.check_out else "-",
                f"{a.work_hours:.2f}h" if a.work_hours else "0h",
                "迟到" if a.is_late else "正常",
                "早退" if a.is_early_leave else "正常",
                a.status
            ])
        
        headers = ["姓名", "签到", "签退", "工时", "签到状态", "签退状态", "考勤状态"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
    else:
        print("\n该日期暂无考勤记录")
    
    input("\n按回车键继续...")

def user_management():
    while True:
        clear_screen()
        print_header("用户管理")
        print("\n1. 查看所有用户")
        print("2. 添加新用户")
        print("3. 修改用户信息")
        print("4. 删除用户")
        print("0. 返回")
        
        choice = get_input("\n请选择功能: ")
        
        if choice == '1':
            list_all_users()
        elif choice == '2':
            add_new_user()
        elif choice == '3':
            update_user_info()
        elif choice == '4':
            delete_user()
        elif choice == '0':
            break
        else:
            print("无效的选择！")
            input("\n按回车键继续...")

def list_all_users():
    clear_screen()
    print_header("所有用户")
    
    service = UserService()
    users = service.get_all_users()
    
    if users:
        data = []
        for user in users:
            mentor_name = "-"
            if user.mentor_id:
                mentor = service.get_user_by_id(user.mentor_id)
                mentor_name = mentor.name if mentor else "-"
            
            data.append([
                user.id,
                user.username,
                user.name,
                user.role,
                user.department or "-",
                mentor_name,
                f"¥{user.hourly_wage:.2f}"
            ])
        
        headers = ["ID", "用户名", "姓名", "角色", "部门", "导师", "时薪"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
    else:
        print("\n暂无用户")
    
    input("\n按回车键继续...")

def add_new_user():
    clear_screen()
    print_header("添加新用户")
    
    username = get_input("用户名: ")
    password = get_input("密码: ")
    name = get_input("姓名: ")
    
    print("\n角色:")
    print("1. 实习生 (intern)")
    print("2. 导师 (mentor)")
    print("3. 管理员 (admin)")
    
    role_choice = get_input("\n请选择角色: ")
    role_map = {'1': 'intern', '2': 'mentor', '3': 'admin'}
    role = role_map.get(role_choice, 'intern')
    
    department = get_input("部门 (可选): ", required=False)
    
    mentor_id = None
    if role == 'intern':
        service = UserService()
        mentors = service.get_users_by_role('mentor')
        
        if mentors:
            print("\n可选导师:")
            for m in mentors:
                print(f"  {m.id}. {m.name}")
            
            mentor_id_input = get_input("请选择导师ID (可选): ", required=False)
            if mentor_id_input:
                mentor_id = int(mentor_id_input)
    
    hourly_wage = 0
    if role == 'intern':
        wage_input = get_input("时薪 (可选，默认0): ", required=False)
        if wage_input:
            hourly_wage = float(wage_input)
    
    service = UserService()
    result, msg = service.create_user(
        username=username,
        password=password,
        name=name,
        role=role,
        department=department,
        mentor_id=mentor_id,
        hourly_wage=hourly_wage
    )
    
    print(f"\n{msg}")
    input("\n按回车键继续...")

def update_user_info():
    clear_screen()
    print_header("修改用户信息")
    
    user_id = int(get_input("请输入用户ID: "))
    
    service = UserService()
    user = service.get_user_by_id(user_id)
    
    if not user:
        print("\n用户不存在")
        input("\n按回车键继续...")
        return
    
    print(f"\n当前信息:")
    print(f"  用户名: {user.username}")
    print(f"  姓名: {user.name}")
    print(f"  角色: {user.role}")
    print(f"  部门: {user.department or '-'}")
    print(f"  时薪: ¥{user.hourly_wage:.2f}")
    
    print("\n直接按回车保留原值:")
    
    updates = {}
    
    new_name = get_input(f"新姓名 [{user.name}]: ", required=False)
    if new_name:
        updates['name'] = new_name
    
    new_department = get_input(f"新部门 [{user.department or '-'}]: ", required=False)
    if new_department:
        updates['department'] = new_department
    
    if user.role == 'intern':
        new_wage = get_input(f"新时薪 [{user.hourly_wage}]: ", required=False)
        if new_wage:
            updates['hourly_wage'] = float(new_wage)
    
    if updates:
        result, msg = service.update_user(user_id, **updates)
        print(f"\n{msg}")
    else:
        print("\n未进行任何修改")
    
    input("\n按回车键继续...")

def delete_user():
    clear_screen()
    print_header("删除用户")
    
    user_id = int(get_input("请输入要删除的用户ID: "))
    confirm = get_input(f"确认删除用户ID {user_id}? (y/n): ").lower()
    
    if confirm == 'y':
        service = UserService()
        result, msg = service.delete_user(user_id)
        print(f"\n{msg}")
    else:
        print("\n已取消删除")
    
    input("\n按回车键继续...")

def view_all_attendances():
    clear_screen()
    print_header("全部考勤记录")
    
    year = int(get_input("年份: "))
    month = int(get_input("月份: "))
    
    from calendar import monthrange
    _, last_day = monthrange(year, month)
    start_date = date(year, month, 1)
    end_date = date(year, month, last_day)
    
    service = AttendanceService()
    user_service = UserService()
    
    users = user_service.get_users_by_role('intern')
    
    if users:
        data = []
        for user in users:
            attendances = service.get_attendance_by_date_range(user.id, start_date, end_date)
            
            total_days = len(attendances)
            total_hours = sum(a.work_hours for a in attendances)
            late_count = sum(1 for a in attendances if a.is_late)
            early_count = sum(1 for a in attendances if a.is_early_leave)
            
            data.append([
                user.id,
                user.name,
                total_days,
                f"{total_hours:.1f}",
                late_count,
                early_count
            ])
        
        headers = ["ID", "姓名", "工作天数", "总工时(h)", "迟到", "早退"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
    else:
        print("\n暂无数据")
    
    input("\n按回车键继续...")

def view_all_leaves():
    clear_screen()
    print_header("全部请假申请")
    
    service = LeaveService()
    user_service = UserService()
    
    users = user_service.get_all_users()
    user_map = {u.id: u.name for u in users}
    
    all_leaves = []
    for user in users:
        leaves = service.get_user_leaves(user.id)
        all_leaves.extend(leaves)
    
    if all_leaves:
        data = []
        for leave in all_leaves:
            data.append([
                leave.id,
                user_map.get(leave.user_id, "未知"),
                leave.leave_type,
                f"{leave.start_date} 至 {leave.end_date}",
                f"{leave.total_hours:.1f}h",
                leave.status,
                "通过" if leave.mentor_approved else "待审",
                "通过" if leave.admin_approved else "-"
            ])
        
        headers = ["ID", "申请人", "类型", "日期", "时长", "状态", "导师", "管理员"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
    else:
        print("\n暂无请假记录")
    
    input("\n按回车键继续...")

def view_all_overtimes():
    clear_screen()
    print_header("全部加班登记")
    
    service = OvertimeService()
    user_service = UserService()
    
    users = user_service.get_all_users()
    user_map = {u.id: u.name for u in users}
    
    all_overtimes = []
    for user in users:
        overtimes = service.get_user_overtimes(user.id)
        all_overtimes.extend(overtimes)
    
    if all_overtimes:
        data = []
        for ot in all_overtimes:
            data.append([
                ot.id,
                user_map.get(ot.user_id, "未知"),
                ot.date,
                f"{ot.start_time} - {ot.end_time}",
                f"{ot.total_hours:.1f}h",
                f"¥{ot.allowance:.2f}",
                ot.status,
                "通过" if ot.mentor_approved else "待审"
            ])
        
        headers = ["ID", "申请人", "日期", "时间", "时长", "补贴", "状态", "导师"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
    else:
        print("\n暂无加班记录")
    
    input("\n按回车键继续...")

def admin_approve_leaves():
    clear_screen()
    print_header("管理员审批请假申请")
    
    service = LeaveService()
    user_service = UserService()
    
    users = user_service.get_all_users()
    user_map = {u.id: u.name for u in users}
    
    pending = []
    for user in users:
        leaves = service.get_user_leaves(user.id, status='mentor_approved')
        pending.extend(leaves)
    
    if pending:
        data = []
        for leave in pending:
            data.append([
                leave.id,
                user_map.get(leave.user_id, "未知"),
                leave.leave_type,
                f"{leave.start_date} 至 {leave.end_date}",
                f"{leave.total_hours:.1f} 小时",
                leave.reason
            ])
        
        headers = ["ID", "申请人", "类型", "日期", "时长", "原因"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
        
        leave_id = get_input("\n请输入要审批的请假ID (按回车跳过): ", required=False)
        if leave_id:
            leave_id = int(leave_id)
            action = get_input("请选择 (1.批准 2.拒绝): ")
            approved = action == '1'
            comment = get_input("审批意见 (可选): ", required=False)
            
            result, msg = service.admin_approve(leave_id, approved, comment)
            print(f"\n{msg}")
    else:
        print("\n暂无待管理员审批的请假申请")
    
    input("\n按回车键继续...")

def admin_confirm_reports():
    clear_screen()
    print_header("管理员确认月度报表")
    
    service = ReportService()
    user_service = UserService()
    
    users = user_service.get_all_users()
    user_map = {u.id: u.name for u in users}
    
    year = int(get_input("年份: "))
    month = int(get_input("月份: "))
    
    reports = service.get_all_reports_by_month(year, month)
    
    if reports:
        data = []
        for report in reports:
            if report.mentor_confirmed and not report.admin_confirmed:
                data.append([
                    report.id,
                    user_map.get(report.user_id, "未知"),
                    f"{report.total_work_hours:.1f} 小时",
                    f"{report.total_overtime_hours:.1f} 小时",
                    f"¥{report.total_salary:.2f}",
                    report.status
                ])
        
        if data:
            headers = ["ID", "实习生", "工时", "加班", "总工资", "状态"]
            print(tabulate(data, headers=headers, tablefmt="grid"))
            
            report_id = get_input("\n请输入要确认的报表ID (按回车跳过): ", required=False)
            if report_id:
                report_id = int(report_id)
                action = get_input("请选择 (1.确认 2.拒绝): ")
                confirmed = action == '1'
                
                result, msg = service.admin_confirm_report(report_id, confirmed)
                print(f"\n{msg}")
        else:
            print("\n暂无待管理员确认的报表")
    else:
        print("\n该月份暂无报表")
    
    input("\n按回车键继续...")

def view_all_reports():
    clear_screen()
    print_header("全部月度报表")
    
    year = int(get_input("年份: "))
    month = int(get_input("月份: "))
    
    service = ReportService()
    user_service = UserService()
    
    users = user_service.get_all_users()
    user_map = {u.id: u.name for u in users}
    
    reports = service.get_all_reports_by_month(year, month)
    
    if reports:
        data = []
        for report in reports:
            data.append([
                report.id,
                user_map.get(report.user_id, "未知"),
                report.total_work_days,
                f"{report.total_work_hours:.1f}",
                f"{report.total_overtime_hours:.1f}",
                f"¥{report.total_allowance:.2f}",
                f"¥{report.total_salary:.2f}",
                "通过" if report.mentor_confirmed else "待审",
                "通过" if report.admin_confirmed else "-",
                report.status
            ])
        
        headers = ["ID", "实习生", "天数", "工时(h)", "加班(h)", "补贴", "总工资", "导师", "管理员", "状态"]
        print(tabulate(data, headers=headers, tablefmt="grid"))
    else:
        print("\n该月份暂无报表")
    
    input("\n按回车键继续...")

def main():
    initialize_system()
    
    while True:
        clear_screen()
        print_header("实习生考勤管理系统")
        print("\n1. 用户登录")
        print("0. 退出系统")
        
        choice = get_input("\n请选择: ")
        
        if choice == '1':
            if login():
                if current_user.role == 'intern':
                    show_intern_menu()
                elif current_user.role == 'mentor':
                    show_mentor_menu()
                elif current_user.role == 'admin':
                    show_admin_menu()
        elif choice == '0':
            print("\n感谢使用，再见！")
            break
        else:
            print("无效的选择！")
            input("\n按回车键继续...")

if __name__ == '__main__':
    main()
