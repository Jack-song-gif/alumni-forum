import os
from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, abort, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from extensions import db
from models import User, Post, Comment, Message, Category
from forms import (LoginForm, RegisterForm, PostForm, CommentForm,
                   ProfileForm, MessageForm, SearchForm)


def register_routes(app):
    # ==================== 首页 ====================
    @app.route('/')
    def index():
        page = request.args.get('page', 1, type=int)
        posts = Post.query.order_by(Post.created_at.desc()).paginate(
            page=page, per_page=10, error_out=False)
        categories = Category.query.all()
        active_users = User.query.order_by(User.last_seen.desc()).limit(10).all()
        return render_template('index.html', posts=posts, categories=categories,
                               active_users=active_users)

    # ==================== 认证 ====================
    @app.route('/register', methods=['GET', 'POST'])
    def register():
        from flask_login import current_user as cu
        if cu.is_authenticated:
            return redirect(url_for('index'))
        form = RegisterForm()
        if form.validate_on_submit():
            # 检查用户名是否已存在
            existing_username = User.query.filter_by(username=form.username.data).first()
            if existing_username:
                flash('该用户名已被注册，请换一个用户名', 'danger')
                return render_template('register.html', form=form)
            # 检查邮箱是否已存在
            existing_email = User.query.filter_by(email=form.email.data).first()
            if existing_email:
                flash('该邮箱已被注册，请换一个邮箱', 'danger')
                return render_template('register.html', form=form)
            user = User(
                username=form.username.data,
                email=form.email.data,
                real_name=form.real_name.data,
                graduation_year=form.graduation_year.data,
                major=form.major.data
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash('注册成功，请登录！', 'success')
            return redirect(url_for('login'))
        return render_template('register.html', form=form)

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        from flask_login import current_user as cu
        if cu.is_authenticated:
            return redirect(url_for('index'))
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(username=form.username.data).first()
            if user is None or not user.check_password(form.password.data):
                flash('用户名或密码错误', 'danger')
                return redirect(url_for('login'))
            login_user(user, remember=form.remember_me.data)
            user.last_seen = datetime.utcnow()
            db.session.commit()
            next_page = request.args.get('next')
            # 防止 open redirect：只允许相对路径
            if next_page and not next_page.startswith('/'):
                next_page = None
            flash(f'欢迎回来，{user.username}！', 'success')
            return redirect(next_page or url_for('index'))
        return render_template('login.html', form=form)

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        flash('已退出登录', 'info')
        return redirect(url_for('index'))

    # ==================== 帖子 ====================
    @app.route('/post/new', methods=['GET', 'POST'])
    @login_required
    def create_post():
        form = PostForm()
        if form.validate_on_submit():
            post = Post(
                title=form.title.data,
                content=form.content.data,
                category=form.category.data,
                author_id=current_user.id
            )
            db.session.add(post)
            db.session.commit()
            flash('帖子发布成功！', 'success')
            return redirect(url_for('post_detail', post_id=post.id))
        return render_template('create_post.html', form=form)

    @app.route('/post/<int:post_id>')
    def post_detail(post_id):
        post = Post.query.get_or_404(post_id)
        post.view_count += 1
        db.session.commit()
        comments = post.comments.all()
        form = CommentForm()
        is_liked = False
        if current_user.is_authenticated:
            is_liked = current_user.liked_posts.filter(
                Post.id == post_id).count() > 0
        return render_template('post_detail.html', post=post, comments=comments,
                               form=form, is_liked=is_liked)

    @app.route('/post/<int:post_id>/comment', methods=['POST'])
    @login_required
    def add_comment(post_id):
        post = Post.query.get_or_404(post_id)
        form = CommentForm()
        if form.validate_on_submit():
            comment = Comment(
                content=form.content.data,
                author_id=current_user.id,
                post_id=post.id
            )
            db.session.add(comment)
            db.session.commit()
            flash('评论成功！', 'success')
        return redirect(url_for('post_detail', post_id=post_id))

    @app.route('/post/<int:post_id>/edit', methods=['GET', 'POST'])
    @login_required
    def edit_post(post_id):
        post = Post.query.get_or_404(post_id)
        if post.author_id != current_user.id:
            abort(403)
        form = PostForm(obj=post)
        if form.validate_on_submit():
            post.title = form.title.data
            post.content = form.content.data
            post.category = form.category.data
            db.session.commit()
            flash('帖子已更新', 'success')
            return redirect(url_for('post_detail', post_id=post.id))
        return render_template('create_post.html', form=form, edit=True)

    @app.route('/post/<int:post_id>/delete', methods=['POST'])
    @login_required
    def delete_post(post_id):
        post = Post.query.get_or_404(post_id)
        if post.author_id != current_user.id:
            abort(403)
        db.session.delete(post)
        db.session.commit()
        flash('帖子已删除', 'info')
        return redirect(url_for('index'))

    @app.route('/post/<int:post_id>/like', methods=['POST'])
    @login_required
    def like_post(post_id):
        post = Post.query.get_or_404(post_id)
        if current_user.liked_posts.filter(Post.id == post_id).count() > 0:
            current_user.liked_posts.remove(post)
            db.session.commit()
            return jsonify({'liked': False, 'count': post.like_count})
        else:
            current_user.liked_posts.append(post)
            db.session.commit()
            return jsonify({'liked': True, 'count': post.like_count})

    # ==================== 分类浏览 ====================
    @app.route('/category/<string:category_name>')
    def category_posts(category_name):
        page = request.args.get('page', 1, type=int)
        posts = Post.query.filter_by(category=category_name).order_by(
            Post.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
        return render_template('category.html', posts=posts, category_name=category_name)

    # ==================== 用户资料 ====================
    @app.route('/user/<username>')
    def user_profile(username):
        user = User.query.filter_by(username=username).first_or_404()
        page = request.args.get('page', 1, type=int)
        posts = user.posts.order_by(Post.created_at.desc()).paginate(
            page=page, per_page=10, error_out=False)
        is_friend = False
        is_following = False
        if current_user.is_authenticated and current_user.id != user.id:
            is_friend = current_user.is_friend(user)
            is_following = current_user.is_following(user)
        return render_template('profile.html', user=user, posts=posts,
                               is_friend=is_friend, is_following=is_following)

    @app.route('/profile/edit', methods=['GET', 'POST'])
    @login_required
    def edit_profile():
        form = ProfileForm(obj=current_user)
        if form.validate_on_submit():
            current_user.real_name = form.real_name.data
            current_user.bio = form.bio.data
            current_user.location = form.location.data
            current_user.company = form.company.data
            current_user.graduation_year = form.graduation_year.data
            current_user.major = form.major.data
            if form.avatar.data:
                file = form.avatar.data
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                current_user.avatar = filename
            db.session.commit()
            flash('资料已更新', 'success')
            return redirect(url_for('user_profile', username=current_user.username))
        return render_template('edit_profile.html', form=form)

    # ==================== 交友 ====================
    @app.route('/user/<username>/follow', methods=['POST'])
    @login_required
    def follow_user(username):
        user = User.query.filter_by(username=username).first_or_404()
        if user == current_user:
            flash('不能关注自己', 'warning')
            return redirect(url_for('user_profile', username=username))
        current_user.follow(user)
        db.session.commit()
        flash(f'已关注 {user.username}', 'success')
        return redirect(url_for('user_profile', username=username))

    @app.route('/user/<username>/unfollow', methods=['POST'])
    @login_required
    def unfollow_user(username):
        user = User.query.filter_by(username=username).first_or_404()
        current_user.unfollow(user)
        db.session.commit()
        flash(f'已取消关注 {user.username}', 'info')
        return redirect(url_for('user_profile', username=username))

    @app.route('/user/<username>/add_friend', methods=['POST'])
    @login_required
    def add_friend(username):
        user = User.query.filter_by(username=username).first_or_404()
        if user == current_user:
            flash('不能加自己为好友', 'warning')
            return redirect(url_for('user_profile', username=username))
        current_user.add_friend(user)
        db.session.commit()
        flash(f'已与 {user.username} 成为好友', 'success')
        return redirect(url_for('user_profile', username=username))

    @app.route('/user/<username>/remove_friend', methods=['POST'])
    @login_required
    def remove_friend(username):
        user = User.query.filter_by(username=username).first_or_404()
        current_user.remove_friend(user)
        db.session.commit()
        flash(f'已取消与 {user.username} 的好友关系', 'info')
        return redirect(url_for('user_profile', username=username))

    @app.route('/friends')
    @login_required
    def friends_list():
        friends = current_user.friends.all()
        following = current_user.following.all()
        followers = current_user.followers.all()
        return render_template('friends.html', friends=friends,
                               following=following, followers=followers)

    # ==================== 私信 ====================
    @app.route('/messages')
    @login_required
    def messages():
        page = request.args.get('page', 1, type=int)
        msgs = Message.query.filter(
            (Message.sender_id == current_user.id) |
            (Message.receiver_id == current_user.id)
        ).order_by(Message.created_at.desc()).paginate(
            page=page, per_page=20, error_out=False)
        Message.query.filter_by(receiver_id=current_user.id, is_read=False).update(
            {'is_read': True})
        db.session.commit()
        return render_template('messages.html', messages=msgs)

    @app.route('/message/<username>', methods=['GET', 'POST'])
    @login_required
    def send_message(username):
        user = User.query.filter_by(username=username).first_or_404()
        form = MessageForm()
        if form.validate_on_submit():
            msg = Message(
                sender_id=current_user.id,
                receiver_id=user.id,
                content=form.content.data
            )
            db.session.add(msg)
            db.session.commit()
            flash('消息已发送', 'success')
            return redirect(url_for('messages'))
        chat_history = Message.query.filter(
            ((Message.sender_id == current_user.id) & (Message.receiver_id == user.id)) |
            ((Message.sender_id == user.id) & (Message.receiver_id == current_user.id))
        ).order_by(Message.created_at.asc()).all()
        return render_template('chat.html', user=user, form=form,
                               chat_history=chat_history)

    # ==================== 搜索 ====================
    @app.route('/search')
    def search():
        form = SearchForm()
        users = []
        posts = []
        q = request.args.get('q', '').strip()
        search_type = request.args.get('type', 'all')

        # 输入验证：限制搜索词长度，防止过长输入
        if len(q) > 200:
            flash('搜索词过长，请限制在 200 字符以内', 'warning')
            return render_template('search.html', form=form, users=users,
                                   posts=posts, q='')

        # 验证搜索类型
        if search_type not in ('all', 'users', 'posts'):
            search_type = 'all'

        if q:
            form.q.data = q
            form.search_type.data = search_type
            if search_type in ('all', 'users'):
                users = User.query.filter(
                    db.or_(
                        User.username.ilike(f'%{q}%'),
                        User.real_name.ilike(f'%{q}%'),
                        User.major.ilike(f'%{q}%'),
                        User.company.ilike(f'%{q}%')
                    )).limit(50).all()
            if search_type in ('all', 'posts'):
                posts = Post.query.filter(
                    db.or_(
                        Post.title.ilike(f'%{q}%'),
                        Post.content.ilike(f'%{q}%')
                    )).order_by(Post.created_at.desc()).limit(50).all()
        return render_template('search.html', form=form, users=users,
                               posts=posts, q=q)

    # ==================== 发现校友 ====================
    @app.route('/discover')
    def discover():
        users = User.query.order_by(User.last_seen.desc()).limit(20).all()
        majors = db.session.query(User.major, db.func.count(User.id)).filter(
            User.major != None, User.major != '').group_by(User.major).all()
        return render_template('discover.html', users=users, majors=majors)

    # ==================== 错误处理 ====================
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('error.html', code=404, message='页面未找到'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('error.html', code=403, message='无权访问'), 403

    @app.errorhandler(500)
    def internal_error(e):
        return render_template('error.html', code=500, message='服务器内部错误'), 500
