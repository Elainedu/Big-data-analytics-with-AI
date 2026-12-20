from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from website_configs.mongo_utils import get_collection, COL_YESTERDAY


def home(request):
    return render(request, 'app_top_yesterday/home.html')


@csrf_exempt
def api_get_topYesterday(request):
    cate = request.POST.get('news_category', '全部')
    topk = int(request.POST.get('topk', 10))
    kind = request.POST.get('kind', 'work')   # 'person' or 'work'

    col = get_collection(COL_YESTERDAY)

    if cate == '全部':
        docs = list(col.find({'kind': kind}))
        merged = {}
        for doc in docs:
            for w, f in doc.get('pairs', []):
                merged[w] = merged.get(w, 0) + f
        wf_pairs = sorted(merged.items(), key=lambda x: -x[1])[:topk]
        wf_pairs = [[w, f] for w, f in wf_pairs]
    else:
        doc = col.find_one({'category': cate, 'kind': kind})
        wf_pairs = (doc['pairs'][:topk] if doc else [])

    words = [w for w, _ in wf_pairs]
    freqs = [f for _, f in wf_pairs]

    response = {
        'chart_data': {'category': cate, 'labels': words, 'values': freqs},
        'wf_pairs':   [[w, f] for w, f in wf_pairs],
    }
    return JsonResponse(response)


print("app_top_yesterday loaded (MongoDB)")
