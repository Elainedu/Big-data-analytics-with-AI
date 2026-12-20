import re
from collections import Counter
from datetime import datetime, timedelta

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from website_configs.mongo_utils import get_collection, COL_NEWS


def home(request):
    return render(request, 'app_user_keyword_association/home.html')


@csrf_exempt
def api_get_userkey_associate(request):
    userkey  = request.POST.get('userkey', '')
    cate     = request.POST.get('cate', '全部')
    cond     = request.POST.get('cond', 'or')
    weeks    = int(request.POST.get('weeks', 2))
    keywords = userkey.split()

    col  = get_collection(COL_NEWS)
    docs = _query_fulltext(col, keywords, cond, cate, weeks)

    if docs:
        newslinks      = _get_newslinks(docs, k=25)
        related_words, clouddata = _get_related_words(docs)
        same_paragraph = _get_same_paragraphs(docs, keywords, cond, k=30)
    else:
        newslinks = related_words = same_paragraph = clouddata = []

    return JsonResponse({
        'newslinks':      newslinks,
        'related_words':  [f'{w} ({f})' for w, f in related_words],
        'same_paragraph': same_paragraph,
        'clouddata':      clouddata,
    })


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

    return list(col.find(query, {'_id': 0, 'category': 1, 'title': 1,
                                  'link': 1, 'photo_link': 1,
                                  'content': 1, 'top_key_freq': 1}))


def _get_newslinks(docs, k=25):
    items = []
    for doc in docs[:k]:
        items.append({
            'category':  doc.get('category', ''),
            'title':     doc.get('title', ''),
            'link':      doc.get('link', ''),
            'photo_link': doc.get('photo_link', '') or '',
        })
    return items


def _get_related_words(docs):
    counter = Counter()
    for doc in docs:
        for w, f in (doc.get('top_key_freq') or []):
            counter[w] += f
    wf_pairs = counter.most_common(20)
    if not wf_pairs:
        return [], []
    min_ = wf_pairs[-1][1]
    max_ = wf_pairs[0][1]
    rng  = max_ - min_ if max_ != min_ else 1
    clouddata = [{'text': w, 'size': int(20 + (f - min_) / rng * 100)}
                 for w, f in wf_pairs]
    return wf_pairs, clouddata


def _get_same_paragraphs(docs, keywords, cond, k=30):
    results = []
    for doc in docs:
        content = doc.get('content', '')
        for para in content.split('。'):
            if not para.strip():
                continue
            para_dot = para + '。'
            if cond == 'and' and all(re.search(kw, para_dot) for kw in keywords):
                results.append(para_dot)
            elif cond == 'or' and any(re.search(kw, para_dot) for kw in keywords):
                results.append(para_dot)
            if len(results) >= k:
                return results
    return results


print("app_user_keyword_association loaded (MongoDB)")
