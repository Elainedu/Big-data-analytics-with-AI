from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from website_configs.mongo_utils import get_collection, COL_TOP_KW


def home(request):
    return render(request, 'app_top_keyword/home.html')


@csrf_exempt
def api_get_cate_topword(request):
    cate = request.POST.get('news_category')
    topk = int(request.POST.get('topk', 10))

    doc = get_collection(COL_TOP_KW).find_one({'category': cate})
    if not doc:
        return JsonResponse({'chart_data': {}, 'wf_pairs': []})

    wf_pairs = doc['pairs'][:topk]
    words  = [w for w, _ in wf_pairs]
    freqs  = [f for _, f in wf_pairs]

    response = {
        'chart_data': {'category': cate, 'labels': words, 'values': freqs},
        'wf_pairs':   [[w, f] for w, f in wf_pairs],
    }
    return JsonResponse(response)


print("app_top_keyword loaded (MongoDB)")
