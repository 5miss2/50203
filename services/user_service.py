from models import User, SessionLocal
from datetime import datetime

class UserService:
    def __init__(self):
        self.session = SessionLocal()
    
    def create_user(self, username, password, name, role, department=None, mentor_id=None, hourly_wage=0):
        try:
            existing = self.session.query(User).filter(User.username == username).first()
            if existing:
                return None, f"用户名 {username} 已存在"
            
            user = User(
                username=username,
                password=password,
                name=name,
                role=role,
                department=department,
                mentor_id=mentor_id,
                hourly_wage=hourly_wage
            )
            self.session.add(user)
            self.session.commit()
            self.session.refresh(user)
            return user, "用户创建成功"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def authenticate(self, username, password):
        try:
            user = self.session.query(User).filter(
                User.username == username,
                User.password == password
            ).first()
            return user
        finally:
            self.session.close()
    
    def get_user_by_id(self, user_id):
        try:
            return self.session.query(User).filter(User.id == user_id).first()
        finally:
            self.session.close()
    
    def get_all_users(self):
        try:
            return self.session.query(User).all()
        finally:
            self.session.close()
    
    def get_users_by_role(self, role):
        try:
            return self.session.query(User).filter(User.role == role).all()
        finally:
            self.session.close()
    
    def get_interns_by_mentor(self, mentor_id):
        try:
            return self.session.query(User).filter(
                User.role == 'intern',
                User.mentor_id == mentor_id
            ).all()
        finally:
            self.session.close()
    
    def update_user(self, user_id, **kwargs):
        try:
            user = self.session.query(User).filter(User.id == user_id).first()
            if not user:
                return None, "用户不存在"
            
            for key, value in kwargs.items():
                if hasattr(user, key):
                    setattr(user, key, value)
            
            self.session.commit()
            self.session.refresh(user)
            return user, "更新成功"
        except Exception as e:
            self.session.rollback()
            return None, str(e)
        finally:
            self.session.close()
    
    def delete_user(self, user_id):
        try:
            user = self.session.query(User).filter(User.id == user_id).first()
            if not user:
                return False, "用户不存在"
            
            self.session.delete(user)
            self.session.commit()
            return True, "删除成功"
        except Exception as e:
            self.session.rollback()
            return False, str(e)
        finally:
            self.session.close()
    
    def close(self):
        self.session.close()
