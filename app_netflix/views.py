import json

from django.shortcuts import render

from website_configs.mongo_utils import get_collection, COL_NETFLIX


def home(request):
    col  = get_collection(COL_NETFLIX)
    docs = list(col.find({}, {'_id': 0}))
    context = {}
    for doc in docs:
        key = doc.get('name', '')
        val = doc.get('value')
        context[key] = json.dumps(val, ensure_ascii=False)
    return render(request, 'app_netflix/home.html', context)


print("app_netflix loaded (MongoDB)")
