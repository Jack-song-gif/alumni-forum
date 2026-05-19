#!/usr/bin/env python3
"""数据库迁移脚本 - 添加 is_admin 和 is_active 字段"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from models import User
from extensions import db

app = create_app()
with app.app_context():
    # 创建表
    db.create_all()
    
    # 添加新列
    try:
        db.session.execute(db.text('ALTER TABLE user ADD COLUMN is_admin BOOLEAN DEFAULT 0'))
        db.session.commit()
        print('Added is_admin column')
    except Exception as e:
        print(f'is_admin column: {e}')
    
    try:
        db.session.execute(db.text('ALTER TABLE user ADD COLUMN is_active BOOLEAN DEFAULT 1'))
        db.session.commit()
        print('Added is_active column')
    except Exception as e:
        print(f'is_active column: {e}')
    
    # 设置 admin 为管理员
    admin = User.query.filter_by(username='admin').first()
    if admin:
        admin.is_admin = True
        db.session.commit()
        print('Set admin as administrator')
    
    print('Migration complete!')
