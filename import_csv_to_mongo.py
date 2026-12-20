"""
One-time script: import all CSV data into MongoDB.
Run once from the project root:
    python import_csv_to_mongo.py

Requirements: pymongo, pandas  (conda env ai25)
"""
import ast
import os
import sys

import pandas as pd
from pymongo import MongoClient, ASCENDING

MONGO_URI = 'mongodb://127.0.0.1:27017'
DB_NAME   = 'website_news_analysis'

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db     = client[DB_NAME]

# ── helpers ────────────────────────────────────────────────────────────────
def safe_float(val, default=0.5):
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def safe_literal(val):
    """Parse a Python-repr string to a Python object; return val unchanged on failure."""
    if not isinstance(val, str):
        return val
    try:
        return ast.literal_eval(val)
    except Exception:
        return val


def read_pipe_csv(path):
    return pd.read_csv(path, sep='|', encoding='utf-8', on_bad_lines='skip')


def read_comma_csv(path):
    return pd.read_csv(path, sep=',', encoding='utf-8', on_bad_lines='skip')


def drop_and_insert(col_name, docs, indexes=None):
    col = db[col_name]
    col.drop()
    if docs:
        col.insert_many(docs)
    if indexes:
        for idx in indexes:
            col.create_index(idx)
    print(f'  [{col_name}] inserted {len(docs)} docs')


# ── 1. news_articles ────────────────────────────────────────────────────────
# Same data lives in multiple apps; use one canonical copy.
def import_news_articles():
    print('Importing news_articles ...')
    src = 'app_user_keyword/dataset/cna_news_preprocessed.csv'
    df  = read_pipe_csv(src)

    docs = []
    for _, row in df.iterrows():
        doc = {
            'item_id':      str(row.get('item_id', '')),
            'date':         str(row.get('date', '')),
            'category':     str(row.get('category', '')),
            'title':        str(row.get('title', '')),
            'content':      str(row.get('content', '')),
            'sentiment':    safe_float(row.get('sentiment', 0.5)),
            'summary':      str(row.get('summary', '')),
            'link':         str(row.get('link', '')),
            'photo_link':   str(row.get('photo_link', '')),
            # parse stored-as-string lists into real Python lists
            'tokens_v2':    safe_literal(row.get('tokens_v2', '[]')) or [],
            'top_key_freq': safe_literal(row.get('top_key_freq', '[]')) or [],
        }
        docs.append(doc)

    drop_and_insert('news_articles', docs, indexes=[
        [('date', ASCENDING)],
        [('category', ASCENDING)],
        [('date', ASCENDING), ('category', ASCENDING)],
    ])


# ── 2. news_bert ────────────────────────────────────────────────────────────
def import_news_bert():
    print('Importing news_bert ...')
    src = 'app_news_rcmd_bert/dataset/cna_news_200_preprocessed2.csv'
    df  = read_comma_csv(src)

    docs = []
    for _, row in df.iterrows():
        doc = {
            'item_id':      str(row.get('item_id', '')),
            'date':         str(row.get('date', '')),
            'category':     str(row.get('category', '')),
            'title':        str(row.get('title', '')),
            'content':      str(row.get('content', '')),
            'sentiment':    safe_float(row.get('sentiment', 0.5)),
            'summary':      str(row.get('summary', '')),
            'link':         str(row.get('link', '')),
            'photo_link':   str(row.get('photo_link', '')),
            'news_comment': str(row.get('comment', '')),
            'tokens_v2':    safe_literal(row.get('tokens_v2', '[]')) or [],
            'top_key_freq': safe_literal(row.get('top_key_freq', '[]')) or [],
        }
        docs.append(doc)

    drop_and_insert('news_bert', docs, indexes=[
        [('date', ASCENDING)],
        [('category', ASCENDING)],
    ])


# ── 3. top_keywords ─────────────────────────────────────────────────────────
def import_top_keywords():
    print('Importing top_keywords ...')
    src = 'app_top_keyword/dataset/cna_news_topkey_with_category_via_token_pos.csv'
    df  = read_comma_csv(src)

    docs = []
    for _, row in df.iterrows():
        pairs = safe_literal(row['top_keys'])  # list of (word, freq)
        docs.append({'category': str(row['category']),
                     'pairs': [[w, f] for w, f in pairs]})

    drop_and_insert('top_keywords', docs, indexes=[[('category', ASCENDING)]])


# ── 4. top_ner ──────────────────────────────────────────────────────────────
def import_top_ner():
    print('Importing top_ner ...')
    src = 'app_top_ner/dataset/news_topkey_by_ner_and_category.csv'
    df  = read_comma_csv(src)

    docs = []
    for _, row in df.iterrows():
        raw = safe_literal(row['top_keys'])   # list of (category, [(word,freq)...])
        by_cat = {}
        for cate, pairs in raw:
            by_cat[cate] = [[w, f] for w, f in pairs]
        docs.append({'ne_name': str(row['ne_name']), 'by_category': by_cat})

    drop_and_insert('top_ner', docs, indexes=[[('ne_name', ASCENDING)]])


# ── 5. top_persons ──────────────────────────────────────────────────────────
def import_top_persons():
    print('Importing top_persons ...')
    src = 'app_top_person/dataset/news_top_person_by_category_via_ner.csv'
    df  = read_comma_csv(src)

    docs = []
    for _, row in df.iterrows():
        pairs = safe_literal(row['top_keys'])
        docs.append({'category': str(row['category']),
                     'pairs': [[w, f] for w, f in pairs]})

    drop_and_insert('top_persons', docs, indexes=[[('category', ASCENDING)]])


# ── 6. top_works ────────────────────────────────────────────────────────────
def import_top_works():
    print('Importing top_works ...')
    src = 'app_top_person/dataset/news_hotWORK_OF_ART_by_category_via_ner.csv'
    df  = read_comma_csv(src)

    docs = []
    for _, row in df.iterrows():
        pairs = safe_literal(row['top_keys'])
        docs.append({'category': str(row['category']),
                     'pairs': [[w, f] for w, f in pairs]})

    drop_and_insert('top_works', docs, indexes=[[('category', ASCENDING)]])


# ── 7. top_yesterday ────────────────────────────────────────────────────────
def import_top_yesterday():
    print('Importing top_yesterday ...')
    for kind, src in [
        ('person', 'app_top_yesterday/dataset/popular-PERSON-yesterday.csv'),
        ('work',   'app_top_yesterday/dataset/popular-WORK_OF_ART-of-yesterday.csv'),
    ]:
        df = read_comma_csv(src)
        docs = []
        for _, row in df.iterrows():
            pairs = safe_literal(row['top_keys'])
            docs.append({'category': str(row['category']),
                         'kind': kind,
                         'pairs': [[w, f] for w, f in pairs]})
        col = db['top_yesterday']
        # don't drop here since we do two kinds
        for doc in docs:
            col.replace_one({'category': doc['category'], 'kind': doc['kind']},
                            doc, upsert=True)
    db['top_yesterday'].create_index([('category', ASCENDING), ('kind', ASCENDING)])
    print(f'  [top_yesterday] done')


# ── 8. netflix_kv ───────────────────────────────────────────────────────────
def import_netflix_kv():
    print('Importing netflix_kv ...')
    src = 'app_netflix/dataset/chen_shih_chung_data.csv'
    df  = read_comma_csv(src)

    docs = [{'name': str(row['name']), 'value': safe_literal(row['value'])}
            for _, row in df.iterrows()]

    drop_and_insert('netflix_kv', docs)


# ── main ────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print(f'Connected to {MONGO_URI} / {DB_NAME}')
    import_news_articles()
    import_news_bert()
    import_top_keywords()
    import_top_ner()
    import_top_persons()
    import_top_works()
    db['top_yesterday'].drop()   # clear before inserting both kinds
    import_top_yesterday()
    import_netflix_kv()
    print('\nAll done!')
