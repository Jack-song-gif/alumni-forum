from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import (StringField, PasswordField, BooleanField, TextAreaField,
                     SelectField, IntegerField, SubmitField)
from wtforms.validators import (DataRequired, Email, EqualTo, Length,
                                Optional, NumberRange)


class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    remember_me = BooleanField('记住我')
    submit = SubmitField('登录')


class RegisterForm(FlaskForm):
    username = StringField('用户名', validators=[
        DataRequired(), Length(min=3, max=64, message='用户名需3-64个字符')])
    email = StringField('邮箱', validators=[
        DataRequired(), Email(message='请输入有效邮箱')])
    real_name = StringField('真实姓名', validators=[
        Optional(), Length(max=64)])
    graduation_year = IntegerField('毕业年份', validators=[
        Optional(), NumberRange(min=1950, max=2030)])
    major = StringField('专业', validators=[
        Optional(), Length(max=128)])
    password = PasswordField('密码', validators=[
        DataRequired(), Length(min=6, message='密码至少6个字符')])
    password2 = PasswordField('确认密码', validators=[
        DataRequired(), EqualTo('password', message='两次密码不一致')])
    submit = SubmitField('注册')


class PostForm(FlaskForm):
    title = StringField('标题', validators=[
        DataRequired(), Length(max=200, message='标题不超过200字')])
    category = SelectField('分类', choices=[
        ('general', '综合讨论'),
        ('campus', '校园回忆'),
        ('career', '职业发展'),
        ('tech', '技术交流'),
        ('life', '生活分享'),
        ('help', '求助问答'),
        ('event', '活动聚会'),
    ])
    content = TextAreaField('内容', validators=[
        DataRequired(), Length(min=10, message='内容至少10个字符')])
    submit = SubmitField('发布')


class CommentForm(FlaskForm):
    content = TextAreaField('评论', validators=[
        DataRequired(), Length(min=1, max=2000)])
    submit = SubmitField('发表评论')


class ProfileForm(FlaskForm):
    real_name = StringField('真实姓名', validators=[Optional(), Length(max=64)])
    bio = TextAreaField('个人简介', validators=[Optional(), Length(max=500)])
    location = StringField('所在城市', validators=[Optional(), Length(max=128)])
    company = StringField('工作单位', validators=[Optional(), Length(max=128)])
    graduation_year = IntegerField('毕业年份', validators=[
        Optional(), NumberRange(min=1950, max=2030)])
    major = StringField('专业', validators=[Optional(), Length(max=128)])
    avatar = FileField('头像', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], '只支持图片格式')])
    submit = SubmitField('保存')


class MessageForm(FlaskForm):
    content = TextAreaField('消息', validators=[
        DataRequired(), Length(min=1, max=5000)])
    submit = SubmitField('发送')


class SearchForm(FlaskForm):
    q = StringField('搜索', validators=[Optional()])
    search_type = SelectField('类型', choices=[
        ('all', '全部'),
        ('users', '校友'),
        ('posts', '帖子'),
    ])
    submit = SubmitField('搜索')
