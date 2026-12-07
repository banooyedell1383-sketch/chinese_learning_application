from django.core.management.base import BaseCommand

from vocabularies.models import VocabularyItem

ENGLISH = {
    "我": "I / me", "你": "you", "他": "he", "她": "she", "我们": "we",
    "好": "good", "是": "to be", "不": "not", "人": "person", "大": "big",
    "小": "small", "国": "country", "中国": "China", "中文": "Chinese",
    "学生": "student", "老师": "teacher", "朋友": "friend", "家": "home / family",
    "妈妈": "mother", "爸爸": "father", "哥哥": "older brother", "姐姐": "older sister",
    "弟弟": "younger brother", "妹妹": "younger sister", "儿子": "son", "女儿": "daughter",
    "一": "one", "二": "two", "三": "three", "四": "four", "五": "five",
    "六": "six", "七": "seven", "八": "eight", "九": "nine", "十": "ten",
    "水": "water", "茶": "tea", "饭": "meal / rice", "吃": "to eat", "喝": "to drink",
    "说": "to speak", "去": "to go", "来": "to come", "看": "to see", "听": "to listen",
    "学": "to study", "你好": "hello", "谢谢": "thank you", "再见": "goodbye",
    "手机": "mobile phone", "时间": "time", "工作": "work", "帮助": "help",
    "知道": "to know", "觉得": "to think / feel", "唱歌": "to sing", "跳舞": "to dance",
    "快乐": "happy", "便宜": "cheap", "咖啡": "coffee", "累": "tired", "生病": "to get sick",
    "习惯": "habit", "参加": "to participate", "健康": "health", "银行": "bank",
    "护照": "passport", "世界": "world", "相信": "to believe", "努力": "to make an effort",
    "简单": "simple", "迟到": "to be late", "选择": "to choose", "成绩": "grade / result",
    "打扫": "to clean", "经济": "economy", "发展": "development", "社会": "society",
    "责任": "responsibility", "经验": "experience", "意见": "opinion", "安排": "to arrange",
    "讨论": "to discuss", "保护": "to protect", "成功": "success", "计划": "plan",
    "浪费": "to waste", "安全": "safety", "趋势": "trend", "承担": "to undertake",
    "效率": "efficiency", "忽视": "to ignore", "谈判": "negotiation", "突破": "breakthrough",
    "印象": "impression", "承认": "to admit", "复杂": "complex", "准确": "accurate",
    "谨慎": "cautious", "斟酌": "to weigh carefully", "弊端": "drawback",
    "默契": "tacit understanding", "束缚": "to restrain", "淘汰": "to eliminate",
    "崭新": "brand new", "挑剔": "picky", "隐瞒": "to conceal", "挫折": "setback",
}


class Command(BaseCommand):
    help = "ترجمهی انگلیسی واژهها را تکمیل میکند (قابل اجرای مکرر)."

    def handle(self, *args, **options):
        updated = 0
        for word in VocabularyItem.objects.all():
            english = ENGLISH.get(word.hanzi, "")
            if english and word.english != english:
                word.english = english
                word.save(update_fields=["english"])
                updated += 1
        missing = VocabularyItem.objects.filter(english="").count()
        self.stdout.write(
            self.style.SUCCESS(
                f"{updated} ترجمه اضافه شد · {missing} واژه بدون ترجمه انگلیسی"
            )
        )
