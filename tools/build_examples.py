#!/usr/bin/env python3
"""Build `example` (본문 실제 예문) for every vocab word from transcribed page texts.

Page texts live in work/tfk_text/{issue}-pNN.txt — a transcription of the 32
scanned magazine pages. Within a page file, an article section starts either at a
bracket header "[NAME]" or at an ALL-CAPS headline line.
"""
import json, re, sys, glob, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # work/tfk_app
TEXT_DIR = os.path.join(ROOT, 'tools', 'pagetext')
if not os.path.isdir(TEXT_DIR):
    TEXT_DIR = os.path.join(os.path.dirname(ROOT), 'tfk_text')
ISSUES = ['2026-11-1', '2026-11-2', '2026-12-1', '2026-12-2']

WORDCH = r"[A-Za-zÀ-ÿ'’\-]"


def norm(s):
    s = s.replace('’', '').replace("'", '').replace('‘', '')
    s = s.upper()
    s = re.sub(r'[^A-Z0-9 ]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def is_header_line(line):
    line = line.strip()
    if not line:
        return False
    if re.match(r'^PAGE \d', line):
        return False
    if re.match(r'^\[.+\]', line):
        return True
    # ALL CAPS headline: no lowercase letters, not too long, at least 3 letters
    letters = re.findall(r'[A-Za-zÀ-ÿ]', line)
    if len(letters) < 3 or len(line) > 70:
        return False
    return not any(c.islower() for c in line)


def parse_pages(issue):
    """{page_no: [(section_name, text), ...]} in reading order."""
    pages = {}
    for path in sorted(glob.glob(os.path.join(TEXT_DIR, issue + '-p*.txt'))):
        pg = int(re.search(r'-p(\d+)\.txt$', path).group(1))
        blocks = []
        cur_name, cur_lines = '', []

        def flush():
            txt = '\n'.join(cur_lines).strip()
            if txt or cur_name:
                blocks.append((cur_name, txt))

        for raw in open(path, encoding='utf-8').read().split('\n'):
            line = raw.strip()
            if not line:
                if cur_lines and cur_lines[-1] != '':
                    cur_lines.append('')
                continue
            if re.match(r'^PAGE \d', line) or re.match(r'^[—-]?\s*By [A-Z]', line):
                continue
            m = re.match(r'^\[(.+?)\]\s*(.*)$', line)
            if m:
                flush()
                cur_name = m.group(1).split(' By ')[0].strip()
                cur_lines = [m.group(2)] if m.group(2) else []
                continue
            if is_header_line(line):
                flush()
                cur_name = line.split(' By ')[0].strip()
                cur_lines = []
                continue
            cur_lines.append(line)
        flush()
        def skip(b):
            nm = b[0].lower()
            return ('map' in nm) or ('power word' in nm) or ('chalkboard' in nm)

        def prio(b):
            nm = b[0].lower()
            return 1 if ('caption' in nm or 'map' in nm or 'photo' in nm or 'chalkboard' in nm) else 0
        pages[pg] = sorted([b for b in blocks if b[1].strip() and not skip(b)], key=prio)
    return pages


ABBREV = re.compile(r'\b(Mr|Mrs|Ms|Dr|St|No|Vol|vs|etc|Jr|Sr|a\.m|p\.m|A\.M|P\.M)\.$')


BOUNDARY = re.compile(r'(?<=[.!?])(["\u201d\u2019\')]?)[ \t]+(?=[A-Z0-9"\u201c\u2018\'(\[])')


def split_sentences(text):
    """문단(줄) 안에서만 문장을 나눈다 — 사진 캡션 라벨·이름표가 다음 문장과 붙지 않게."""
    out = []
    for line in text.split('\n'):
        line = re.sub(r'\s+', ' ', line).strip()
        if not line:
            continue
        buf = ''
        pos = 0
        for m in BOUNDARY.finditer(line):
            end = m.start() + len(m.group(1) or '')
            piece = line[pos:end].strip()
            if piece:
                if buf:
                    piece = buf + ' ' + piece
                    buf = ''
                if ABBREV.search(piece) or len(piece) < 12:
                    buf = piece
                else:
                    out.append(piece)
            pos = m.end()
        tail = line[pos:].strip()
        if tail:
            out.append((buf + ' ' + tail).strip() if buf else tail)
        elif buf:
            out.append(buf)
    return [s for s in out if s]


SUFFIXES = ['', 's', 'es', 'ed', 'd', 'ing', 'er', 'ers', 'est', 'ly', 'ies', 'ied',
            'ier', 'iest', 'ness', 'ment', 'ments', 'ship', 'ships']


def inflected_forms(word):
    """All plausible surface forms of `word` (inflection on the last word)."""
    parts = [p for p in re.split(r'[\s\-]+', word.strip()) if p]
    last = parts[-1]
    low = last.lower()
    cores = {low}
    if low.endswith('e'):
        cores.add(low[:-1])
        cores.add(low[:-1] + low[-1])  # keeps e before -ing style double check
    if low.endswith('y') and len(low) > 2:
        cores.add(low[:-1])
    if low.endswith('er') and len(low) > 5:
        cores.add(low[:-2])
    if len(low) > 2 and low[-1] not in 'aeiouwxy' and low[-2] in 'aeiou' and low[-3] not in 'aeiou':
        cores.add(low + low[-1])
    forms = set()
    for c in cores:
        for suf in SUFFIXES:
            if suf == '' and c != low:
                continue  # bare stripped stem (direct, vot) is a different word
            forms.add(c + suf)
    forms.add(low + "'s")
    forms.add(low + '\u2019s')
    forms = sorted({f for f in forms if len(f) >= 2}, key=len, reverse=True)
    prefix = r'[\s\-]+'.join(re.escape(p) for p in parts[:-1])
    head = prefix + r'[\s\-]+' if parts[:-1] else ''
    body = '(?:' + '|'.join(re.escape(f) for f in forms) + ')'
    return re.compile(r'(?<![A-Za-z])' + head + body + r'(?![A-Za-z])', re.I)


def word_pattern(word):
    return inflected_forms(word)


CAPS_LABEL = re.compile(r'^((?:[A-Z][A-Z0-9&\u2019\'\-\.]*\s+)+)(?=[A-Z](?:[a-z]|\s))')
NAME_LABEL = re.compile(r'^([A-Z][A-Z\s\.\-]{1,24}):\s*(?=[A-Z])')


def clean_sentence(sent, rx):
    sent = re.sub(r'^\d+\.\s*', '', sent).strip()
    nm = NAME_LABEL.match(sent)
    if nm and not rx.search(nm.group(1)):
        sent = sent[nm.end():].strip()
    m = CAPS_LABEL.match(sent)
    if m:
        label = m.group(1)
        words = [t for t in label.split() if t]
        if (len(words) >= 2 or len(label.strip()) >= 5) and not rx.search(label):
            sent = sent[m.end():].strip()
    return sent


TERMINAL = re.compile(r'[.!?]["\u201d\u2019\')]?$')
BYLINE_TAIL = re.compile(r'\s*[\u2014\u2013-]?\s*By [A-Z][A-Za-z.\'-]+(?: [A-Z][A-Za-z.\'-]+)*\s*$')


def find_in_text(text, word, rx=None, min_len=10):
    rx = rx or word_pattern(word)
    for raw in split_sentences(text):
        sent = clean_sentence(raw, rx)
        sent = BYLINE_TAIL.sub('', sent).strip()
        if len(sent) < min_len or not TERMINAL.search(sent):
            continue
        if sent.count('"') % 2 == 1 and not re.search(r'["\u201d]\s*$', sent):
            continue
        m = rx.search(sent)
        if m:
            return sent, m.group(0)
    return None


def loose_pattern(word):
    parts = [p for p in re.split(r'[\s\-]+', word.strip()) if p]
    rx_parts = [re.escape(p) for p in parts]
    rx = r'(?<![A-Za-z])' + r'[\s\-]+'.join(rx_parts[:-1] + [rx_parts[-1] + r'[A-Za-z]{0,6}']) + r'(?![A-Za-z])'
    return re.compile(rx, re.I)


def main():
    dry = '--write' not in sys.argv
    verbose = '--verbose' in sys.argv
    for issue in ISSUES:
        path = os.path.join(ROOT, 'data', 'vocab', issue + '.json')
        data = json.load(open(path, encoding='utf-8'))
        words = data['words']
        for _w in words:
            _w.pop('example', None)
            _w.pop('exampleWord', None)
        pages = parse_pages(issue)

        sec_pages = {}   # norm name -> [page numbers]
        sec_text = {}    # norm name -> [texts]
        for pg in sorted(pages):
            for name, text in pages[pg]:
                k = norm(name)
                sec_text.setdefault(k, []).append(text)
                sec_pages.setdefault(k, []).append(pg)

        def match_key(name):
            k = norm(name)
            if k in sec_text:
                return k
            for cand in sec_text:
                if k and (k in cand or cand in k) and len(cand) > 3:
                    return cand
            return None

        def pages_text(nums):
            out = []
            for n in sorted(set(nums)):
                for _, text in pages.get(n, []):
                    out.append(text)
            return '\n'.join(out)

        whole = pages_text(pages.keys())

        stats = {'section': 0, 'page': 0, 'issue': 0, 'none': 0}
        unmatched = []
        loose = []
        for w in words:
            word, rx = w['word'], word_pattern(w['word'])
            got = how = None
            k = match_key(w['section'])
            tries = []
            if k:
                tries.append(('\n'.join(sec_text[k]), 'section'))
            page_nums = [int(p) for p in re.split(r'[-,]', str(w['page'])) if p.strip().isdigit()]
            if k:
                page_nums += sec_pages.get(k, [])
            tries.append((pages_text(page_nums), 'page'))
            tries.append((whole, 'issue'))
            for text, label in tries:
                r = find_in_text(text, word, rx)
                if r:
                    got, how = r, label
                    break
            if got:
                w['example'], w['exampleWord'] = got
                stats[how] += 1
            else:
                stats['none'] += 1
                unmatched.append((w['id'], word, w['section'], w['page']))
                # loose pass: any short alphabetic continuation (e.g. champion->championships)
                lrx = loose_pattern(word)
                for text, label in tries:
                    r = find_in_text(text, word, lrx)
                    if r:
                        loose.append((issue, word, r[1], r[0][:150], label))
                        break
        print('==', issue, stats, 'total', len(words))
        for item in loose:
            print('   LOOSE %-14s %-14s %-8s %s' % (item[1], item[2], item[4], item[3]))
        for u in unmatched:
            print('   MISS', u)
        if verbose:
            for w in words[:5]:
                print('   sample', w['word'], '->', w.get('example'))
        if not dry:
            json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n(dry run — nothing written; pass --write)' if dry else '\n(written)')


if __name__ == '__main__':
    main()
