import re

MONTH_NAMES = {
    1: "January", 2: "February", 3: "March", 4: "April",
    5: "May", 6: "June", 7: "July", 8: "August",
    9: "September", 10: "October", 11: "November", 12: "December"
}

MONTH_CN = {
    "一月": 1, "二月": 2, "三月": 3, "四月": 4,
    "五月": 5, "六月": 6, "七月": 7, "八月": 8,
    "九月": 9, "十月": 10, "十一月": 11, "十二月": 12
}

def format_date(date_str):
    """将日期转换为PRD要求的英文格式"""
    if not date_str:
        return ""

    date_str = str(date_str).strip()

    # 年月日格式
    result = _parse_ymd(date_str)
    if result:
        return result

    # 年月格式
    result = _parse_ym(date_str)
    if result:
        return result

    # 仅月份
    result = _parse_month(date_str)
    if result:
        return result

    # 仅年份
    result = _parse_year(date_str)
    if result:
        return result

    return date_str

def _parse_ymd(date_str):
    """解析年月日格式"""
    patterns = [
        r'(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})[日]?',
        r'(\d{1,2})[-/](\d{1,2})[-/](\d{4})',
    ]
    for pattern in patterns:
        match = re.search(pattern, date_str)
        if match:
            groups = match.groups()
            if len(groups[0]) == 4:
                year, month, day = int(groups[0]), int(groups[1]), int(groups[2])
            else:
                month, day, year = int(groups[0]), int(groups[1]), int(groups[2])
            return f"{MONTH_NAMES[month]} {day}, {year}"
    return None

def _parse_ym(date_str):
    """解析年月格式"""
    patterns = [
        r'(\d{4})[-/年](\d{1,2})[月]?$',
        r'(\d{1,2})[-/](\d{4})$',
    ]
    for pattern in patterns:
        match = re.search(pattern, date_str)
        if match:
            groups = match.groups()
            if len(groups[0]) == 4:
                year, month = int(groups[0]), int(groups[1])
            else:
                month, year = int(groups[0]), int(groups[1])
            return f"{MONTH_NAMES[month]}, {year}"
    return None

def _parse_month(date_str):
    """解析仅月份格式"""
    match = re.search(r'^(\d{1,2})[月]?$', date_str)
    if match:
        month = int(match.group(1))
        if 1 <= month <= 12:
            return MONTH_NAMES[month]
    for cn, num in MONTH_CN.items():
        if cn in date_str:
            return MONTH_NAMES[num]
    return None

def _parse_year(date_str):
    """解析仅年份格式"""
    match = re.search(r'^(\d{4})[年]?$', date_str)
    if match:
        return match.group(1)
    return None
