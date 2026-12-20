import re
from collections import defaultdict
from datetime import datetime, timedelta

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from scipy import stats

from website_configs.mongo_utils import get_collection, COL_NEWS_SENTI as COL_NEWS


def home(request):
    return render(request, 'app_correlation/home.html')


@csrf_exempt
def api_get_corr_data(request):
    userkey1 = request.POST.get('userkey1', '').split()
    userkey2 = request.POST.get('userkey2', '').split()
    weeks    = int(request.POST.get('weeks', 12))
    cond     = request.POST.get('cond', 'or')

    pearson_coef, p_value, a_xy, b_xy = _get_correlation(userkey1, userkey2, weeks, cond)

    return JsonResponse({
        'pearson_coef':   pearson_coef,
        'p_value':        p_value,
        'a_line_xy_data': a_xy,
        'b_line_xy_data': b_xy,
    })


def _date_range(col, weeks):
    latest = col.find_one(sort=[('date', -1)])
    if not latest:
        return None, None
    end_date   = latest['date']
    start_date = (datetime.strptime(end_date, '%Y-%m-%d') - timedelta(weeks=weeks)).strftime('%Y-%m-%d')
    earliest   = col.find_one(sort=[('date', 1)])
    if earliest:
        start_date = max(start_date, earliest['date'])
    return start_date, end_date


def _keyword_timeseries(col, keywords, cond, weeks):
    start_date, end_date = _date_range(col, weeks)
    if not start_date:
        return [], []

    query = {'date': {'$gte': start_date, '$lte': end_date}}
    if keywords:
        if cond == 'and':
            query['$and'] = [{'content': {'$regex': re.escape(kw)}} for kw in keywords]
        else:
            pattern = '|'.join(re.escape(kw) for kw in keywords)
            query['content'] = {'$regex': pattern}

    docs = list(col.find(query, {'_id': 0, 'date': 1}))

    # build full date axis
    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
    end_dt   = datetime.strptime(end_date,   '%Y-%m-%d')
    all_dates = []
    cur = start_dt
    while cur <= end_dt:
        all_dates.append(cur.strftime('%Y-%m-%d'))
        cur += timedelta(days=1)

    counts = defaultdict(int)
    for doc in docs:
        counts[doc['date']] += 1

    xy   = [{'x': d, 'y': counts[d]} for d in all_dates]
    yval = [counts[d] for d in all_dates]
    return xy, yval


def _get_correlation(keys1, keys2, weeks, cond):
    col = get_collection(COL_NEWS)
    a_xy, a_y = _keyword_timeseries(col, keys1, cond, weeks)
    b_xy, b_y = _keyword_timeseries(col, keys2, cond, weeks)

    try:
        pearson_coef, p_value = stats.pearsonr(a_y, b_y)
    except Exception:
        pearson_coef, p_value = 0.0, 1.0

    return round(float(pearson_coef), 3), round(float(p_value), 5), a_xy, b_xy


print("app_correlation loaded (MongoDB)")
