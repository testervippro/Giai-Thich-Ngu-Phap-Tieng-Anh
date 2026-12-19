#!/usr/bin/env python3
"""Từ vựng TOEIC kiểu YouGlish: mỗi mục trong docs/toeic-vocabulary-index.md có tới N đoạn video
YouTube (bài hát khác nhau) phát đúng câu hát chứa từ đó. Trình phát: docs/assets/yg-player.js.

  1. Dò từ (kể cả dạng chia, form_rx của toeic_songs_corpus) trong kho lời LRCLIB đã tải sẵn.
  2. Mỗi mục chọn bài: ưu tiên bài đã có mốc thời gian + video, rồi ca sĩ phổ biến, bài phủ nhiều mục.
     Tải dần syncedLyrics (LRCLIB) + video YouTube cùng độ dài (song_grammar_yt), tối đa ROUNDS vòng.
  3. Ghi docs/assets/toeic-yg.json  {"s": [[videoId, tên bài, ca sĩ]], "w": {"<số mục>": [[i_bài, giây_bắt_đầu,
     giây_kết_thúc, dòng lời, vị_trí_đầu, vị_trí_cuối], ...]}}

    ~/Ielts-Reading/.venv-nlp/bin/python tools/toeic_youglish.py [--offline]   # --offline: chỉ dùng cache
"""
import gzip
import json
import multiprocessing
import pickle
import os
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import song_grammar_yt as SY  # noqa: E402
import toeic_songs_corpus as TC  # noqa: E402
import toeic_songs_lrclib as TL  # noqa: E402

ROOT = TL.ROOT
CORPUS = os.path.join(ROOT, "tools/data/lrclib_corpus.jsonl.gz")
OUT = os.path.join(ROOT, "docs/assets/toeic-yg.json")
N = 10          # số đoạn muốn phát
KEEP = 12       # lưu dư vài đoạn phòng video bị chặn nhúng
ROUNDS = 4
MAXHIT = 60     # số bài ứng viên tối đa mỗi mục (ưu tiên ca sĩ phổ biến)
BAD = re.compile(r"\b(fuck|shit|bitch|nigg|pussy|dick|cock|cunt|whore|slut|motherf|hoe|hoes|porn|sex|naked|"
                 r"kill (him|her|you)|cocaine|weed)", re.I)
SKIP_ART = re.compile(r"various|unknown|soundtrack|cast|karaoke|tribute|lullaby|kids|bedtime", re.I)


def load():
    songs = []
    for ln in gzip.open(CORPUS, "rt", encoding="utf-8"):
        d = json.loads(ln)
        if SKIP_ART.search(d["a"]):
            continue
        lines = [x.strip() for x in d["l"].splitlines()]
        songs.append((d["id"], d["t"], d["a"], lines))
    return songs


def tokens(s):
    return re.findall(r"[a-z']+", s.lower())


def main():
    offline = "--offline" in sys.argv
    rows = TL.load_index()
    songs = load()
    print(len(rows), "mục ·", len(songs), "bài", flush=True)
    pop = Counter(a for _, _, a, _ in songs)
    spop = [pop[a] for _, _, a, _ in songs]
    G.update(songs=songs, spop=spop)
    hp = os.path.join(ROOT, "build/song_grammar/toeic_hits.pkl")
    if os.path.exists(hp) and "--rematch" not in sys.argv:
        hits = pickle.load(open(hp, "rb"))
    else:
        inv = defaultdict(set)
        for i, (_, _, _, lines) in enumerate(songs):
            for w in set(tokens(" ".join(lines))):
                inv[w].add(i)
        G["inv"] = inv
        G["text"] = ["\n".join(x[3]) for x in songs]
        with multiprocessing.get_context("fork").Pool(7) as pool:
            res = pool.map(match_row, rows, chunksize=20)
        hits = {n: f for n, f in res if f}
        pickle.dump(hits, open(hp, "wb"))
    print("mục có trong lời:", len(hits), flush=True)
    cover = Counter(si for f in hits.values() for si, *_ in f)

    cache = json.load(open(SY.CACHE, encoding="utf-8")) if os.path.exists(SY.CACHE) else {}

    def clip(si, line):
        sid, t, a, _ = songs[si]
        c = cache.get(str(sid))
        if c is None:
            return None                             # chưa tải
        tt = TL_title(t, a)
        vid = SY._pick_video(c.get("vids") or [], c.get("dur"), tt)
        sync = c.get("sync") or []
        tm = SY._line_time(sync, line)
        if not vid or tm is None:
            return False
        nxt = [x[0] for x in sync if x[0] > tm + 0.5]
        end = min(nxt[0], tm + 8) if nxt else tm + 5
        return vid, round(max(0, tm - 0.4), 1), round(max(end, tm + 2.5), 1)

    def rank(n):
        out = []
        for si, line, s, e in hits[n]:
            ok = clip(si, line)
            if ok is False:
                continue
            a = songs[si][2]
            out.append((ok is not None, pop[a] ** 0.5 + 2 * cover[si] ** 0.5, si, line, s, e))
        out.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return out

    # ---- 2. tải dần
    for rnd in range(ROUNDS if not offline else 0):
        need = set()
        for n in hits:
            rk = rank(n)
            good = sum(1 for x in rk if x[0])
            if good >= KEEP:
                continue
            arts = set()
            for x in rk:
                if x[0]:
                    arts.add(songs[x[2]][2])
            want = KEEP - good + 3
            for x in rk:
                if want <= 0:
                    break
                if not x[0] and songs[x[2]][2] not in arts:
                    need.add(x[2])
                    arts.add(songs[x[2]][2])
                    want -= 1
        need = sorted(need, key=lambda si: -cover[si])
        print("vòng %d: tải %d bài" % (rnd + 1, len(need)), flush=True)
        if not need:
            break
        fetch(need, songs, cache)

    # ---- 3. ghi
    sidx, S, W = {}, [], {}
    tot = full = 0
    for n in sorted(hits):
        pick, arts, vids = [], set(), set()
        for ok, _, si, line, s, e in rank(n):
            if not ok:
                continue
            vid, st, en = clip(si, line)
            a = songs[si][2]
            if a in arts or vid in vids:
                continue
            arts.add(a)
            vids.add(vid)
            if vid not in sidx:
                sidx[vid] = len(S)
                S.append([vid, TL_title(songs[si][1], a), a])
            pick.append([sidx[vid], st, en, line, s, e])
            if len(pick) >= KEEP:
                break
        if pick:
            W[str(n)] = pick
            tot += 1
            full += len(pick) >= N
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"s": S, "w": W}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("ghi %s: %d mục có video (%d mục đủ ≥%d đoạn), %d video" % (OUT, tot, full, N, len(S)))


_TT = {}


G = {}


def match_row(r):
    songs, inv, spop, text = G["songs"], G["inv"], G["spop"], G["text"]
    q = TL.query_of(r["term"])
    if not q or len(q) < 2:
        return r["n"], None
    sets = []
    for w in q.split():
        forms = TC.variants(w) if w.isalpha() else {w}
        sets.append(set().union(*[inv.get(f, set()) for f in forms]))
    sets.sort(key=len)
    if not sets or not sets[0]:
        return r["n"], None
    cand = sets[0].intersection(*sets[1:])
    rx = TC.form_rx(q)
    found = []
    for si in sorted(cand, key=lambda i: -spop[i]):
        if len(found) >= MAXHIT:
            break
        if not rx.search(text[si]):
            continue
        for line in songs[si][3]:
            m = rx.search(line)
            if not m:
                continue
            nw = len(line.split())
            if 3 <= nw <= 18 and line.isascii() and not BAD.search(line):
                found.append((si, line, m.start(), m.end()))
                break                               # 1 dòng mỗi bài
    return r["n"], found


def TL_title(t, a):
    k = (t, a)
    if k not in _TT:
        import song_grammar as SG  # clean_title
        _TT[k] = SG.clean_title(t, a)
    return _TT[k]


def fetch(need, songs, cache):
    todo = [si for si in need if str(songs[si][0]) not in cache]
    done = [0]
    t0 = time.time()

    def job(si):
        sid, t, a, _ = songs[si]
        tt = TL_title(t, a)
        lr = SY.lrclib(sid)
        if not lr["sync"]:
            lr = SY._lrclib_alt(tt, a) or lr
        vids = []
        if lr["sync"] and lr["dur"]:
            vids = SY.youtube("%s %s" % (a, tt))
            if not SY._pick_video(vids, lr["dur"], tt):
                vids += SY.youtube("%s %s audio" % (a, tt))
        with SY._lock:
            cache[str(sid)] = {"dur": lr["dur"], "sync": lr["sync"], "vids": vids, "retried": 1}
            done[0] += 1
            if done[0] % 200 == 0:
                print("  %d/%d  (%.0f s)" % (done[0], len(todo), time.time() - t0), flush=True)
                json.dump(cache, open(SY.CACHE, "w", encoding="utf-8"))
        time.sleep(0.2)

    with ThreadPoolExecutor(5) as ex:
        list(ex.map(job, todo))
    json.dump(cache, open(SY.CACHE, "w", encoding="utf-8"))


if __name__ == "__main__":
    main()
