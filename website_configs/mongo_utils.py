"""
Shared MongoDB connection utilities for all apps.
All apps import get_collection() from here.
"""
from pymongo import MongoClient, ASCENDING
from django.conf import settings

_client = None


def get_client():
    global _client
    if _client is None:
        uri = getattr(settings, 'MONGODB_URI', 'mongodb://127.0.0.1:27017')
        _client = MongoClient(uri, serverSelectionTimeoutMS=3000)
    return _client


def get_db():
    db_name = getattr(settings, 'MONGODB_DB', 'website_news_analysis')
    return get_client()[db_name]


def get_collection(name):
    return get_db()[name]


# ---------- collection name constants ----------
COL_NEWS       = 'news_articles'   # main news data
COL_BERT       = 'news_bert'       # BERT recommendation dataset
COL_TOP_KW     = 'top_keywords'    # pre-aggregated top keywords by category
COL_TOP_NER    = 'top_ner'         # top keywords by NER type + category
COL_TOP_PERSON = 'top_persons'     # top persons by category
COL_TOP_WORK   = 'top_works'       # top works of art by category
COL_YESTERDAY  = 'top_yesterday'   # yesterday hot (type: person | work)
COL_NETFLIX    = 'netflix_kv'      # key-value stream metadata
COL_NEWS_SENTI = 'news_senti'      # news with real sentiment scores (for sentiment/correlation apps)
