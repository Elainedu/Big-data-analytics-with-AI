from pathlib import Path

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


LOCAL_MODEL_PATH = Path(__file__).resolve().parent / "my-best-model"
REMOTE_MODEL_ID = "clhuang/albert-sentiment"
model = None
tokenizer = None


def _load_model_and_tokenizer():
    if LOCAL_MODEL_PATH.exists():
        try:
            model = AutoModelForSequenceClassification.from_pretrained(str(LOCAL_MODEL_PATH))
            tokenizer = AutoTokenizer.from_pretrained(str(LOCAL_MODEL_PATH))
            print("Loaded sentiment model from local path: {}".format(LOCAL_MODEL_PATH))
            return model, tokenizer
        except Exception as exc:
            print("Local sentiment model load failed, fallback to HuggingFace: {}".format(exc))

    model = AutoModelForSequenceClassification.from_pretrained(REMOTE_MODEL_ID)
    tokenizer = AutoTokenizer.from_pretrained(REMOTE_MODEL_ID)
    print("Loaded sentiment model from HuggingFace: {}".format(REMOTE_MODEL_ID))
    return model, tokenizer


def _get_model_and_tokenizer():
    global model
    global tokenizer
    if model is None or tokenizer is None:
        model, tokenizer = _load_model_and_tokenizer()
    return model, tokenizer


def home(request):
    return render(request, "app_sentiment_bert/home.html")


@csrf_exempt
def api_get_sentiment(request):
    input_text = request.POST.get("input_text", "")
    sentiment_prob = get_sentiment_proba(input_text)
    return JsonResponse(sentiment_prob)


def get_sentiment_proba(text):
    loaded_model, loaded_tokenizer = _get_model_and_tokenizer()

    max_length = 200
    inputs = loaded_tokenizer(
        text,
        padding=True,
        truncation=True,
        max_length=max_length,
        return_tensors="pt",
    )
    with torch.no_grad():
        outputs = loaded_model(**inputs)
        probs = outputs.logits.softmax(dim=1).detach()

    return {
        "Negative": round(float(probs[0, 0]), 2),
        "Positive": round(float(probs[0, 1]), 2),
    }
