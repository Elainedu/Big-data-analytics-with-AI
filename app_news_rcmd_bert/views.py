import re
import random
from datetime import datetime, timedelta
from operator import itemgetter

import numpy as np
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from website_configs.mongo_utils import get_collection, COL_BERT

# similarity matrix is a file asset, load once at startup
_sim_matrix  = np.load('app_news_rcmd_bert/dataset/news_sim_martrix.npy')
_docs_cache  = None   # list of docs in index order
_id2idx      = {}     # item_id → matrix row index


def _ensure_cache():
    global _docs_cache, _id2idx
    if _docs_cache is not None:
        return
    col = get_collection(COL_BERT)
    _docs_cache = list(col.find({}, {'_id': 0}))
    _id2idx = {doc['item_id']: i for i, doc in enumerate(_docs_cache)}


def home(request):
    return render(request, 'app_news_rcmd_bert/home.html')


@csrf_exempt
def api_query_keyword_cate_news(request):
    cate          = request.POST.get('category', '')
    user_keywords = request.POST.get('input_keywords', '').split()

    _ensure_cache()
    col = get_collection(COL_BERT)

    # latest date in collection
    latest = col.find_one(sort=[('date', -1)])
    if not latest:
        return JsonResponse({'latest_news': []})

    end_date   = latest['date']
    start_date = (datetime.strptime(end_date, '%Y-%m-%d') - timedelta(days=1)).strftime('%Y-%m-%d')

    query = {'date': {'$gte': start_date, '$lte': end_date}}
    if cate:
        query['category'] = cate
    if user_keywords:
        query['$and'] = [{'content': {'$regex': re.escape(kw)}} for kw in user_keywords]

    docs = list(col.find(query, {'_id': 0}))

    sample = random.sample(docs, min(4, len(docs))) if len(docs) >= 4 else docs[-4:]

    return JsonResponse({'latest_news': [_fmt(d) for d in sample]})


@csrf_exempt
def api_news_content(request):
    item_id = request.POST.get('item_id', '')
    _ensure_cache()
    col = get_collection(COL_BERT)
    doc = col.find_one({'item_id': item_id}, {'_id': 0})
    if not doc:
        return JsonResponse({'news_content': {}, 'related_news': []})
    related = _similar(item_id)
    return JsonResponse({'news_content': _fmt(doc), 'related_news': related})


@csrf_exempt
def api_save_comment(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'fail'}, status=400)
    item_id = request.POST.get('item_id', '')
    comment = request.POST.get('comment', '')
    col = get_collection(COL_BERT)
    col.update_one({'item_id': item_id}, {'$set': {'news_comment': comment}})
    return JsonResponse({'status': 'success', 'item_id': item_id, 'comment': comment})


def _fmt(doc):
    return {
        'item_id':      doc.get('item_id', ''),
        'category':     doc.get('category', ''),
        'title':        doc.get('title', ''),
        'content':      doc.get('content', ''),
        'link':         doc.get('link', ''),
        'date':         doc.get('date', ''),
        'photo_link':   doc.get('photo_link', '') or '',
        'comment':      doc.get('news_comment', '') or '',
    }


def _similar(item_id, topk=2):
    _ensure_cache()
    idx = _id2idx.get(item_id)
    if idx is None:
        return []
    row = _sim_matrix[idx]
    similar = sorted(enumerate(row), key=itemgetter(1), reverse=True)[1:topk + 1]
    results = []
    for sim_idx, score in similar:
        doc = _docs_cache[sim_idx]
        results.append({**_fmt(doc), 'score': round(float(score), 2)})
    return results


print("app_news_rcmd_bert loaded (MongoDB)")
