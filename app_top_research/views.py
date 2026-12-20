import re

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from website_configs.mongo_utils import get_collection, COL_NEWS


def home(request):
    return render(request, 'app_top_research/home.html')


@csrf_exempt
def api_get_topResearch(request):
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'Use POST'}, status=405)

    keyword = request.POST.get('title_or_content', '').strip()
    if not keyword:
        return JsonResponse({'ok': False, 'error': '請輸入關鍵字'})

    pattern = re.escape(keyword)
    query   = {'$or': [
        {'title':   {'$regex': pattern}},
        {'content': {'$regex': pattern}},
    ]}
    col   = get_collection(COL_NEWS)
    total = col.count_documents(query)
    docs  = list(col.find(query, {'_id': 0, 'title': 1, 'content': 1,
                                   'summary': 1, 'sentiment': 1, 'link': 1}).limit(10))

    if not docs:
        return JsonResponse({'ok': False, 'error': f'找不到包含「{keyword}」的新聞'})

    results = []
    for doc in docs:
        content = doc.get('content', '')
        results.append({
            'title':     doc.get('title', ''),
            'content':   content[:300] + '...' if len(content) > 300 else content,
            'summary':   doc.get('summary', ''),
            'sentiment': str(doc.get('sentiment', '')),
            'link':      doc.get('link', ''),
        })

    return JsonResponse({'ok': True, 'results': results, 'total': total})


@csrf_exempt
def search_news(request):
    return api_get_topResearch(request)
