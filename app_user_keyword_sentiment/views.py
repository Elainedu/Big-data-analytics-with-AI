import re
from collections import defaultdict
from datetime import datetime, timedelta

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from website_configs.mongo_utils import get_collection, COL_NEWS_SENTI as COL_NEWS


def home(request):
    return render(request, 'app_user_keyword_sentiment/home.html')


@csrf_exempt
def api_get_userkey_sentiment(request):
    userkey  = request.POST.get('userkey', '')
    cate     = request.POST.get('cate', '全部')
    cond     = request.POST.get('cond', 'or')
    weeks    = int(request.POST.get('weeks', 2))
    keywords = userkey.split()

    col  = get_collection(COL_NEWS)
    docs = _query_fulltext(col, keywords, cond, cate, weeks)

    sentiCount = _article_sentiment(docs)
    freq_type  = 'D' if weeks <= 4 else 'W'
    data_pos   = _sentiment_timeseries(docs, 'pos', freq_type)
    data_neg   = _sentiment_timeseries(docs, 'neg', freq_type)

    return JsonResponse({'sentiCount': sentiCount, 'data_pos': data_pos, 'data_neg': data_neg})


def _date_range(col, weeks):
    latest = col.find_one(sort=[('date', -1)])
    if not latest:
        return None, None
    end_date   = latest['date']
    start_date = (datetime.strptime(end_date, '%Y-%m-%d') - timedelta(weeks=weeks)).strftime('%Y-%m-%d')
    return start_date, end_date


def _query_fulltext(col, keywords, cond, cate, weeks):
    start_date, end_date = _date_range(col, weeks)
    if not start_date:
        return []

    query = {'date': {'$gte': start_date, '$lte': end_date}}
    if cate != '全部':
        query['category'] = cate

    if keywords:
        if cond == 'and':
            query['$and'] = [{'content': {'$regex': re.escape(kw)}} for kw in keywords]
        else:
            pattern = '|'.join(re.escape(kw) for kw in keywords)
            query['content'] = {'$regex': pattern}

    return list(col.find(query, {'_id': 0, 'date': 1, 'sentiment': 1}))


def _article_sentiment(docs):
    counts = {'Positive': 0, 'Negative': 0, 'Neutral': 0}
    for doc in docs:
        s = float(doc.get('sentiment', 0.5))
        if s >= 0.6:
            counts['Positive'] += 1
        elif s <= 0.4:
            counts['Negative'] += 1
        else:
            counts['Neutral'] += 1
    return counts


def _sentiment_timeseries(docs, kind, freq_type):
    if kind == 'pos':
        test = lambda s: s >= 0.6
    else:
        test = lambda s: s <= 0.4

    if freq_type == 'D':
        bucket = lambda d: d
    else:
        # weekly bucket: round down to Monday
        def bucket(d):
            dt = datetime.strptime(d, '%Y-%m-%d')
            return (dt - timedelta(days=dt.weekday())).strftime('%Y-%m-%d')

    counts = defaultdict(int)
    for doc in docs:
        s = float(doc.get('sentiment', 0.5))
        if test(s):
            counts[bucket(doc['date'])] += 1

    return [{'x': d, 'y': c} for d, c in sorted(counts.items())]


print("app_user_keyword_sentiment loaded (MongoDB)")
