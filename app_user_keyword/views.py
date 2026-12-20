import re
from collections import defaultdict
from datetime import datetime, timedelta

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from website_configs.mongo_utils import get_collection, COL_NEWS

NEWS_CATEGORIES = ['電影新聞', '影集新聞', '電影影評', '電影專題', '全部']


def home(request):
    return render(request, 'app_user_keyword/home.html')


@csrf_exempt
def api_get_top_userkey(request):
    userkey  = request.POST.get('userkey', '')
    cate     = request.POST.get('cate', '全部')
    cond     = request.POST.get('cond', 'or')
    weeks    = int(request.POST.get('weeks', 4))
    keywords = userkey.split()

    col  = get_collection(COL_NEWS)
    docs = _query_news(col, keywords, cond, cate, weeks)

    key_occurrence_cat, key_freq_cat = _count_keyword(docs, keywords)
    key_time_freq = _time_series(docs)

    return JsonResponse({
        'key_occurrence_cat': key_occurrence_cat,
        'key_freq_cat':       key_freq_cat,
        'key_time_freq':      key_time_freq,
    })


def _date_range(col, weeks):
    latest = col.find_one(sort=[('date', -1)])
    if not latest:
        return None, None
    end_date   = latest['date']
    start_date = (datetime.strptime(end_date, '%Y-%m-%d') - timedelta(weeks=weeks)).strftime('%Y-%m-%d')
    return start_date, end_date


def _query_news(col, keywords, cond, cate, weeks):
    start_date, end_date = _date_range(col, weeks)
    if not start_date:
        return []

    query = {'date': {'$gte': start_date, '$lte': end_date}}
    if cate != '全部':
        query['category'] = cate

    # Search in content (supports both Chinese and English keywords)
    if keywords:
        if cond == 'and':
            query['$and'] = [{'content': {'$regex': re.escape(kw)}} for kw in keywords]
        else:
            pattern = '|'.join(re.escape(kw) for kw in keywords)
            query['content'] = {'$regex': pattern}

    return list(col.find(query, {'_id': 0, 'date': 1, 'category': 1, 'tokens_v2': 1, 'content': 1}))


def _count_keyword(docs, keywords):
    occurrence = {c: 0 for c in NEWS_CATEGORIES}
    freq       = {c: 0 for c in NEWS_CATEGORIES}

    for doc in docs:
        cate    = doc.get('category', '')
        content = doc.get('content', '')
        tokens  = doc.get('tokens_v2', [])

        if cate in occurrence:
            occurrence[cate] += 1
        occurrence['全部'] += 1

        # Count keyword appearances in content
        kw_count = sum(content.count(kw) for kw in keywords)
        if cate in freq:
            freq[cate] += kw_count
        freq['全部'] += kw_count

    return occurrence, freq


def _time_series(docs):
    count_by_date = defaultdict(int)
    for doc in docs:
        count_by_date[doc['date']] += 1
    return [{'x': d, 'y': c} for d, c in sorted(count_by_date.items())]


print("app_user_keyword loaded (MongoDB)")
