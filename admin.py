import os
from functools import wraps
from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, abort, current_app)
from flask_login import login_required, current_user
from extensions import db
from models import User, Post, Comment, Message, Category

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required(f):
    """管理员权限装饰器"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


# ==================== 仪表盘 ====================
@admin_bp.route('/')
@admin_required
def dashboard():
    total_users = User.query.count()
    total_posts = Post.query.count()
    total_comments = Comment.query.count()
    total_messages = Message.query.count()

    # 最近注册用户
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()
    # 最近帖子
    recent_posts = Post.query.order_by(Post.created_at.desc()).limit(10).all()
    # 今日数据
    from datetime import datetime, timedelta
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_users = User.query.filter(User.created_at >= today).count()
    today_posts = Post.query.filter(Post.created_at >= today).count()
    today_comments = Comment.query.filter(Comment.created_at >= today).count()

    # 分类统计
    category_stats = db.session.query(
        Category.name, db.func.count(Post.id)
    ).outerjoin(Post, Post.category == Category.name).group_by(Category.id).all()

    return render_template('admin/dashboard.html',
                           total_users=total_users,
                           total_posts=total_posts,
                           total_comments=total_comments,
                           total_messages=total_messages,
                           recent_users=recent_users,
                           recent_posts=recent_posts,
                           today_users=today_users,
                           today_posts=today_posts,
                           today_comments=today_comments,
                           category_stats=category_stats)


# ==================== 用户管理 ====================
@admin_bp.route('/users')
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '').strip()

    # 输入验证
    if len(q) > 200:
        flash('搜索词过长，请限制在 200 字符以内', 'warning')
        q = ''

    query = User.query
    if q:
        query = query.filter(
            db.or_(
                User.username.ilike(f'%{q}%'),
                User.real_name.ilike(f'%{q}%'),
                User.email.ilike(f'%{q}%')
            ))
    users = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False)
    return render_template('admin/users.html', users=users, q=q)


@admin_bp.route('/users/<int:user_id>/toggle_admin', methods=['POST'])
@admin_required
def toggle_admin(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('不能修改自己的管理员状态', 'warning')
        return redirect(url_for('admin.users'))
    user.is_admin = not user.is_admin
    db.session.commit()
    status = '授予' if user.is_admin else '撤销'
    flash(f'已{status} {user.username} 的管理员权限', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/ban', methods=['POST'])
@admin_required
def ban_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('不能封禁自己', 'warning')
        return redirect(url_for('admin.users'))
    user.is_active = not user.is_active
    db.session.commit()
    status = '封禁' if not user.is_active else '解封'
    flash(f'已{status}用户 {user.username}', 'info')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('不能删除自己', 'warning')
        return redirect(url_for('admin.users'))
    # 删除用户相关数据
    Post.query.filter_by(author_id=user.id).delete()
    Comment.query.filter_by(author_id=user.id).delete()
    Message.query.filter(
        (Message.sender_id == user.id) | (Message.receiver_id == user.id)
    ).delete()
    db.session.delete(user)
    db.session.commit()
    flash(f'已删除用户 {user.username} 及其所有数据', 'danger')
    return redirect(url_for('admin.users'))


# ==================== 帖子管理 ====================
@admin_bp.route('/posts')
@admin_required
def posts():
    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '').strip()
    category = request.args.get('category', '')

    # 输入验证
    if len(q) > 200:
        flash('搜索词过长，请限制在 200 字符以内', 'warning')
        q = ''

    query = Post.query
    if q:
        query = query.filter(
            db.or_(
                Post.title.ilike(f'%{q}%'),
                Post.content.ilike(f'%{q}%')
            ))
    if category:
        query = query.filter_by(category=category)
    posts = query.order_by(Post.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False)
    categories = Category.query.all()
    return render_template('admin/posts.html', posts=posts, q=q,
                           category=category, categories=categories)


@admin_bp.route('/posts/<int:post_id>/delete', methods=['POST'])
@admin_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    title = post.title
    Comment.query.filter_by(post_id=post.id).delete()
    db.session.delete(post)
    db.session.commit()
    flash(f'已删除帖子: {title}', 'danger')
    return redirect(url_for('admin.posts'))


@admin_bp.route('/posts/batch_delete', methods=['POST'])
@admin_required
def batch_delete_posts():
    post_ids = request.form.getlist('post_ids')
    deleted_count = 0
    if post_ids:
        for pid in post_ids:
            try:
                post = Post.query.get(int(pid))
                if post:
                    Comment.query.filter_by(post_id=post.id).delete()
                    db.session.delete(post)
                    deleted_count += 1
            except (ValueError, TypeError):
                continue
        db.session.commit()
        flash(f'已删除 {deleted_count} 篇帖子', 'danger')
    return redirect(url_for('admin.posts'))


# ==================== 评论管理 ====================
@admin_bp.route('/comments')
@admin_required
def comments():
    page = request.args.get('page', 1, type=int)
    comments = Comment.query.order_by(Comment.created_at.desc()).paginate(
        page=page, per_page=30, error_out=False)
    return render_template('admin/comments.html', comments=comments)


@admin_bp.route('/comments/<int:comment_id>/delete', methods=['POST'])
@admin_required
def delete_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    db.session.delete(comment)
    db.session.commit()
    flash('评论已删除', 'info')
    return redirect(url_for('admin.comments'))


@admin_bp.route('/comments/batch_delete', methods=['POST'])
@admin_required
def batch_delete_comments():
    comment_ids = request.form.getlist('comment_ids')
    deleted_count = 0
    if comment_ids:
        for cid in comment_ids:
            try:
                comment = Comment.query.get(int(cid))
                if comment:
                    db.session.delete(comment)
                    deleted_count += 1
            except (ValueError, TypeError):
                continue
        db.session.commit()
        flash(f'已删除 {deleted_count} 条评论', 'danger')
    return redirect(url_for('admin.comments'))


# ==================== 分类管理 ====================
@admin_bp.route('/categories')
@admin_required
def categories():
    categories = Category.query.all()
    # 统计每个分类的帖子数
    stats = {}
    for cat in categories:
        stats[cat.id] = Post.query.filter_by(category=cat.name).count()
    return render_template('admin/categories.html', categories=categories, stats=stats)


@admin_bp.route('/categories/add', methods=['POST'])
@admin_required
def add_category():
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    icon = request.form.get('icon', 'fas fa-folder').strip()
    if name:
        if Category.query.filter_by(name=name).first():
            flash('分类名称已存在', 'warning')
        else:
            cat = Category(name=name, description=description, icon=icon)
            db.session.add(cat)
            db.session.commit()
            flash(f'分类 "{name}" 已添加', 'success')
    else:
        flash('分类名称不能为空', 'danger')
    return redirect(url_for('admin.categories'))


@admin_bp.route('/categories/<int:cat_id>/edit', methods=['POST'])
@admin_required
def edit_category(cat_id):
    cat = Category.query.get_or_404(cat_id)
    cat.name = request.form.get('name', cat.name).strip()
    cat.description = request.form.get('description', cat.description).strip()
    cat.icon = request.form.get('icon', cat.icon).strip()
    db.session.commit()
    flash('分类已更新', 'success')
    return redirect(url_for('admin.categories'))


@admin_bp.route('/categories/<int:cat_id>/delete', methods=['POST'])
@admin_required
def delete_category(cat_id):
    cat = Category.query.get_or_404(cat_id)
    # 将该分类下的帖子改为综合讨论
    Post.query.filter_by(category=cat.name).update({'category': 'general'})
    db.session.delete(cat)
    db.session.commit()
    flash(f'分类 "{cat.name}" 已删除，相关帖子已移至综合讨论', 'info')
    return redirect(url_for('admin.categories'))


# ==================== 私信管理 ====================
@admin_bp.route('/messages')
@admin_required
def messages():
    page = request.args.get('page', 1, type=int)
    msgs = Message.query.order_by(Message.created_at.desc()).paginate(
        page=page, per_page=30, error_out=False)
    return render_template('admin/messages.html', messages=msgs)


@admin_bp.route('/messages/<int:msg_id>/delete', methods=['POST'])
@admin_required
def delete_message(msg_id):
    msg = Message.query.get_or_404(msg_id)
    db.session.delete(msg)
    db.session.commit()
    flash('消息已删除', 'info')
    return redirect(url_for('admin.messages'))


# ==================== 系统设置 ====================
@admin_bp.route('/settings', methods=['GET', 'POST'])
@admin_required
def settings():
    if request.method == 'POST':
        site_name = request.form.get('site_name', '校友论坛')
        site_desc = request.form.get('site_desc', '')
        announcement = request.form.get('announcement', '')
        allow_register = request.form.get('allow_register') == 'on'
        # 保存到数据库（简化方案：写入文件）
        import json
        settings_data = {
            'site_name': site_name,
            'site_desc': site_desc,
            'announcement': announcement,
            'allow_register': allow_register,
        }
        settings_path = os.path.join(
            current_app.root_path, 'site_settings.json')
        with open(settings_path, 'w') as f:
            json.dump(settings_data, f, ensure_ascii=False, indent=2)
        flash('设置已保存', 'success')
        return redirect(url_for('admin.settings'))

    # 读取设置
    import json
    settings_path = os.path.join(current_app.root_path, 'site_settings.json')
    settings_data = {
        'site_name': '校友论坛',
        'site_desc': '连接校友，分享生活，共同成长',
        'announcement': '',
        'allow_register': True,
    }
    if os.path.exists(settings_path):
        with open(settings_path, 'r') as f:
            settings_data = json.load(f)
    return render_template('admin/settings.html', settings=settings_data)
