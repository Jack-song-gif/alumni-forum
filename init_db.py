"""初始化数据库并填充示例数据"""
from datetime import datetime
from app import create_app, db
from models import User, Post, Comment, Message, Category


def init_db():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()

        # 创建分类
        categories = [
            Category(name='general', description='综合讨论', icon='fas fa-comments'),
            Category(name='campus', description='校园回忆', icon='fas fa-university'),
            Category(name='career', description='职业发展', icon='fas fa-briefcase'),
            Category(name='tech', description='技术交流', icon='fas fa-code'),
            Category(name='life', description='生活分享', icon='fas fa-coffee'),
            Category(name='help', description='求助问答', icon='fas fa-question-circle'),
            Category(name='event', description='活动聚会', icon='fas fa-calendar'),
        ]
        db.session.add_all(categories)

        # 创建示例用户
        users = []
        sample_users = [
            {'username': 'admin', 'email': 'admin@alumni.com', 'real_name': '管理员',
             'major': '计算机科学', 'graduation_year': 2020, 'company': '阿里巴巴',
             'location': '杭州', 'bio': '校友论坛管理员，热爱技术'},
            {'username': 'zhangsan', 'email': 'zhang@alumni.com', 'real_name': '张三',
             'major': '软件工程', 'graduation_year': 2019, 'company': '腾讯',
             'location': '深圳', 'bio': '全栈工程师，喜欢摄影和旅行'},
            {'username': 'lisi', 'email': 'li@alumni.com', 'real_name': '李四',
             'major': '数据科学', 'graduation_year': 2021, 'company': '字节跳动',
             'location': '北京', 'bio': '数据科学家，专注于机器学习'},
            {'username': 'wangwu', 'email': 'wang@alumni.com', 'real_name': '王五',
             'major': '电子工程', 'graduation_year': 2018, 'company': '华为',
             'location': '上海', 'bio': '硬件工程师，爱好跑步和读书'},
            {'username': 'zhaoliu', 'email': 'zhao@alumni.com', 'real_name': '赵六',
             'major': '金融学', 'graduation_year': 2020, 'company': '中金公司',
             'location': '北京', 'bio': '金融分析师，关注投资和创业'},
            {'username': 'sunqi', 'email': 'sun@alumni.com', 'real_name': '孙七',
             'major': '机械工程', 'graduation_year': 2017, 'company': '大疆创新',
             'location': '深圳', 'bio': '机器人工程师，热爱创新'},
        ]

        for u in sample_users:
            user = User(**u)
            user.set_password('123456')
            db.session.add(user)
            users.append(user)

        db.session.flush()

        # 创建帖子
        sample_posts = [
            {'title': '欢迎加入校友论坛！', 'content': '大家好！欢迎来到校友论坛。\n\n这里是我们校友交流的平台，你可以在这里：\n\n1. 分享你的工作和生活\n2. 寻找同行业的校友\n3. 发布技术讨论\n4. 组织线下活动\n\n希望大家在这里找到志同道合的朋友，共同进步！',
             'category': 'general', 'author': users[0]},
            {'title': '腾讯面试经验分享', 'content': '分享一下我在腾讯面试的经验，希望对学弟学妹们有帮助。\n\n面试流程：\n1. 笔试：算法题 + 系统设计\n2. 一面：基础知识考察\n3. 二面：项目经验 + 技术深度\n4. HR面：职业规划\n\n建议：\n- 扎实掌握数据结构\n- 多做项目积累经验\n- 面试前刷LeetCode\n\n有问题可以私信我，祝大家都能拿到心仪的offer！',
             'category': 'career', 'author': users[1]},
            {'title': 'Python机器学习入门指南', 'content': '最近整理了一份Python机器学习的入门路线，分享给大家：\n\n基础：\n- NumPy: 数值计算\n- Pandas: 数据处理\n- Matplotlib: 数据可视化\n\n进阶：\n- Scikit-learn: 经典机器学习库\n- PyTorch: 深度学习框架\n- TensorFlow: 另一个深度学习框架\n\n推荐资源：\n- 《Python机器学习》\n- Andrew Ng的Coursera课程\n- Kaggle竞赛实践\n\n欢迎讨论交流！',
             'category': 'tech', 'author': users[2]},
            {'title': '还记得校园的那棵老梧桐树吗？', 'content': '最近路过母校，看到那棵老梧桐树还在，想起了很多美好的时光。\n\n想起大一刚入学时的紧张和兴奋\n想起图书馆里通宵备考的日子\n想起食堂里五块钱的盖浇饭\n想起操场上跑步时遇到的晚霞\n\n时光飞逝，但那些记忆永远都在。\n\n大家有什么校园回忆想分享的，欢迎留言！',
             'category': 'campus', 'author': users[3]},
            {'title': '深圳校友周末徒步活动召集', 'content': '各位深圳的校友们好！\n\n计划本周六组织一次梧桐山徒步活动，欢迎大家参加！\n\n时间：本周六早上8:00\n地点：梧桐山北门入口\n路线：北门 - 凤凰径 - 大梧桐顶\n难度：中等，约4小时\n\n需要：\n- 运动鞋\n- 水和零食\n- 防晒用品\n\n名额有限，想参加的请在评论区留言或私信我！',
             'category': 'event', 'author': users[1]},
            {'title': '关于投资的一些思考', 'content': '工作几年后，对投资有了一些新的认识：\n\n1. 分散投资很重要，不要把鸡蛋放在一个篮子里\n2. 长期投资比短期投机更靠谱\n3. 学习财务知识是必要的基础\n4. 不要盲目跟风，要有自己的判断\n5. 保持学习和开放的心态\n\n这些是我个人的经验总结，不构成投资建议。大家有什么好的投资理念也可以分享交流。',
             'category': 'life', 'author': users[4]},
        ]

        for p in sample_posts:
            author = p.pop('author')
            post = Post(
                title=p['title'],
                content=p['content'],
                category=p['category'],
                author_id=author.id,
                view_count=10 + (author.id * 5)
            )
            db.session.add(post)

        db.session.flush()

        # 创建评论
        posts = Post.query.all()
        sample_comments = [
            (posts[0], users[1], '感谢管理员！论坛做得很好'),
            (posts[0], users[2], '期待更多校友加入'),
            (posts[1], users[2], '太有用了，谢谢分享！'),
            (posts[1], users[3], '请问一面主要问什么技术？'),
            (posts[2], users[0], '很全面的指南，收藏了'),
            (posts[2], users[4], 'Kaggle确实是练手的好地方'),
            (posts[3], users[1], '好怀念那段时光'),
            (posts[3], users[2], '食堂的饭确实好吃'),
            (posts[4], users[5], '我报名参加！'),
            (posts[5], users[3], '说得很有道理'),
        ]

        for post, user, content in sample_comments:
            comment = Comment(
                content=content,
                author_id=user.id,
                post_id=post.id
            )
            db.session.add(comment)

        # 创建好友关系
        users[0].add_friend(users[1])
        users[0].add_friend(users[2])
        users[1].add_friend(users[3])
        users[2].add_friend(users[4])

        # 创建关注关系
        users[0].follow(users[1])
        users[0].follow(users[2])
        users[1].follow(users[0])
        users[2].follow(users[0])
        users[2].follow(users[1])

        # 创建私信
        msg1 = Message(sender_id=users[0].id, receiver_id=users[1].id,
                       content='你好张三，欢迎加入校友论坛！')
        msg2 = Message(sender_id=users[1].id, receiver_id=users[0].id,
                       content='谢谢管理员！论坛体验很好')
        db.session.add_all([msg1, msg2])

        db.session.commit()
        print("数据库初始化完成！")
        print("示例账号: admin/123456, zhangsan/123456")


if __name__ == '__main__':
    init_db()
