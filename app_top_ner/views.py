from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from website_configs.mongo_utils import get_collection, COL_TOP_NER

ne_name_list = ['EVENT','FAC','GPE','LANGUAGE','LAW','LOC','NORP','ORG','PERSON','PRODUCT','WORK_OF_ART']
idx2nename   = {str(i): v for i, v in enumerate(ne_name_list)}

news_categories = ['電影新聞', '影集新聞', '電影影評', '電影專題', '全部']
idx2cate        = {str(i): v for i, v in enumerate(news_categories)}


def home(request):
    return render(request, 'app_top_ner/home.html')


@csrf_exempt
def api_get_ner_topword(request):
    cate      = idx2cate[request.POST.get('news_category', '4')]
    topk      = int(request.POST.get('topk', 10))
    ner_value = idx2nename[request.POST.get('ner_value', '8')]

    doc = get_collection(COL_TOP_NER).find_one({'ne_name': ner_value})
    if not doc:
        return JsonResponse({'data': []})

    by_cat = doc.get('by_category', {})
    if cate == '全部':
        # merge all categories
        merged = {}
        for cat_pairs in by_cat.values():
            for w, f in cat_pairs:
                merged[w] = merged.get(w, 0) + f
        wf_pairs = sorted(merged.items(), key=lambda x: -x[1])[:topk]
        wf_pairs = [[w, f] for w, f in wf_pairs]
        effective_cate = '全部'
    else:
        wf_pairs = by_cat.get(cate, [])[:topk]
        effective_cate = cate

    if not wf_pairs:
        return JsonResponse({'data': []})

    words = [w for w, _ in wf_pairs]
    freqs = [f for _, f in wf_pairs]

    min_ = wf_pairs[-1][1]
    max_ = wf_pairs[0][1]
    size_min, size_max = 10, 90
    rng  = max_ - min_ if max_ != min_ else len(wf_pairs)
    base = min_ - 1 if max_ == min_ else min_
    clouddata = [{'text': w, 'size': int(size_min + (f - base) / rng * (size_max - size_min))}
                 for w, f in wf_pairs]

    responseData = {
        'wf_pairs': wf_pairs,
        'data_barchart': {'category': effective_cate, 'labels': words, 'values': freqs},
        'data_cloud': clouddata,
    }
    return JsonResponse({'data': responseData})


print("app_top_ner loaded (MongoDB)")
